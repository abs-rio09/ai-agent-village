"""DEV-WORK-04: a FAILED task can be retried — a new attempt with the same input, linked to the
old one, posted to the chat the old one came from."""

from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.task_runner import drain
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import make_agent
from tests.test_m3_tasks import detail
from tests.test_m6_chat import new_chat, rows, say
from tests.test_m7_ai import NOT_RUNNING, FakeOllama, done_of, turn_on, use
from tests.test_work01 import answers


def failed_direct(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> tuple[dict[str, Any], int, dict[str, Any]]:  # noqa: F811
    """A direct task for Mina that FAILED because Ollama was down. (task, chat id, agent)."""
    mina = make_agent(api, name="Mina")
    turn_on(api)
    use(monkeypatch, FakeOllama(NOT_RUNNING))
    chat_id = new_chat(api)["id"]
    found, _ = say(api, chat_id, "@Mina make a week plan")
    drain()
    task = detail(api, done_of(found)["task_id"])
    assert task["status"] == "FAILED" and "not running" in task["error"]
    return task, chat_id, mina


def test_retry_makes_a_linked_new_attempt_that_can_succeed(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    old, chat_id, mina = failed_direct(api, monkeypatch)
    use(monkeypatch, answers("## Plan\nSTATUS: DONE"))  # Ollama is back
    new = ok(api.post(f"/api/tasks/{old['id']}/retry"), 201)
    assert new["id"] != old["id"] and (new["title"], new["kind"]) == (old["title"], "direct")
    assert new["assigned_agent"]["id"] == mina["id"]
    assert new["input"]["retry_of"] == old["id"] and new["input"]["attempt"] == 2
    assert new["input"]["request"] == old["input"]["request"]
    again = detail(api, old["id"])
    assert again["status"] == "FAILED" and again["input"]["retried_as"] == new["id"]  # the old attempt keeps its reason
    drain()
    assert detail(api, new["id"])["status"] == "SUCCEEDED"
    messages = ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))
    assert messages[-1]["task_id"] == new["id"] and "Retry** of task" in messages[-1]["content"]
    assert rows("SELECT COUNT(*) FROM audit_log WHERE action = 'task.retried'") == [(1,)]


def test_a_task_is_retried_once_and_only_when_failed(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    old, _chat, _mina = failed_direct(api, monkeypatch)
    new = ok(api.post(f"/api/tasks/{old['id']}/retry"), 201)
    assert api.post(f"/api/tasks/{old['id']}/retry").status_code == 409  # already retried
    assert api.post(f"/api/tasks/{new['id']}/retry").status_code == 409  # not FAILED (yet)


def test_retry_refused_while_the_agent_is_paused(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    old, _chat, mina = failed_direct(api, monkeypatch)
    ok(api.post(f"/api/agents/{mina['id']}/pause"))
    response = api.post(f"/api/tasks/{old['id']}/retry")
    assert response.status_code == 409 and "paused" in response.json()["detail"]


def test_a_failed_request_is_routed_again(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    turn_on(api)
    use(monkeypatch, FakeOllama(NOT_RUNNING))
    found, _ = say(api, new_chat(api)["id"], "make revision notes for my exam")
    drain()
    old = detail(api, done_of(found)["task_id"])
    assert old["status"] == "FAILED" and old["kind"] == "request"
    use(monkeypatch, answers("Notes.\nSTATUS: DONE"))
    new = ok(api.post(f"/api/tasks/{old['id']}/retry"), 201)
    assert new["status"] == "QUEUED" and new["assigned_agent"] is None
    drain()
    assert detail(api, new["id"])["status"] == "SUCCEEDED"
    child = detail(api, old["id"])["children"][0]
    assert api.post(f"/api/tasks/{child['id']}/retry").status_code == 409  # a child: retry its request


def test_retry_needs_a_session(client: TestClient) -> None:
    assert client.post("/api/tasks/1/retry").status_code in (401, 403)
