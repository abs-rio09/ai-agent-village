"""Chat API (M6 Chat): conversations, their messages, search, and the streamed answer.

POST /api/chat/conversations/{id}/messages answers with `text/event-stream` (decision D-V2-02):

    event: token   data: {"text": "<a piece of the answer>"}       (many)
    event: done    data: {"message_id": 7, "user_message_id": 6, "provider": "demo", "task_id": null}
    event: error   data: {"detail": "<what went wrong>"}           (instead of done)

The user's message is saved before the stream starts; the assistant's message is saved when the
last piece has been sent. If the browser stops reading (the Stop button), the part that was
already sent is saved, marked as stopped. The global /api/events stream stays hints-only
(D-UI-01): a chat change is the hint {"topic": "chat"}, never chat text.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import chat
from app.db import as_utc, get_session, get_session_factory, utcnow
from app.models import ChatMessage, Conversation
from app.security import AuthContext, current_auth

log = logging.getLogger("village.chat")

router = APIRouter(prefix="/chat", tags=["chat"])

# Seconds between two "token" events. Small, so a Demo answer of a few hundred characters
# streams in well under a second; tests set it to 0.
CHUNK_DELAY = 0.015
STOPPED_NOTE = "\n\n*(Stopped before the end.)*"
_HEADERS = {"Cache-Control": "no-store", "X-Accel-Buffering": "no"}

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=chat.TITLE_MAX)]
Content = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)]


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title | None = None


class ConversationRename(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title


class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: Content


class ChatMessageOut(BaseModel):
    id: int
    conversation_id: int
    role: Literal["user", "assistant", "system"]
    content: str
    provider: str | None
    agent_id: int | None
    task_id: int | None
    created_at: datetime


class SearchHit(BaseModel):
    conversation_id: int
    title: str
    message_id: int | None  # None = the title matched
    snippet: str
    created_at: datetime


def _conversation_out(row: Conversation) -> ConversationOut:
    return ConversationOut(
        id=row.id,
        title=row.title,
        created_at=as_utc(row.created_at),  # type: ignore[arg-type]
        updated_at=as_utc(row.updated_at),  # type: ignore[arg-type]
    )


def message_out(row: ChatMessage) -> ChatMessageOut:
    return ChatMessageOut(
        id=row.id,
        conversation_id=row.conversation_id,
        role=row.role,  # type: ignore[arg-type]
        content=row.content,
        provider=row.provider,
        agent_id=row.agent_id,
        task_id=row.task_id,
        created_at=as_utc(row.created_at),  # type: ignore[arg-type]
    )


def _get(db: Session, conversation_id: int) -> Conversation:
    row = db.get(Conversation, conversation_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return row


# ---------------------------------------------------------------- conversations


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_session)) -> list[ConversationOut]:
    """Most recently used first."""
    rows = db.execute(select(Conversation).order_by(Conversation.updated_at.desc(), Conversation.id.desc())).scalars()
    return [_conversation_out(row) for row in rows]


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(body: ConversationCreate | None = None, db: Session = Depends(get_session)) -> ConversationOut:
    row = Conversation(title=(body.title if body is not None and body.title else chat.DEFAULT_TITLE))
    db.add(row)
    db.commit()
    return _conversation_out(row)


@router.patch("/conversations/{conversation_id}", response_model=ConversationOut)
def rename_conversation(
    conversation_id: int, body: ConversationRename, db: Session = Depends(get_session)
) -> ConversationOut:
    row = _get(db, conversation_id)
    row.title = body.title
    db.commit()
    return _conversation_out(row)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: int, db: Session = Depends(get_session)) -> Response:
    """Removes the conversation and its messages. Tasks it created stay in the Task Center."""
    row = _get(db, conversation_id)
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/conversations/{conversation_id}/messages", response_model=list[ChatMessageOut])
def list_messages(conversation_id: int, db: Session = Depends(get_session)) -> list[ChatMessageOut]:
    _get(db, conversation_id)
    rows = db.execute(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id)
        .order_by(ChatMessage.created_at, ChatMessage.id)
    ).scalars()
    return [message_out(row) for row in rows]


# ---------------------------------------------------------------- search


def _snippet(text: str, query: str, width: int = 120) -> str:
    at = text.lower().find(query.lower())
    if at < 0:
        return text[:width]
    start = max(0, at - width // 3)
    piece = text[start : start + width]
    return ("…" if start > 0 else "") + piece + ("…" if start + width < len(text) else "")


@router.get("/search", response_model=list[SearchHit])
def search(
    q: Annotated[str, Query(min_length=1, max_length=200)],
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_session),
) -> list[SearchHit]:
    """Plain LIKE search (case-insensitive for ASCII) over titles and message text, newest first."""
    query = q.strip()
    if not query:
        return []
    pattern = chat.like_pattern(query)
    hits: list[SearchHit] = []
    for row in db.execute(
        select(Conversation)
        .where(Conversation.title.like(pattern, escape="\\"))
        .order_by(Conversation.updated_at.desc())
        .limit(limit)
    ).scalars():
        hits.append(
            SearchHit(
                conversation_id=row.id,
                title=row.title,
                message_id=None,
                snippet=row.title,
                created_at=as_utc(row.updated_at),  # type: ignore[arg-type]
            )
        )
    for message, title in db.execute(
        select(ChatMessage, Conversation.title)
        .join(Conversation, Conversation.id == ChatMessage.conversation_id)
        .where(ChatMessage.content.like(pattern, escape="\\"))
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(limit)
    ).all():
        hits.append(
            SearchHit(
                conversation_id=message.conversation_id,
                title=title,
                message_id=message.id,
                snippet=_snippet(message.content, query),
                created_at=as_utc(message.created_at),  # type: ignore[arg-type]
            )
        )
    return hits[:limit]


# ---------------------------------------------------------------- sending a message


def _event(name: str, data: dict[str, object]) -> bytes:
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


def _save_answer(conversation_id: int, answer: chat.Answer, content: str) -> int | None:
    """Store the assistant's message (own session: the request's session is closed by now)."""
    with get_session_factory()() as db:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None:  # deleted while the answer was streaming
            return None
        row = ChatMessage(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            provider=answer.provider,
            agent_id=answer.agent_id,
            task_id=answer.task_id,
        )
        db.add(row)
        conversation.updated_at = utcnow()
        db.commit()
        return row.id


async def _stream(conversation_id: int, user_message_id: int, answer: chat.Answer | None) -> AsyncIterator[bytes]:
    if answer is None:
        yield _event("error", {"detail": "The assistant could not answer. Your message was saved."})
        return
    sent: list[str] = []
    saved = False
    try:
        for piece in chat.chunks(answer.text):
            sent.append(piece)  # before the yield: once yielded, the browser may have it
            yield _event("token", {"text": piece})
            await asyncio.sleep(CHUNK_DELAY)
        message_id = await run_in_threadpool(_save_answer, conversation_id, answer, answer.text)
        saved = True
        if message_id is None:
            yield _event("error", {"detail": "The conversation was deleted."})
            return
        yield _event(
            "done",
            {
                "message_id": message_id,
                "user_message_id": user_message_id,
                "provider": answer.provider,
                "task_id": answer.task_id,
            },
        )
    except Exception:  # noqa: BLE001  (tell the browser instead of cutting the stream)
        log.exception("chat: the answer could not be streamed")
        if not saved:
            yield _event("error", {"detail": "The answer could not be completed."})
    finally:
        if not saved and sent:  # the browser stopped reading: keep what it was shown
            try:
                _save_answer(conversation_id, answer, "".join(sent) + STOPPED_NOTE)
            except Exception:  # noqa: BLE001
                log.exception("chat: a stopped answer could not be saved")


def answer_for(db: Session, conversation: Conversation, text: str, auth: AuthContext) -> chat.Answer:
    """What the assistant says to `text`. Work messages and @mentions become tasks (M6 Chat C);
    everything else gets the Demo answer (D-AI-01 is pending)."""
    work = chat.give_work(db, text, auth.user.username, conversation.id)
    return work if work is not None else chat.demo_answer(db, text)


@router.post("/conversations/{conversation_id}/messages", response_model=None)
def send_message(
    conversation_id: int,
    body: MessageCreate,
    auth: AuthContext = Depends(current_auth),
    db: Session = Depends(get_session),
) -> StreamingResponse:
    conversation = _get(db, conversation_id)
    first = db.execute(
        select(func.count()).select_from(ChatMessage).where(ChatMessage.conversation_id == conversation_id)
    ).scalar_one() == 0
    if first and conversation.title == chat.DEFAULT_TITLE:
        conversation.title = chat.title_from(body.content)
    user_message = ChatMessage(conversation_id=conversation_id, role="user", content=body.content)
    db.add(user_message)
    conversation.updated_at = utcnow()
    db.commit()
    user_message_id = user_message.id

    answer: chat.Answer | None
    try:
        answer = answer_for(db, conversation, body.content, auth)
    except Exception:  # noqa: BLE001  (the user's message is kept; the stream reports the error)
        log.exception("chat: no answer for message %s", user_message_id)
        db.rollback()
        answer = None
    db.close()  # the stream must not hold a database connection
    return StreamingResponse(
        _stream(conversation_id, user_message_id, answer), media_type="text/event-stream", headers=_HEADERS
    )
