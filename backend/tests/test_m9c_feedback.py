"""DEV-M9-C: 👍/👎 on answers and agent results, feature ideas, and the Markdown export."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from fastapi.testclient import TestClient

from app.dbcheck import alembic_config
from app.task_runner import drain
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import make_agent
from tests.test_m6_chat import answer_text, new_chat, rows, say


def _answer_id(api: TestClient, chat_id: int) -> int:  # noqa: F811
    messages = ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))
    return next(message["id"] for message in reversed(messages) if message["role"] == "assistant")


def test_rate_an_answer_change_it_and_take_it_back(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "status")
    answer = _answer_id(api, chat_id)
    assert ok(api.put("/api/feedback", json={"target": "chat_message", "target_id": answer, "rating": -1}))["rating"] == -1
    assert ok(api.put("/api/feedback", json={"target": "chat_message", "target_id": answer, "rating": 1}))["rating"] == 1
    assert rows("SELECT COUNT(*) FROM feedback") == [(1,)]  # one rating per answer
    messages = ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))
    assert [message.get("rating") for message in messages] == [None, 1]
    assert ok(api.put("/api/feedback", json={"target": "chat_message", "target_id": answer, "rating": 0}))["rating"] is None
    assert rows("SELECT COUNT(*) FROM feedback") == [(0,)]


def test_only_assistant_answers_and_existing_things_can_be_rated(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "status")
    question = ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))[0]["id"]
    assert api.put("/api/feedback", json={"target": "chat_message", "target_id": question, "rating": 1}).status_code == 409
    assert api.put("/api/feedback", json={"target": "task", "target_id": 999, "rating": 1}).status_code == 404
    assert api.put("/api/feedback", json={"target": "task", "target_id": 1, "rating": 5}).status_code == 422
    assert api.put("/api/feedback", json={"target": "idea", "target_id": 1, "rating": 1}).status_code == 422


def test_rate_a_result_and_export_everything(api: TestClient) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    chat_id = new_chat(api)["id"]
    found, _ = say(api, chat_id, "@Mina make a week plan")
    drain()
    task_id = next(data for name, data in found if name == "done")["task_id"]
    ok(api.put("/api/feedback", json={"target": "task", "target_id": task_id, "rating": -1}))
    assert ok(api.get(f"/api/feedback/task/{task_id}"))["rating"] == -1
    say(api, chat_id, "status")
    ok(api.put("/api/feedback", json={"target": "chat_message", "target_id": _answer_id(api, chat_id), "rating": 1}))
    found, _ = say(api, chat_id, "idea: a weekly study summary every Sunday")
    assert "Idea" in answer_text(found) and "saved" in answer_text(found)
    ok(api.post("/api/feedback/ideas", json={"text": "dark mode for the map"}), 201)
    assert [idea["text"] for idea in ok(api.get("/api/feedback/ideas"))] == ["dark mode for the map", "a weekly study summary every Sunday"]

    response = api.get("/api/feedback/export.md")
    assert response.status_code == 200 and response.headers["content-type"].startswith("text/markdown")
    assert "attachment" in response.headers["content-disposition"]
    text = response.text
    assert "1 👍, 1 👎, 2 feature idea(s)" in text
    assert f"Task #{task_id} “make a week plan” — SUCCEEDED" in text
    assert "Owner asked: status" in text
    assert "a weekly study summary every Sunday" in text and "dark mode for the map" in text


def test_feedback_needs_a_session(client: TestClient) -> None:
    assert client.get("/api/feedback/export.md").status_code == 401
    assert client.put("/api/feedback", json={"target": "task", "target_id": 1, "rating": 1}).status_code in (401, 403)


def test_0016_upgrade_and_downgrade(env: Path) -> None:
    command.upgrade(alembic_config(), "head")
    command.downgrade(alembic_config(), "0015")
    assert rows("SELECT name FROM sqlite_master WHERE name = 'feedback'") == []
    command.upgrade(alembic_config(), "head")
    assert rows("SELECT name FROM sqlite_master WHERE name = 'feedback'") == [("feedback",)]
