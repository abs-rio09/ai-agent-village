"""DEV-M5-FIX-01: live updates over SSE (decision D-UI-01).

Two kinds of tests:
  - what is PUBLISHED: a `Listener` holds a broadcaster client on its own event-loop thread (as
    the server's loop does) while the test changes things through the API, the task queue and a
    schedule — all from other threads;
  - the STREAM itself: GET /api/events is driven as a real ASGI request (`Stream`), through the
    middleware and the login check. The TestClient cannot do this: it waits for a response to
    end, and this one never does.
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import live
from app.api import events
from app.live import Broadcaster, Client, broadcaster
from app.main import create_app
from app.scheduler import fire
from app.security import PUBLIC_PATHS, SESSION_COOKIE
from app.task_runner import TaskWorker, drain
from tests.test_m2_org import api, make_upazila, ok  # noqa: F401  (fixtures)
from tests.test_m3_agents import make_agent
from tests.test_m3_tasks import detail, send
from tests.test_m4_approvals import ask, pending, support_agent
from tests.test_m4_memory_schedules import new_schedule
from tests.test_part_b_auth import api_routes

SETTLE = live.MIN_INTERVAL + 0.2  # long enough for a trailing hint to go out


class Listener:
    """An open stream without HTTP: reads its broadcaster client on a private event-loop thread
    and remembers (time, topic) of every hint."""

    def __init__(self, source: Broadcaster) -> None:
        self.source = source
        self.received: list[tuple[float, str]] = []
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()
        self.client: Client = self._on_loop(source.subscribe)
        self.reader = asyncio.run_coroutine_threadsafe(self._read(), self.loop)

    def _on_loop(self, function: Callable[[], Any]) -> Any:
        async def call() -> Any:
            return function()

        return asyncio.run_coroutine_threadsafe(call(), self.loop).result(5)

    async def _read(self) -> None:
        while True:
            try:
                topic = await self.client.next(60)
            except TimeoutError:
                continue
            if topic is None:
                return
            self.received.append((time.monotonic(), topic))

    def topics(self, settle: float = SETTLE) -> set[str]:
        """The topics hinted since the last call (waits for trailing hints first)."""
        time.sleep(settle)
        seen = {topic for _, topic in self.received}
        self.received.clear()
        return seen

    def close(self) -> None:
        self.reader.cancel()
        self._on_loop(lambda: self.source.unsubscribe(self.client))
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(5)
        self.loop.close()


@pytest.fixture
def listener() -> Iterator[Listener]:
    broadcaster.reset()
    stream = Listener(broadcaster)
    yield stream
    stream.close()
    broadcaster.reset()


# ---------------------------------------------------------------- login


def test_events_needs_a_session(api: TestClient) -> None:  # noqa: F811
    assert ("GET", "/api/events") in api_routes(api.app) and "/api/events" not in PUBLIC_PATHS
    api.cookies.clear()
    response = api.get("/api/events")
    assert response.status_code == 401 and response.json() == {"detail": "Not authenticated"}
    assert broadcaster.stream_count == 0


# ---------------------------------------------------------------- what is published


def test_a_new_task_and_its_run_publish_tasks(api: TestClient, listener: Listener) -> None:  # noqa: F811
    make_agent(api)
    listener.topics()
    task = send(api)  # POST /api/tasks, committed in a thread of the server
    assert listener.topics() == {"tasks", "activity"}
    drain()  # the queue (the worker's code) routes it, the agent answers
    assert detail(api, task["id"])["status"] == "SUCCEEDED"
    assert listener.topics() >= {"tasks", "activity", "agents"}  # agents: their runtime state moved
    ok(api.post(f"/api/tasks/{send(api)['id']}/cancel"))
    assert "tasks" in listener.topics()


def test_an_approval_request_and_the_decision_publish_approvals(api: TestClient, listener: Listener) -> None:  # noqa: F811
    support_agent(api)
    listener.topics()
    ask(api)  # "send message to customer" → the agent's task waits for the Chairman
    assert listener.topics() >= {"approvals", "tasks", "activity"}
    (waiting,) = pending(api)
    assert listener.topics(0.1) == set()  # reading publishes nothing
    ok(api.post(f"/api/approvals/{waiting['id']}/approve", json={}))
    assert listener.topics() >= {"approvals", "tasks", "activity"}  # tasks: it is RUNNING again
    drain()
    assert listener.topics() >= {"approvals", "tasks"}  # approvals: the approved call was carried out

    ask(api)
    (second,) = pending(api)
    listener.topics()
    ok(api.post(f"/api/approvals/{second['id']}/reject", json={"note": "not now"}))
    assert listener.topics() >= {"approvals", "tasks", "activity"}


def test_agents_and_the_structure_publish_their_own_topics(api: TestClient, listener: Listener) -> None:  # noqa: F811
    upazila = make_upazila(api, "Garden")
    assert listener.topics() == {"org"}  # (the structure is not in the audit log)
    ok(api.patch(f"/api/upazilas/{upazila['id']}", json={"name": "Orchard"}))
    assert "org" in listener.topics()
    agent = make_agent(api)  # creates the Study Upazila first
    assert listener.topics() >= {"agents", "org"}
    ok(api.post(f"/api/agents/{agent['id']}/pause"))
    assert listener.topics() == {"agents", "activity"}
    ok(api.patch(f"/api/agents/{agent['id']}", json={"display_name": "Mina Two"}))
    assert "agents" in listener.topics()
    ok(api.request("DELETE", f"/api/upazilas/{upazila['id']}", json={"confirm_name": "Orchard"}))
    assert "org" in listener.topics()


def test_a_schedule_firing_on_another_thread_publishes_tasks(api: TestClient, listener: Listener) -> None:  # noqa: F811
    schedule = new_schedule(api, make_agent(api)["id"])
    assert "tasks" not in listener.topics()  # a schedule by itself is not a task
    job = threading.Thread(target=fire, args=(schedule["id"],))  # what APScheduler does, on its own thread
    job.start()
    job.join(10)
    assert listener.topics() >= {"tasks", "activity"}


def test_reads_refused_requests_and_logins_publish_nothing(api: TestClient, listener: Listener) -> None:  # noqa: F811
    make_agent(api)
    listener.topics()
    for path in ("/api/stats/overview", "/api/agents", "/api/tasks", "/api/map", "/api/approvals", "/api/activity/recent"):
        ok(api.get(path))
    assert api.post("/api/tasks", json={"title": ""}).status_code == 422
    assert api.post("/api/approvals/999/approve", json={}).status_code == 404
    assert api.post("/api/upazilas", json={"name": "Study Upazila"}).status_code == 409  # rolled back
    ok(api.get("/api/auth/sessions"))
    assert listener.topics() == set()


def test_publishing_without_a_stream_is_a_no_op(api: TestClient) -> None:  # noqa: F811
    broadcaster.reset()
    make_agent(api)
    send(api)
    drain()
    broadcaster.publish("tasks")
    assert broadcaster.stream_count == 0


# ---------------------------------------------------------------- coalescing


def test_a_burst_becomes_one_hint_now_and_one_at_the_end() -> None:
    source = Broadcaster(min_interval=0.25)
    stream = Listener(source)
    try:
        for _ in range(200):
            source.publish("tasks")
        last_publish = time.monotonic()
        time.sleep(0.6)
        times = [at for at, topic in stream.received if topic == "tasks"]
        assert len(times) == 2, times  # the first at once, ONE trailing hint for the other 199
        assert times[-1] >= last_publish - 0.01  # the last change is never lost
        assert stream.topics(0) == {"tasks"}
    finally:
        stream.close()


def test_at_most_one_hint_per_topic_per_interval() -> None:
    source = Broadcaster(min_interval=0.25)
    stream = Listener(source)
    try:
        started = time.monotonic()
        while time.monotonic() - started < 1.0:  # a second of constant changes
            source.publish("tasks", "activity")
            time.sleep(0.005)
        time.sleep(0.5)
        for topic in ("tasks", "activity"):
            count = sum(1 for _, seen in stream.received if seen == topic)
            assert 2 <= count <= 6, (topic, count)  # about 1 s / 0.25 s, never the ~200 that were published
    finally:
        stream.close()


def test_topics_do_not_hold_each_other_back() -> None:
    source = Broadcaster(min_interval=5.0)
    stream = Listener(source)
    try:
        source.publish("tasks")
        source.publish("approvals")
        source.publish("agents", "org")
        time.sleep(0.2)
        assert [topic for _, topic in stream.received] == ["tasks", "approvals", "agents", "org"]
    finally:
        stream.close()


def test_a_slow_browser_never_queues_a_topic_twice() -> None:
    async def scenario() -> None:
        source = Broadcaster(min_interval=0.0)
        client = source.subscribe()  # nobody reads it
        for _ in range(500):
            source.publish("tasks", "approvals")
        assert client.queue.qsize() == 2
        assert await client.next(1) == "tasks"
        source.publish("tasks")
        assert client.queue.qsize() == 2  # approvals, and tasks again after it was read

    asyncio.run(scenario())


# ---------------------------------------------------------------- the stream itself


class Stream:
    """One GET /api/events as an ASGI request: no socket, but the whole application —
    middleware, login check, endpoint. `close()` is the browser going away."""

    def __init__(self, app: Any, cookie: str | None) -> None:
        self.app = app
        self.headers_in = [(b"host", b"127.0.0.1:8000")]
        if cookie:
            self.headers_in.append((b"cookie", f"{SESSION_COOKIE}={cookie}".encode()))
        self.status: int | None = None
        self.headers: dict[str, str] = {}
        self.chunks: list[bytes] = []
        self.finished = False
        self._asked = False
        self._gone = asyncio.Event()
        self._news = asyncio.Event()
        self.task: asyncio.Task[None] | None = None

    async def open(self) -> Stream:
        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},  # what uvicorn says
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/events",
            "raw_path": b"/api/events",
            "query_string": b"",
            "root_path": "",
            "headers": self.headers_in,
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 8000),
        }
        self.task = asyncio.create_task(self.app(scope, self._receive, self._send))
        await self.until(lambda: bool(self.chunks) or self.finished)
        return self

    async def _receive(self) -> dict[str, Any]:
        if not self._asked:
            self._asked = True
            return {"type": "http.request", "body": b"", "more_body": False}
        await self._gone.wait()
        return {"type": "http.disconnect"}

    async def _send(self, message: dict[str, Any]) -> None:
        if message["type"] == "http.response.start":
            self.status = message["status"]
            self.headers = {name.decode().lower(): value.decode() for name, value in message["headers"]}
        elif message["type"] == "http.response.body":
            if message.get("body"):
                self.chunks.append(message["body"])
            if not message.get("more_body"):
                self.finished = True
        self._news.set()

    async def until(self, done: Callable[[], bool], timeout: float = 5.0) -> None:
        async def wait() -> None:
            while not done():
                self._news.clear()
                if self.task is not None and self.task.done():
                    assert done(), "the stream ended first"
                    return
                try:
                    await asyncio.wait_for(self._news.wait(), 0.05)
                except TimeoutError:
                    pass

        await asyncio.wait_for(wait(), timeout)

    @property
    def text(self) -> str:
        return b"".join(self.chunks).decode()

    async def close(self) -> None:
        self._gone.set()
        if self.task is not None:
            await asyncio.wait_for(asyncio.gather(self.task, return_exceptions=True), 5)


def session_cookie(api: TestClient) -> str:  # noqa: F811
    cookie = api.cookies.get(SESSION_COOKIE)
    assert cookie
    return cookie


@pytest.fixture
def fresh() -> Iterator[None]:
    broadcaster.reset()
    yield
    broadcaster.reset()


def test_stream_sends_hints_only_and_cleans_up_on_disconnect(api: TestClient, fresh: None) -> None:  # noqa: F811
    make_agent(api)
    cookie = session_cookie(api)

    async def scenario() -> None:
        stream = await Stream(create_app(), cookie).open()
        assert stream.status == 200
        assert stream.headers["content-type"].startswith("text/event-stream")
        assert stream.headers["cache-control"] == "no-store"
        assert stream.chunks == [b": connected\n\n"]
        assert broadcaster.stream_count == 1

        task = await asyncio.to_thread(send, api)
        await stream.until(lambda: 'data: {"topic": "tasks"}\n\n' in stream.text and 'data: {"topic": "activity"}\n\n' in stream.text)
        await asyncio.to_thread(drain)
        await asyncio.sleep(SETTLE)
        # hints only: nothing of the task itself is ever on the stream
        lines = {line for line in stream.text.splitlines() if line}
        assert lines <= {": connected", *(f'data: {{"topic": "{topic}"}}' for topic in live.TOPICS)}, lines
        assert task["title"] not in stream.text and cookie not in stream.text

        await stream.close()  # the browser tab is closed
        assert broadcaster.stream_count == 0
        await asyncio.to_thread(send, api)  # publishing afterwards reaches nobody and breaks nothing

    asyncio.run(scenario())


def test_stream_without_a_session_is_refused(api: TestClient, fresh: None) -> None:  # noqa: F811
    async def scenario() -> None:
        for cookie in (None, "not-a-session"):
            stream = await Stream(create_app(), cookie).open()
            await stream.close()
            assert stream.status == 401 and "Not authenticated" in stream.text
        assert broadcaster.stream_count == 0

    asyncio.run(scenario())


def test_the_21st_stream_gets_503_until_one_closes(api: TestClient, fresh: None) -> None:  # noqa: F811
    cookie = session_cookie(api)
    assert live.MAX_STREAMS == 20 and broadcaster.max_streams == 20

    async def scenario() -> None:
        app = create_app()
        streams = [await Stream(app, cookie).open() for _ in range(20)]
        assert {stream.status for stream in streams} == {200} and broadcaster.stream_count == 20

        refused = await Stream(app, cookie).open()
        await refused.until(lambda: refused.finished)
        assert refused.status == 503 and "Too many live connections (20)" in refused.text
        assert refused.headers["retry-after"] == "5"
        assert broadcaster.stream_count == 20

        # 20 open streams hold no database connection: the API still answers (the pool has 15)
        for _ in range(3):
            await asyncio.gather(*(asyncio.to_thread(api.get, "/api/stats/overview") for _ in range(20)))

        await streams.pop().close()
        assert broadcaster.stream_count == 19
        again = await Stream(app, cookie).open()
        assert again.status == 200 and broadcaster.stream_count == 20

        for stream in (*streams, again, refused):
            await stream.close()
        assert broadcaster.stream_count == 0

    asyncio.run(scenario())


def test_heartbeat_keeps_the_stream_open_and_a_logout_ends_it(
    api: TestClient, fresh: None, monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    assert events.HEARTBEAT_SECONDS == 15.0
    monkeypatch.setattr(events, "HEARTBEAT_SECONDS", 0.05)
    cookie = session_cookie(api)

    async def scenario() -> None:
        stream = await Stream(create_app(), cookie).open()
        await stream.until(lambda: stream.text.count(": ping\n\n") >= 3)  # a comment: the page ignores it
        assert stream.task is not None and not stream.task.done()

        response = await asyncio.to_thread(api.post, "/api/auth/logout")
        assert response.status_code in (200, 204)
        await stream.until(lambda: stream.finished)  # ended by the server at the next heartbeat
        await stream.close()
        assert broadcaster.stream_count == 0

    asyncio.run(scenario())


def test_stopping_the_server_ends_open_streams(api: TestClient, fresh: None) -> None:  # noqa: F811
    cookie = session_cookie(api)

    async def scenario() -> None:
        app = create_app()
        streams = [await Stream(app, cookie).open() for _ in range(3)]
        threading.Thread(target=broadcaster.close_streams).start()  # the signal handler's call
        for stream in streams:
            await stream.until(lambda stream=stream: stream.finished)
            await stream.close()
        assert broadcaster.stream_count == 0

    asyncio.run(scenario())


# ---------------------------------------------------------------- no waiting for the worker's poll


def test_a_new_task_wakes_the_worker_at_once(api: TestClient) -> None:  # noqa: F811
    make_agent(api)
    worker = TaskWorker(poll_seconds=30)  # polling alone would need half a minute
    worker.start()
    try:
        time.sleep(0.2)  # it has looked once and now waits
        started = time.monotonic()
        task = send(api)
        while detail(api, task["id"])["status"] != "SUCCEEDED":
            assert time.monotonic() - started < 5, "the worker was not woken"
            time.sleep(0.02)
    finally:
        worker.stop()
    assert not worker.running


# ---------------------------------------------------------------- map labels: "Ward 1", not "Ward 1: Ward 1"


def test_a_ward_without_a_name_of_its_own_is_labelled_by_its_number_only(api: TestClient) -> None:  # noqa: F811
    upazila = make_upazila(api, "Garden")  # no template: no Unions yet
    union = ok(api.post(f"/api/upazilas/{upazila['id']}/unions", json={"name": "Beds"}), 201)
    wards = f"/api/unions/{union['id']}/wards"
    plain = ok(api.post(wards), 201)  # its name defaults to "Ward 1"
    named = ok(api.post(wards, json={"name": "Roses"}), 201)
    spaced = ok(api.post(wards, json={"name": "ward  3"}), 201)  # the same thing, typed by hand
    other = ok(api.post(wards, json={"name": "Ward 7"}), 201)  # ward 4 called "Ward 7": a real name, keep it
    assert [ward["name"] for ward in (plain, named, spaced, other)] == ["Ward 1", "Roses", "ward  3", "Ward 7"]

    view = ok(api.get(f"/api/map?level=union&id={union['id']}"))
    assert [building["name"] for building in view["buildings"]] == ["Ward 1", "Ward 2: Roses", "Ward 3", "Ward 4: Ward 7"]
    inside = ok(api.get(f"/api/map?level=ward&id={plain['id']}"))
    assert inside["name"] == "Ward 1" and inside["breadcrumb"][-1]["label"] == "Ward 1"
    assert ok(api.get(f"/api/map?level=ward&id={named['id']}"))["name"] == "Ward 2: Roses"

    # the same label in an agent's office path
    agent = make_agent(api, office_id=plain["office"]["id"])
    assert agent["location"]["path"] == "Garden › Beds › Ward 1"


# ---------------------------------------------------------------- a race the live Overview found


def test_feed_survives_a_task_that_finishes_between_its_two_queries(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """GET /api/activity/recent reads the newest tasks, then the newest FINISHED tasks. With live
    updates the Overview asks while the worker is still committing, so a task can finish between
    the two reads; the second read then got the first read's object (still RUNNING) → 500."""
    from sqlalchemy.orm import Session

    from app.api import activity
    from app.db import get_session_factory

    make_agent(api)
    task = send(api)  # QUEUED, not run yet
    real_execute = Session.execute
    reads = {"task": 0}

    def execute(self: Session, statement: Any, *args: Any, **kwargs: Any) -> Any:
        if "FROM task" in str(statement) and "completed_at IS NOT NULL" in str(statement) and reads["task"] == 0:
            reads["task"] += 1
            drain()  # the worker finishes everything exactly between the two reads
        return real_execute(self, statement, *args, **kwargs)

    monkeypatch.setattr(Session, "execute", execute)
    with get_session_factory()() as db:
        feed = activity.recent_activity(limit=20, db=db)
    assert reads["task"] == 1
    finished = [event for event in feed if event.action == "task.succeeded" and event.task_id == task["id"]]
    assert len(finished) == 1 and finished[0].text.endswith("succeeded.")
    assert all(event.time is not None for event in feed)
