"""M6 Chat Part A: conversations, messages, the streamed Demo answer, search, migration 0011."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from fastapi.testclient import TestClient

from app import chat
from app.api import chat as chat_api
from app.config import get_settings
from app.dbcheck import alembic_config, check
from tests.conftest import BASE_URL
from tests.test_m2_org import api, delete, ok  # noqa: F401  (api is a fixture)


@pytest.fixture(autouse=True)
def _no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat_api, "CHUNK_DELAY", 0)


def events_of(body: str) -> list[tuple[str, dict[str, Any]]]:
    """Parse a text/event-stream body into (event, data) pairs."""
    found = []
    for block in body.split("\n\n"):
        if not block.strip():
            continue
        name, data = "message", ""
        for line in block.split("\n"):
            if line.startswith("event: "):
                name = line[len("event: ") :]
            elif line.startswith("data: "):
                data += line[len("data: ") :]
        found.append((name, json.loads(data)))
    return found


def new_chat(api: TestClient, **body: Any) -> dict[str, Any]:  # noqa: F811
    return ok(api.post("/api/chat/conversations", json=body or None), 201)


def say(api: TestClient, conversation_id: int, text: str) -> tuple[list[tuple[str, dict[str, Any]]], Any]:  # noqa: F811
    response = api.post(f"/api/chat/conversations/{conversation_id}/messages", json={"content": text})
    assert response.status_code == 200, response.text
    return events_of(response.text), response


def answer_text(found: list[tuple[str, dict[str, Any]]]) -> str:
    return "".join(data["text"] for name, data in found if name == "token")


def rows(sql: str) -> list[tuple[Any, ...]]:
    with sqlite3.connect(get_settings().db_file) as connection:
        return connection.execute(sql).fetchall()


# ---------------------------------------------------------------- migration


def test_0011_upgrade_and_downgrade(env: Path) -> None:
    config = alembic_config()
    command.upgrade(config, "0010")
    assert not rows("SELECT name FROM sqlite_master WHERE name IN ('conversation', 'chat_message')")
    command.upgrade(config, "0011")
    assert check()["current"] == "0011"
    assert rows("SELECT value FROM app_meta WHERE key = 'schema_version'") == [("11",)]
    tables = {name for (name,) in rows("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"conversation", "chat_message"} <= tables
    indexes = {name for (name,) in rows("SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert "ix_chat_message_conversation_created" in indexes
    columns = [row[2] for row in rows("PRAGMA index_info('ix_chat_message_conversation_created')")]
    assert columns == ["conversation_id", "created_at"]
    command.downgrade(config, "0010")
    assert check()["current"] == "0010"
    assert not rows("SELECT name FROM sqlite_master WHERE name IN ('conversation', 'chat_message')")
    assert rows("SELECT value FROM app_meta WHERE key = 'schema_version'") == [("10",)]
    assert {"task", "approval", "document"} <= {name for (name,) in rows("SELECT name FROM sqlite_master WHERE type = 'table'")}
    command.upgrade(config, "head")
    assert check()["current"] == "0016"  # 0012 chat_message.model, 0013 task.due_at, 0014 task.reminded_at, 0015 schedule reminders, 0016 feedback


def test_one_alembic_head() -> None:
    from alembic.script import ScriptDirectory

    assert ScriptDirectory.from_config(alembic_config()).get_heads() == ["0016"]


# ---------------------------------------------------------------- auth


def test_every_chat_route_needs_a_session(client: TestClient) -> None:
    from tests.test_part_b_auth import do_setup

    do_setup(client)
    conversation = ok(client.post("/api/chat/conversations"), 201)
    client.cookies.clear()
    calls = [
        ("GET", "/api/chat/conversations", None),
        ("POST", "/api/chat/conversations", {}),
        ("PATCH", f"/api/chat/conversations/{conversation['id']}", {"title": "x"}),
        ("DELETE", f"/api/chat/conversations/{conversation['id']}", None),
        ("GET", f"/api/chat/conversations/{conversation['id']}/messages", None),
        ("POST", f"/api/chat/conversations/{conversation['id']}/messages", {"content": "help"}),
        ("GET", "/api/chat/search?q=x", None),
    ]
    for method, path, body in calls:
        response = client.request(method, path, json=body)
        assert response.status_code == 401, (method, path, response.status_code)
    assert rows("SELECT COUNT(*) FROM chat_message") == [(0,)]


# ---------------------------------------------------------------- conversations CRUD


def test_create_list_rename_delete(api: TestClient) -> None:  # noqa: F811
    first = new_chat(api)
    assert first["title"] == chat.DEFAULT_TITLE
    second = new_chat(api, title="  Exam plan  ")
    assert second["title"] == "Exam plan"
    assert [row["id"] for row in ok(api.get("/api/chat/conversations"))] == [second["id"], first["id"]]

    renamed = ok(api.patch(f"/api/chat/conversations/{first['id']}", json={"title": "Shop ideas"}))
    assert renamed["title"] == "Shop ideas"
    assert api.patch(f"/api/chat/conversations/{first['id']}", json={"title": "   "}).status_code == 422
    assert api.patch(f"/api/chat/conversations/{first['id']}", json={"title": "x" * 121}).status_code == 422
    assert api.patch("/api/chat/conversations/999", json={"title": "x"}).status_code == 404

    say(api, first["id"], "help")
    assert rows(f"SELECT COUNT(*) FROM chat_message WHERE conversation_id = {first['id']}") == [(2,)]
    assert delete(api, f"/api/chat/conversations/{first['id']}").status_code == 204
    assert rows(f"SELECT COUNT(*) FROM chat_message WHERE conversation_id = {first['id']}") == [(0,)]
    assert [row["id"] for row in ok(api.get("/api/chat/conversations"))] == [second["id"]]
    assert delete(api, f"/api/chat/conversations/{first['id']}").status_code == 404
    assert api.get(f"/api/chat/conversations/{first['id']}/messages").status_code == 404


def test_unknown_fields_are_refused(api: TestClient) -> None:  # noqa: F811
    assert api.post("/api/chat/conversations", json={"title": "a", "x": 1}).status_code == 422
    conversation = new_chat(api)
    assert api.post(f"/api/chat/conversations/{conversation['id']}/messages", json={"content": ""}).status_code == 422
    assert (
        api.post(f"/api/chat/conversations/{conversation['id']}/messages", json={"content": "x" * 8001}).status_code
        == 422
    )
    assert api.post("/api/chat/conversations/999/messages", json={"content": "help"}).status_code == 404


# ---------------------------------------------------------------- the streamed answer


def test_answer_streams_tokens_then_done_and_both_messages_are_saved(api: TestClient) -> None:  # noqa: F811
    conversation = new_chat(api)
    found, response = say(api, conversation["id"], "help")
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["cache-control"] == "no-store"
    names = [name for name, _ in found]
    assert names[-1] == "done" and set(names[:-1]) == {"token"} and len(names) > 3
    assert all(len(data["text"]) <= chat.CHUNK_CHARS for name, data in found if name == "token")
    done = found[-1][1]
    assert done["provider"] == "demo" and done["task_id"] is None

    messages = ok(api.get(f"/api/chat/conversations/{conversation['id']}/messages"))
    assert [(m["role"], m["provider"]) for m in messages] == [("user", None), ("assistant", "demo")]
    assert messages[0]["content"] == "help" and messages[0]["id"] == done["user_message_id"]
    assert messages[1]["id"] == done["message_id"]
    assert messages[1]["content"] == answer_text(found) == chat.help_text()


def test_the_wire_format_is_event_lines_with_json_data(api: TestClient) -> None:  # noqa: F811
    conversation = new_chat(api)
    response = api.post(f"/api/chat/conversations/{conversation['id']}/messages", json={"content": "hello"})
    blocks = [block for block in response.text.split("\n\n") if block]
    assert blocks[0].startswith("event: token\ndata: {")
    assert blocks[-1].startswith("event: done\ndata: {")
    assert response.text.endswith("\n\n")


def test_demo_is_honest_and_never_claims_to_be_an_ai_model(api: TestClient) -> None:  # noqa: F811
    conversation = new_chat(api)
    for question in ("What is the capital of France?", "write me a poem", "hello", "help"):
        found, _ = say(api, conversation["id"], question)
        text = answer_text(found)
        assert "Demo mode" in text, question
        assert "I am Claude" not in text and "as an AI" not in text.lower()
    found, _ = say(api, conversation["id"], "What is the capital of France?")
    assert "cannot answer open questions" in answer_text(found)
    assert "Paris" not in answer_text(found)


def test_status_counts_come_from_the_database(api: TestClient) -> None:  # noqa: F811
    from tests.test_m4_approvals import ask, support_agent

    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "status")
    text = answer_text(found)
    assert "Running tasks: **0**" in text and "**0** pending approval request(s)" in text

    support_agent(api)
    ask(api)  # the agent's task now waits for the Chairman's approval
    found, _ = say(api, conversation["id"], "what's the status?")
    text = answer_text(found)
    assert "Waiting for your approval: **1** task(s), **1** pending approval request(s)" in text
    assert "/approvals" in text


def test_bangla_text_is_stored_and_streamed_unchanged(api: TestClient) -> None:  # noqa: F811
    conversation = new_chat(api)
    bangla = "আমার পরীক্ষা শুক্রবার"
    found, response = say(api, conversation["id"], bangla)
    assert "\\u09" not in response.text  # sent as UTF-8, not escaped
    messages = ok(api.get(f"/api/chat/conversations/{conversation['id']}/messages"))
    assert messages[0]["content"] == bangla
    assert ok(api.get("/api/chat/conversations"))[0]["title"] == bangla
    found, _ = say(api, conversation["id"], "সাহায্য")
    assert answer_text(found) == chat.help_text()


def test_first_message_names_a_new_chat_but_not_a_renamed_one(api: TestClient) -> None:  # noqa: F811
    unnamed = new_chat(api)
    say(api, unnamed["id"], "Plan my week of revision for the physics exam on Friday please, thanks a lot")
    title = ok(api.get("/api/chat/conversations"))[0]["title"]
    assert title.startswith("Plan my week") and title.endswith("…") and len(title) <= 61
    named = new_chat(api, title="Mine")
    say(api, named["id"], "help")
    assert next(c for c in ok(api.get("/api/chat/conversations")) if c["id"] == named["id"])["title"] == "Mine"


def test_a_failing_responder_sends_an_error_event_and_keeps_the_question(
    api: TestClient, monkeypatch: pytest.MonkeyPatch  # noqa: F811
) -> None:
    def broken(*_args: Any) -> chat.Answer:
        raise RuntimeError("boom")

    monkeypatch.setattr(chat_api, "answer_for", broken)
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "help")
    assert [name for name, _ in found] == ["error"]
    assert "boom" not in json.dumps(found)
    messages = ok(api.get(f"/api/chat/conversations/{conversation['id']}/messages"))
    assert [m["role"] for m in messages] == ["user"]


def test_a_stopped_answer_keeps_what_was_sent(api: TestClient) -> None:  # noqa: F811
    import asyncio

    conversation = new_chat(api)

    async def read_two_then_stop() -> None:
        stream = chat_api._stream(conversation["id"], 0, chat.Answer(chat.help_text()))
        await stream.__anext__()
        await stream.__anext__()
        await stream.aclose()  # what Starlette does when the browser goes away

    asyncio.run(read_two_then_stop())
    messages = ok(api.get(f"/api/chat/conversations/{conversation['id']}/messages"))
    assert len(messages) == 1 and messages[0]["role"] == "assistant"
    assert messages[0]["content"] == chat.help_text()[: 2 * chat.CHUNK_CHARS] + chat_api.STOPPED_NOTE


# ---------------------------------------------------------------- search


def test_search_finds_titles_and_messages_literally(api: TestClient) -> None:  # noqa: F811
    exam = new_chat(api, title="Exam week")
    shop = new_chat(api, title="Shop")
    say(api, shop["id"], "Order 100% cotton shirts for the shop_front")
    say(api, exam["id"], "পরীক্ষা প্রস্তুতি")

    hits = ok(api.get("/api/chat/search", params={"q": "exam"}))
    assert [(h["conversation_id"], h["message_id"]) for h in hits] == [(exam["id"], None)]

    hits = ok(api.get("/api/chat/search", params={"q": "100%"}))
    assert [h["conversation_id"] for h in hits] == [shop["id"]] and "100% cotton" in hits[0]["snippet"]
    assert ok(api.get("/api/chat/search", params={"q": "1_0"})) == []  # _ is not a wildcard
    assert ok(api.get("/api/chat/search", params={"q": "%"}))[0]["conversation_id"] == shop["id"]
    hits = ok(api.get("/api/chat/search", params={"q": "COTTON"}))
    assert hits and hits[0]["title"] == "Shop"
    hits = ok(api.get("/api/chat/search", params={"q": "প্রস্তুতি"}))
    assert [h["conversation_id"] for h in hits] == [exam["id"]]
    assert ok(api.get("/api/chat/search", params={"q": "nothing like this"})) == []
    assert api.get("/api/chat/search", params={"q": ""}).status_code == 422


# ---------------------------------------------------------------- live hints


def test_chat_writes_publish_the_chat_hint_only() -> None:
    from app import live

    assert "chat" in live.TOPICS
    assert live.TABLE_TOPICS["conversation"] == ("chat",)
    assert live.TABLE_TOPICS["chat_message"] == ("chat",)


def test_chat_commit_publishes_a_chat_topic(api: TestClient) -> None:  # noqa: F811
    from app import live

    seen: list[frozenset[str]] = []
    remove = live.on_commit(seen.append)
    try:
        conversation = new_chat(api)
        say(api, conversation["id"], "help")
    finally:
        remove()
    assert seen and all(topics == frozenset({"chat"}) for topics in seen)


def test_base_url_is_loopback() -> None:
    assert BASE_URL.startswith("http://127.0.0.1")


# ---------------------------------------------------------------- M6 Chat C: work, @mentions, approvals


def _tasks() -> list[tuple[Any, ...]]:
    return rows("SELECT id, kind, assigned_agent_id, status, title FROM task WHERE kind != 'health_check' ORDER BY id")


def _done(found: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    assert found[-1][0] == "done", found
    return found[-1][1]


def test_a_work_message_becomes_a_routed_task_with_the_right_agent(api: TestClient) -> None:  # noqa: F811
    from app.task_runner import drain
    from tests.test_m3_agents import make_agent

    mina = make_agent(api, name="Mina")
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "Please make a revision plan for my exam on Friday")
    done = _done(found)
    text = answer_text(found)
    assert done["task_id"] is not None and done["provider"] == "demo"
    assert f"Task **#{done['task_id']}** was created" in text and "**Mina**" in text
    assert "done" not in text.lower().replace("will not call it done", "")  # never claims the work is done

    task = ok(api.get(f"/api/tasks/{done['task_id']}"))
    assert task["kind"] == "request" and task["status"] == "QUEUED"
    assert task["input"]["source"] == "chat" and task["input"]["conversation_id"] == conversation["id"]
    assert task["title"] == "Please make a revision plan for my exam on Friday"
    saved = ok(api.get(f"/api/chat/conversations/{conversation['id']}/messages"))[-1]
    assert saved["task_id"] == done["task_id"] and saved["agent_id"] == mina["id"]

    drain()
    task = ok(api.get(f"/api/tasks/{done['task_id']}"))
    assert task["status"] == "SUCCEEDED"
    assert [child["assigned_agent"]["id"] for child in task["children"]] == [mina["id"]]


def test_work_nobody_can_take_becomes_a_general_task_of_the_central_manager(api: TestClient) -> None:  # noqa: F811
    """DEV-ROUTE-01: no longer NOT DONE — the Central Manager keeps it open as a general task."""
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "make a revision plan for my exam")  # Study matched, but no agent
    text = answer_text(found)
    assert "general task, kept by the Central Manager" in text and "no routing keyword matched" in text
    task_id = _done(found)["task_id"]
    assert task_id is not None and [row[:2] + row[3:4] for row in _tasks()] == [(task_id, "general", "ASSIGNED")]

    from tests.test_m3_agents import make_agent

    make_agent(api, name="Mina")  # a study agent exists, but nothing matches "coffee"
    found, _ = say(api, conversation["id"], "make me a coffee")
    assert "general task, kept by the Central Manager" in answer_text(found)
    assert len(_tasks()) == 2

def test_an_at_mention_goes_straight_to_that_agent_case_insensitive(api: TestClient) -> None:  # noqa: F811
    from app.task_runner import drain
    from tests.test_m3_agents import make_agent

    mina = make_agent(api, name="Mina Rahman")
    make_agent(api, name="Mina")  # a shorter name must not win over the longer one
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "@mina rahman, make flashcards for chapter 3")
    done = _done(found)
    assert "**Mina Rahman**" in answer_text(found) and "not routed" in answer_text(found)
    assert _tasks() == [(done["task_id"], "direct", mina["id"], "ASSIGNED", "make flashcards for chapter 3")]
    task = ok(api.get(f"/api/tasks/{done['task_id']}"))
    assert task["input"]["mention"] == "Mina Rahman"

    drain()
    task = ok(api.get(f"/api/tasks/{done['task_id']}"))
    assert task["status"] == "SUCCEEDED" and task["output"].startswith("[Demo]")
    assert task["child_count"] == 0  # not routed by the Central Manager

    found, _ = say(api, conversation["id"], "do this for @Mina: list my exam topics")
    assert _tasks()[-1][1:] == ("direct", ok(api.get("/api/agents"))[-1]["id"], "ASSIGNED", "do this for: list my exam topics")


def test_unknown_paused_and_empty_mentions_are_not_done(api: TestClient) -> None:  # noqa: F811
    from tests.test_m3_agents import make_agent

    mina = make_agent(api, name="Mina")
    conversation = new_chat(api)

    found, _ = say(api, conversation["id"], "@Minna make a study plan")
    text = answer_text(found)
    assert text.startswith("**NOT DONE**") and "no agent called 'Minna'" in text and "Did you mean @Mina?" in text
    found, _ = say(api, conversation["id"], "@Zzzz make a plan")
    assert "No agent has a similar name." in answer_text(found)

    found, _ = say(api, conversation["id"], "@Mina")
    assert "does not say what to do" in answer_text(found)

    ok(api.post(f"/api/agents/{mina['id']}/pause"))
    found, _ = say(api, conversation["id"], "@Mina make a study plan")
    assert "'Mina' is paused" in answer_text(found)
    assert _tasks() == []
    assert all(m["task_id"] is None for m in ok(api.get(f"/api/chat/conversations/{conversation['id']}/messages")))


def test_mentioning_the_central_manager_routes_the_request(api: TestClient) -> None:  # noqa: F811
    from tests.test_m3_agents import central_manager, make_agent

    make_agent(api, name="Mina")
    manager = central_manager(api)
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], f"@{manager['display_name']} prepare my exam timetable")
    assert _tasks()[-1][1] == "request" and _done(found)["task_id"] == _tasks()[-1][0]


def test_a_sensitive_action_from_chat_waits_for_approval_and_no_bypass(api: TestClient) -> None:  # noqa: F811
    from app.task_runner import drain
    from tests.test_m4_approvals import support_agent

    sumi = support_agent(api)
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "@Sumi send message to customer about the late parcel")
    task_id = _done(found)["task_id"]
    drain()
    task = ok(api.get(f"/api/tasks/{task_id}"))
    assert task["status"] == "WAITING_APPROVAL" and task["pending_approval_id"] is not None
    approval = ok(api.get(f"/api/approvals/{task['pending_approval_id']}"))
    assert approval["status"] == "PENDING" and approval["agent"]["id"] == sumi["id"]
    assert rows(f"SELECT COUNT(*) FROM audit_log WHERE task_id = {task_id} AND action = 'tool.executed'") == [(0,)]

    ok(api.post(f"/api/approvals/{approval['id']}/approve", json={"note": ""}))
    drain()
    assert ok(api.get(f"/api/tasks/{task_id}"))["status"] == "SUCCEEDED"

    # and a rejection fails the task
    found, _ = say(api, conversation["id"], "@Sumi send message to customer about the refund")
    second = _done(found)["task_id"]
    drain()
    pending_id = ok(api.get(f"/api/tasks/{second}"))["pending_approval_id"]
    ok(api.post(f"/api/approvals/{pending_id}/reject", json={"note": ""}))
    assert ok(api.get(f"/api/tasks/{second}"))["status"] == "FAILED"


def test_an_agent_without_the_permission_gets_no_approval_from_chat(api: TestClient) -> None:  # noqa: F811
    from app.task_runner import drain
    from tests.test_m3_agents import make_agent

    make_agent(api, name="Mina")  # a study agent: no external-message tool
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "@Mina send message to customer now")
    task_id = _done(found)["task_id"]
    drain()
    task = ok(api.get(f"/api/tasks/{task_id}"))
    assert task["status"] == "FAILED" and "refused" in (task["error"] or "").lower()
    assert ok(api.get("/api/approvals?status=PENDING")) == []


def test_questions_are_not_work(api: TestClient) -> None:  # noqa: F811
    from tests.test_m3_agents import make_agent

    make_agent(api, name="Mina")
    conversation = new_chat(api)
    for text in ("what do you do?", "status", "help", "how can I make a plan?", "email me@example.org"):
        say(api, conversation["id"], text)
    assert _tasks() == []
