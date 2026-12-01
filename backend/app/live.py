"""Live updates: an in-process broadcaster of "something changed" hints (decision D-UI-01).

Open pages hold one stream of GET /api/events. A hint names a topic and nothing else:

    tasks | approvals | agents | org | activity | documents | chat

The page then asks the normal API again, so no data ever travels on the stream and every
permission check stays where it was.

Publishing is automatic. Listeners on the SQLAlchemy `Session` note which tables a session wrote
(ORM flushes and bulk UPDATE / DELETE / INSERT statements alike) and publish the matching topics
AFTER the commit — never for a rollback. That covers the API, the task worker thread and the
APScheduler jobs without a publish call at every commit. Those threads are not the event loop,
so `publish` hands over with `loop.call_soon_threadsafe`.

Bursts are coalesced: a topic goes out at most once per `MIN_INTERVAL`. The first hint leaves at
once; hints inside the interval become ONE trailing hint, so the last change is never lost.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Iterable
from typing import Any

from sqlalchemy import event
from sqlalchemy.orm import ORMExecuteState, Session

log = logging.getLogger("village.live")

TOPICS = ("tasks", "approvals", "agents", "org", "activity", "documents", "chat", "schedules")
MIN_INTERVAL = 0.25  # seconds between two hints of the same topic
MAX_STREAMS = 20

# Which topics a write to a table touches. Tables that are not here (sessions, memory,
# templates of the structure, …) publish nothing.
TABLE_TOPICS: dict[str, tuple[str, ...]] = {
    "task": ("tasks", "activity"),
    "agent_message": ("tasks",),
    "approval": ("approvals", "activity"),
    "agent": ("agents",),
    "agent_template": ("agents",),
    "village": ("org",),
    "upazila": ("org",),
    "union_unit": ("org",),
    "ward": ("org",),
    "office": ("org",),
    "audit_log": ("activity",),
    "document": ("documents",),
    "conversation": ("chat",),
    "chat_message": ("chat",),
    # DEV-WORK-03: a reminder schedule made in the chat must show up on the Schedules page
    "schedule": ("schedules",),
}


class TooManyStreams(Exception):
    """The cap of open streams is reached."""


class Client:
    """One open stream. `waiting` keeps a topic from being queued twice, so the queue never
    holds more than one entry per topic however slow the browser is. `None` ends the stream."""

    def __init__(self) -> None:
        self.queue: asyncio.Queue[str | None] = asyncio.Queue()
        self.waiting: set[str] = set()

    async def next(self, timeout: float) -> str | None:
        """The next topic; None when the stream must end. TimeoutError after `timeout` seconds."""
        topic = await asyncio.wait_for(self.queue.get(), timeout)
        if topic is not None:
            self.waiting.discard(topic)
        return topic


class Broadcaster:
    def __init__(self, min_interval: float = MIN_INTERVAL, max_streams: int = MAX_STREAMS) -> None:
        self.min_interval = min_interval
        self.max_streams = max_streams
        self._loop: asyncio.AbstractEventLoop | None = None
        self._clients: set[Client] = set()
        self._last_sent: dict[str, float] = {}
        self._timers: dict[str, asyncio.TimerHandle] = {}

    # ------------------------------------------------------------ streams (event loop only)

    @property
    def stream_count(self) -> int:
        return len(self._clients)

    @property
    def full(self) -> bool:
        return len(self._clients) >= self.max_streams

    def subscribe(self) -> Client:
        loop = asyncio.get_running_loop()
        if loop is not self._loop:  # first stream, or a new loop (tests)
            self._forget()
            self._loop = loop
        if self.full:
            raise TooManyStreams
        client = Client()
        self._clients.add(client)
        return client

    def unsubscribe(self, client: Client) -> None:
        self._clients.discard(client)

    def reset(self) -> None:
        """Forget every stream and the loop (tests)."""
        self._forget()
        self._loop = None

    def _forget(self) -> None:
        for timer in self._timers.values():
            timer.cancel()
        self._timers.clear()
        self._last_sent.clear()
        self._clients.clear()

    # ------------------------------------------------------------ publishing (any thread)

    def publish(self, *topics: str) -> None:
        """Tell every open stream that these topics changed. Safe from any thread; costs nothing
        when no stream is open."""
        loop = self._loop
        if loop is None or not self._clients or not topics:
            return
        self._hand_over(loop, self._deliver, topics)

    def close_streams(self) -> None:
        """End every open stream (the server is stopping). Safe from any thread."""
        loop = self._loop
        if loop is None:
            return
        try:  # always through the loop: this is called from a signal handler
            loop.call_soon_threadsafe(self._end_all)
        except RuntimeError:
            pass

    @staticmethod
    def _hand_over(loop: asyncio.AbstractEventLoop, callback: Callable[..., None], *args: Any) -> None:
        try:
            running: asyncio.AbstractEventLoop | None = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is loop:
            callback(*args)
            return
        try:
            loop.call_soon_threadsafe(callback, *args)
        except RuntimeError:  # the loop is closed: the server is going down
            pass

    def _deliver(self, topics: Iterable[str]) -> None:
        loop = self._loop
        if loop is None:
            return
        now = loop.time()
        for topic in topics:
            if topic in self._timers:
                continue  # a trailing hint is already on its way
            wait = self._last_sent.get(topic, float("-inf")) + self.min_interval - now
            if wait <= 0:
                self._send(topic)
            else:
                self._timers[topic] = loop.call_later(wait, self._send, topic)

    def _send(self, topic: str) -> None:
        self._timers.pop(topic, None)
        if self._loop is not None:
            self._last_sent[topic] = self._loop.time()
        for client in self._clients:
            if topic not in client.waiting:
                client.waiting.add(topic)
                client.queue.put_nowait(topic)

    def _end_all(self) -> None:
        for client in self._clients:
            client.queue.put_nowait(None)


broadcaster = Broadcaster()

# Called (from the committing thread) with the topics of every commit — the task worker uses it
# to wake up at once instead of waiting for its next poll.
_commit_listeners: list[Callable[[frozenset[str]], None]] = []


def on_commit(listener: Callable[[frozenset[str]], None]) -> Callable[[], None]:
    """Register a listener; returns the function that removes it again."""
    _commit_listeners.append(listener)

    def remove() -> None:
        if listener in _commit_listeners:
            _commit_listeners.remove(listener)

    return remove


# ---------------------------------------------------------------- what did this session write?

_INFO_KEY = "live_topics"


def _note(session: Session, table: str | None) -> None:
    topics = TABLE_TOPICS.get(table or "")
    if topics:
        session.info.setdefault(_INFO_KEY, set()).update(topics)


@event.listens_for(Session, "after_flush")
def _after_flush(session: Session, _flush_context: Any) -> None:
    for row in (*session.new, *session.deleted):
        _note(session, getattr(row, "__tablename__", None))
    for row in session.dirty:
        if session.is_modified(row):
            _note(session, getattr(row, "__tablename__", None))


@event.listens_for(Session, "do_orm_execute")
def _on_execute(state: ORMExecuteState) -> None:
    if not (state.is_update or state.is_delete or state.is_insert):
        return
    mapper = state.bind_mapper
    table = mapper.local_table if mapper is not None else getattr(state.statement, "table", None)
    _note(state.session, getattr(table, "name", None))


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    topics = session.info.pop(_INFO_KEY, None)
    if not topics:
        return
    try:
        broadcaster.publish(*sorted(topics))
        for listener in tuple(_commit_listeners):
            listener(frozenset(topics))
    except Exception:  # noqa: BLE001  (a hint must never break the commit that caused it)
        log.exception("could not publish a live update")


@event.listens_for(Session, "after_rollback")
def _after_rollback(session: Session) -> None:
    session.info.pop(_INFO_KEY, None)
