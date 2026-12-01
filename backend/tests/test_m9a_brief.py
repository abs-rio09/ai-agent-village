"""DEV-M9-A: the daily brief — one chat card a day at the owner's time, counted by rule, skipped
when there is nothing to say, never twice."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from app import brief, reminders, scheduler
from app.task_runner import drain
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import make_agent
from tests.test_m6_chat import new_chat, rows, say
from tests.test_m7_ai import NOT_RUNNING, FakeOllama, turn_on, use

DHAKA = ZoneInfo("Asia/Dhaka")


def local(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=DHAKA).astimezone(ZoneInfo("UTC")).replace(tzinfo=None)


def brief_messages() -> list[str]:
    return [row[0] for row in rows("SELECT content FROM chat_message WHERE content LIKE '%Daily brief —%' ORDER BY id")]


def test_nothing_to_say_is_skipped_and_uses_up_the_day(api: TestClient) -> None:  # noqa: F811
    assert brief.send_if_due(now=local("2026-12-01T07:59")) == "not yet"
    assert brief.send_if_due(now=local("2026-12-01T08:00")) == "skipped"
    say(api, new_chat(api)["id"], "remind me to call mum at 6pm")  # something to say now …
    assert brief.send_if_due(now=local("2026-12-01T09:00")) == "done"  # … but today is used up
    assert brief_messages() == []


def test_the_brief_counts_from_the_database_and_comes_once(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    ok(api.put("/api/preferences", json={"brief_time": "00:00"}))  # any hour of the test run is after it
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "remind me to call mum in 2 hours")
    make_agent(api, name="Mina")
    turn_on(api)
    use(monkeypatch, FakeOllama(NOT_RUNNING))
    say(api, chat_id, "@Mina make a week plan")
    drain()  # → FAILED
    at = datetime.now(ZoneInfo("UTC")).replace(tzinfo=None) + timedelta(hours=3)  # the reminder is overdue by then
    assert brief.send_if_due(now=at) == "sent"
    assert brief.send_if_due(now=at + timedelta(seconds=30)) == "done"  # never twice a day
    [text] = brief_messages()
    assert "**Open tasks:** 1" in text  # the reminder; the failed task is not open and "**Waiting for your approval:** 0" in text
    assert "**Failed since yesterday:** 1" in text and "make a week plan — NOT DONE — Ollama is not running" in text
    assert "**Overdue:** 1" in text and "call mum" in text
    conversation = rows("SELECT title FROM conversation WHERE id = (SELECT value FROM app_meta WHERE key = 'brief.conversation_id')")
    assert conversation == [("Daily brief",)]


def test_off_and_time_preferences(api: TestClient) -> None:  # noqa: F811
    assert ok(api.get("/api/preferences"))["brief_time"] == "08:00"
    ok(api.put("/api/preferences", json={"brief_time": "21:30"}))
    say(api, new_chat(api)["id"], "remind me to call mum at 6pm")
    assert brief.send_if_due(now=local("2026-12-01T21:00")) == "not yet"
    ok(api.put("/api/preferences", json={"brief_on": False}))
    assert brief.send_if_due(now=local("2026-12-01T21:31")) == "off"
    assert api.put("/api/preferences", json={"brief_time": "25:00"}).status_code == 422
    assert api.put("/api/preferences", json={"brief_time": "9am"}).status_code == 422


def test_a_new_day_gets_a_new_brief(api: TestClient) -> None:  # noqa: F811
    say(api, new_chat(api)["id"], "remind me to call mum tomorrow at 9am")
    assert brief.send_if_due(now=local("2030-01-01T08:00")) == "sent"  # overdue by then
    assert brief.send_if_due(now=local("2030-01-02T08:01")) == "sent"
    assert len(brief_messages()) == 2


def test_the_scheduler_has_the_brief_job() -> None:
    assert scheduler.BRIEF_JOB == "system:brief" and reminders.REMINDER == "reminder"
