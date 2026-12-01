"""Feedback (DEV-M9-C, docs/ASSISTANT.md §8): 👍/👎 on the assistant's answers and on agents'
results, and the owner's feature ideas — exportable as Markdown for Claude Code.

    PUT  /api/feedback                  {"target": "chat_message"|"task", "target_id": 12, "rating": 1|-1|0}
                                        (0 removes the rating) → {"target", "target_id", "rating"}
    GET  /api/feedback/task/{id}        → {"target": "task", "target_id": id, "rating": 1|-1|null}
    POST /api/feedback/ideas            {"text": "…"} → the idea
    GET  /api/feedback/ideas            newest first
    GET  /api/feedback/export.md        everything as one Markdown file (download)

Chat messages carry their own rating in GET /api/chat/conversations/{id}/messages. Nothing is
changed in the village by feedback; it is only stored.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import audit
from app.db import as_utc, get_session, utcnow
from app.models import ChatMessage, Feedback, Task
from app.security import AuthContext, current_auth

router = APIRouter(prefix="/feedback", tags=["feedback"])

Target = Literal["chat_message", "task"]
IdeaText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2000)]
SNIPPET = 300


class RatingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: Target
    target_id: int = Field(ge=1)
    rating: Literal[-1, 0, 1]


class RatingOut(BaseModel):
    target: Target
    target_id: int
    rating: int | None


class IdeaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: IdeaText


class IdeaOut(BaseModel):
    id: int
    text: str
    created_at: datetime


def save_rating(db: Session, target: str, target_id: int, rating: int) -> int | None:
    """Store (or remove, rating 0) the one rating of a message or task. Caller commits."""
    if rating == 0:
        db.execute(delete(Feedback).where(Feedback.target == target, Feedback.target_id == target_id))
        return None
    row = db.execute(select(Feedback).where(Feedback.target == target, Feedback.target_id == target_id)).scalar_one_or_none()
    now = utcnow()
    if row is None:
        db.add(Feedback(target=target, target_id=target_id, rating=rating, note="", created_at=now, updated_at=now))
    else:
        row.rating, row.updated_at = rating, now
    return rating


def save_idea(db: Session, text: str, username: str, source: str) -> Feedback:
    now = utcnow()
    row = Feedback(target="idea", target_id=None, rating=None, note=text.strip(), created_at=now, updated_at=now)
    db.add(row)
    db.flush()
    audit.record(db, "feedback.idea", actor=audit.chairman(username), summary=f"Feature idea #{row.id} saved ({source}).", details={"feedback_id": row.id})
    return row


def ratings_for(db: Session, target: str, ids: list[int]) -> dict[int, int]:
    if not ids:
        return {}
    return dict(db.execute(select(Feedback.target_id, Feedback.rating).where(Feedback.target == target, Feedback.target_id.in_(ids))).all())  # type: ignore[arg-type]


@router.put("", response_model=RatingOut)
def rate(body: RatingIn, db: Session = Depends(get_session)) -> RatingOut:
    model = ChatMessage if body.target == "chat_message" else Task
    found = db.get(model, body.target_id)
    if found is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nothing to rate: it does not exist.")
    if body.target == "chat_message" and found.role != "assistant":  # type: ignore[union-attr]
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Only the assistant's answers can be rated.")
    rating = save_rating(db, body.target, body.target_id, body.rating)
    db.commit()
    return RatingOut(target=body.target, target_id=body.target_id, rating=rating)


@router.get("/task/{task_id}", response_model=RatingOut)
def task_rating(task_id: int, db: Session = Depends(get_session)) -> RatingOut:
    return RatingOut(target="task", target_id=task_id, rating=ratings_for(db, "task", [task_id]).get(task_id))


@router.post("/ideas", response_model=IdeaOut, status_code=status.HTTP_201_CREATED)
def add_idea(body: IdeaIn, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> IdeaOut:
    row = save_idea(db, body.text, auth.user.username, "Settings")
    db.commit()
    return IdeaOut(id=row.id, text=row.note, created_at=as_utc(row.created_at))  # type: ignore[arg-type]


@router.get("/ideas", response_model=list[IdeaOut])
def list_ideas(db: Session = Depends(get_session)) -> list[IdeaOut]:
    found = db.execute(select(Feedback).where(Feedback.target == "idea").order_by(Feedback.id.desc()).limit(500)).scalars()
    return [IdeaOut(id=row.id, text=row.note, created_at=as_utc(row.created_at)) for row in found]  # type: ignore[arg-type]


def _snippet(text: str | None) -> str:
    line = " ".join((text or "").split())
    return line if len(line) <= SNIPPET else line[: SNIPPET - 1] + "…"


def export_markdown(db: Session) -> str:
    rows = list(db.execute(select(Feedback).order_by(Feedback.id)).scalars())
    ideas = [row for row in rows if row.target == "idea"]
    rated = [row for row in rows if row.target != "idea"]
    messages = {row.id: row for row in db.execute(select(ChatMessage).where(ChatMessage.id.in_([r.target_id for r in rated if r.target == "chat_message"]))).scalars()}
    tasks = {row.id: row for row in db.execute(select(Task).where(Task.id.in_([r.target_id for r in rated if r.target == "task"]))).scalars()}
    questions: dict[int, str] = {}
    for message in messages.values():  # the owner's message just before each rated answer
        before = db.execute(
            select(ChatMessage.content)
            .where(ChatMessage.conversation_id == message.conversation_id, ChatMessage.role == "user", ChatMessage.id < message.id)
            .order_by(ChatMessage.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        questions[message.id] = before or ""

    def item(row: Feedback) -> list[str]:
        if row.target == "chat_message":
            message = messages.get(row.target_id or 0)
            if message is None:
                return [f"- Chat answer #{row.target_id} (deleted)"]
            badge = f"{message.provider or '?'}" + (f" · {message.model}" if message.model else "")
            return [f"- Chat answer #{message.id} ({badge})", f"  - Owner asked: {_snippet(questions.get(message.id))}", f"  - Answer: {_snippet(message.content)}"]
        task = tasks.get(row.target_id or 0)
        if task is None:
            return [f"- Task #{row.target_id} (deleted)"]
        worked = (task.input or {}).get("worked_by") if isinstance(task.input, dict) else None
        return [f"- Task #{task.id} “{_snippet(task.title)}” — {task.status}" + (f" ({worked})" if worked else ""), f"  - Result: {_snippet(task.output or task.error)}"]

    stamp = utcnow().strftime("%Y-%m-%d %H:%M UTC")
    down = [row for row in rated if row.rating == -1]
    up = [row for row in rated if row.rating == 1]
    lines = [
        "# AI Agent Village — owner feedback and feature ideas",
        "",
        f"Exported {stamp}. {len(up)} 👍, {len(down)} 👎, {len(ideas)} feature idea(s).",
        "Written for Claude Code: fix what got 👎 first; the ideas are the owner's own words.",
        "",
        "## 👎 Not good",
        "",
        *([line for row in down for line in item(row)] or ["- none"]),
        "",
        "## 👍 Good",
        "",
        *([line for row in up for line in item(row)] or ["- none"]),
        "",
        "## Feature ideas",
        "",
        *([f"- ({row.created_at:%Y-%m-%d}) {row.note}" for row in ideas] or ["- none"]),
        "",
    ]
    return "\n".join(lines)


@router.get("/export.md", response_class=Response)
def export(db: Session = Depends(get_session)) -> Response:
    name = f"village-feedback-{utcnow():%Y%m%d}.md"
    return Response(
        content=export_markdown(db),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
