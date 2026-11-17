"""GET /api/events — the live stream (Server-Sent Events, decision D-UI-01).

It sends hints only: `data: {"topic": "tasks"}`. No task, agent or approval data is ever written
to the stream; a page that gets a hint asks the normal API again. Login is required like for
everything else under /api, and a session that is revoked or expires loses its stream at the
next heartbeat.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session, get_session_factory, utcnow
from app.live import TooManyStreams, broadcaster
from app.models import UserSession
from app.security import AuthContext, current_auth

router = APIRouter(tags=["events"])

HEARTBEAT_SECONDS = 15.0
_HEADERS = {
    "Cache-Control": "no-store",  # never cached, by the browser or by a proxy
    "X-Accel-Buffering": "no",  # a proxy must pass each event on at once
}


def _session_alive(session_id: int) -> bool:
    with get_session_factory()() as db:
        return (
            db.execute(
                select(UserSession.id).where(
                    UserSession.id == session_id,
                    UserSession.revoked_at.is_(None),
                    UserSession.expires_at > utcnow(),
                )
            ).first()
            is not None
        )


async def _stream(session_id: int) -> AsyncIterator[bytes]:
    try:
        client = broadcaster.subscribe()
    except TooManyStreams:  # lost a race for the last free place: the browser tries again
        return
    try:
        yield b": connected\n\n"
        while True:
            try:
                topic = await client.next(HEARTBEAT_SECONDS)
            except TimeoutError:
                if not await run_in_threadpool(_session_alive, session_id):
                    return  # logged out or expired: no more hints for this browser
                yield b": ping\n\n"  # keeps the connection (and a proxy in between) awake
                continue
            if topic is None:
                return  # the server is stopping
            yield b"data: " + json.dumps({"topic": topic}).encode() + b"\n\n"
    finally:
        broadcaster.unsubscribe(client)  # also on disconnect: the generator is cancelled here


@router.get("/events", response_model=None)
async def events(auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> Response:
    """Open the live stream. At most `live.MAX_STREAMS` at a time; one more gets 503."""
    session_id = auth.session.id
    # The stream stays open for minutes. Give the database connection of the login check back
    # now, or 20 open streams would hold the whole connection pool.
    db.close()
    if broadcaster.full:
        return JSONResponse(
            status_code=503,
            content={"detail": f"Too many live connections ({broadcaster.max_streams}). Close a tab and try again."},
            headers={"Retry-After": "5"},
        )
    return StreamingResponse(_stream(session_id), media_type="text/event-stream", headers=_HEADERS)
