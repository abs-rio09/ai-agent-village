"""DEV-TASK-01: due times for reminders, "mark done" for held tasks, due dates in the facts."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient

from app.ai.context import village_facts
from app.db import get_session_factory, utcnow
from app.dbcheck import alembic_config, check
from app.due import describe, parse_due
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_tasks import detail, send
from tests.test_m6_chat import answer_text, new_chat, rows, say
from tests.test_m7_ai import done_of

DHAKA = ZoneInfo("Asia/Dhaka")
NOW = datetime(2026, 12, 1, 6, 0)  # Tue 01 Dec 2026, 12:00 in Dhaka (UTC+6)


def local(text: str) -> str | None:
    due = parse_due(text, NOW, DHAKA)
    return None if due.due_at is None else describe(due.due_at, DHAKA)


# ---------------------------------------------------------------- the parser


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("remind me to call mum tomorrow at 9am", "Wed 02 Dec, 09:00 (Asia/Dhaka)"),
        ("remind me tomorrow at 14:30", "Wed 02 Dec, 14:30 (Asia/Dhaka)"),
        ("remind me tomorrow morning at 8", "Wed 02 Dec, 08:00 (Asia/Dhaka)"),
        ("remind me tonight at 8", "Tue 01 Dec, 20:00 (Asia/Dhaka)"),
        ("remind me at 10am", "Wed 02 Dec, 10:00 (Asia/Dhaka)"),  # 10:00 today has passed → tomorrow
        ("remind me at 3 pm", "Tue 01 Dec, 15:00 (Asia/Dhaka)"),
        ("remind me at noon tomorrow", "Wed 02 Dec, 12:00 (Asia/Dhaka)"),
        ("remind me in 2 hours", "Tue 01 Dec, 14:00 (Asia/Dhaka)"),
        ("remind me in 30 minutes", "Tue 01 Dec, 12:30 (Asia/Dhaka)"),
        ("remind me in half an hour", "Tue 01 Dec, 12:30 (Asia/Dhaka)"),
        ("remind me in an hour", "Tue 01 Dec, 13:00 (Asia/Dhaka)"),
        ("remind me in 3 days", "Fri 04 Dec, 12:00 (Asia/Dhaka)"),
        ("remind me on Friday at 5pm", "Fri 04 Dec, 17:00 (Asia/Dhaka)"),
        ("remind me on fri at 9:15 am", "Fri 04 Dec, 09:15 (Asia/Dhaka)"),
        ("remind me tuesday at 1pm", "Tue 01 Dec, 13:00 (Asia/Dhaka)"),  # today, still ahead
        ("remind me tuesday at 11am", "Tue 08 Dec, 11:00 (Asia/Dhaka)"),  # today has passed → next week
        ("remind me the day after tomorrow at 7 pm", "Thu 03 Dec, 19:00 (Asia/Dhaka)"),
    ],
)
def test_clear_times(text: str, expected: str) -> None:
    assert parse_due(text, NOW, DHAKA).question is None
    assert local(text) == expected


@pytest.mark.parametrize(
    ("text", "asks"),
    [
        ("remind me tomorrow", "What time tomorrow?"),
        ("remind me on Friday", "What time on Friday?"),
        ("remind me tonight", "What time tonight?"),
        ("remind me at 7", "is that am or pm?"),
        ("remind me later", "When exactly?"),
        ("remind me next week", "When exactly?"),
        ("remind me at 25:00", "I could not read the time"),
        ("remind me today at 9am", "has already passed"),
    ],
)
def test_unclear_times_ask_and_never_guess(text: str, asks: str) -> None:
    due = parse_due(text, NOW, DHAKA)
    assert due.due_at is None and due.question is not None
    assert asks in due.question and "I did not guess" in due.question


def test_no_time_words_means_no_due_date_and_no_question() -> None:
    due = parse_due("remind me to call mum", NOW, DHAKA)
    assert due.due_at is None and due.question is None


def test_result_is_naive_utc() -> None:
    due = parse_due("remind me tomorrow at 9am", NOW, DHAKA).due_at
    assert due == datetime(2026, 12, 2, 3, 0) and due.tzinfo is None


# ---------------------------------------------------------------- migration


def test_0013_upgrade_and_downgrade(env: Path) -> None:
    config = alembic_config()
    command.upgrade(config, "0012")
    assert "due_at" not in {row[1] for row in rows("PRAGMA table_info('task')")}
    command.upgrade(config, "0013")
    assert "due_at" in {row[1] for row in rows("PRAGMA table_info('task')")}
    assert rows("SELECT value FROM app_meta WHERE key = 'schema_version'") == [("13",)]
    command.downgrade(config, "0012")
    assert "due_at" not in {row[1] for row in rows("PRAGMA table_info('task')")}
    assert {"task", "approval", "agent_message"} <= {name for (name,) in rows("SELECT name FROM sqlite_master WHERE type = 'table'")}
    command.upgrade(config, "head")
    assert check()["current"] == "0015"  # 0014 (DEV-TASK-02) task.reminded_at, 0015 (DEV-WORK-03) schedule reminders


# ---------------------------------------------------------------- chat


def test_remind_me_with_a_time_sets_due_at(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remind me to call Rahim in 2 hours")
    reply = answer_text(found)
    assert "personal reminder" in reply and ", due **" in reply and "(Asia/Dhaka)" in reply
    task = detail(api, done_of(found)["task_id"])
    due = datetime.fromisoformat(task["due_at"]).replace(tzinfo=None)
    expected = utcnow() + timedelta(hours=2)
    assert abs((due - expected).total_seconds()) < 60


def test_remind_me_with_an_unclear_time_asks_and_creates_nothing(api: TestClient) -> None:  # noqa: F811
    before = len(ok(api.get("/api/tasks")))
    found, _ = say(api, new_chat(api)["id"], "remind me to call Rahim tomorrow")
    reply = answer_text(found)
    assert "NOT DONE" in reply and "What time tomorrow?" in reply
    assert done_of(found).get("task_id") is None
    assert len(ok(api.get("/api/tasks"))) == before


def test_remind_me_without_time_words_still_works_without_a_due_date(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remind me to water the plants")
    task = detail(api, done_of(found)["task_id"])
    assert task["kind"] == "reminder" and task["due_at"] is None


# ---------------------------------------------------------------- mark done


def test_mark_done_finishes_a_held_task(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remind me to water the plants")
    task_id = done_of(found)["task_id"]
    done = ok(api.post(f"/api/tasks/{task_id}/done"))
    assert done["status"] == "SUCCEEDED" and done["completed_at"] is not None
    assert "Marked done by" in done["output"]
    again = api.post(f"/api/tasks/{task_id}/done")
    assert again.status_code == 409 and "already SUCCEEDED" in again.json()["detail"]


def test_mark_done_refuses_an_agents_task_and_a_cancelled_one(api: TestClient) -> None:  # noqa: F811
    request = send(api, "make a study plan")
    refused = api.post(f"/api/tasks/{request['id']}/done")
    assert refused.status_code == 409 and "reminder or a general task" in refused.json()["detail"]
    assert detail(api, request["id"])["status"] == "QUEUED"

    found, _ = say(api, new_chat(api)["id"], "remind me to water the plants")
    task_id = done_of(found)["task_id"]
    ok(api.post(f"/api/tasks/{task_id}/cancel"))
    assert api.post(f"/api/tasks/{task_id}/done").status_code == 409
    assert api.post("/api/tasks/999999/done").status_code == 404


# ---------------------------------------------------------------- facts


def test_facts_show_the_due_time(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remind me to call Rahim tomorrow at 9am")
    task_id = done_of(found)["task_id"]
    with get_session_factory()() as db:
        text = village_facts(db)
    line = next(line for line in text.splitlines() if line.startswith(f"- #{task_id} "))
    assert line.endswith(":00") and ", due " in line and " 09:00" in line


def test_due_words_say_today_tomorrow_or_overdue() -> None:
    """DEV-QA-01: qwen2.5:1.5b called a reminder due today "tomorrow"; the facts now say it."""
    from app.ai.context import due_words

    now = NOW  # Tue 01 Dec 12:00 Dhaka
    assert due_words(datetime(2026, 12, 1, 9, 0), now, DHAKA) == "due today (Tue 01 Dec) 15:00"
    assert due_words(datetime(2026, 12, 2, 3, 0), now, DHAKA) == "due tomorrow (Wed 02 Dec) 09:00"
    assert due_words(datetime(2026, 12, 4, 11, 0), now, DHAKA) == "due Fri 04 Dec 17:00"
    assert due_words(datetime(2026, 12, 1, 5, 0), now, DHAKA) == "OVERDUE since Tue 01 Dec 11:00"
    # local midnight decides the day, not UTC: 23:30 Dhaka today is 17:30 UTC
    assert due_words(datetime(2026, 12, 1, 17, 30), now, DHAKA) == "due today (Tue 01 Dec) 23:30"
    assert due_words(datetime(2026, 12, 1, 18, 30), now, DHAKA) == "due tomorrow (Wed 02 Dec) 00:30"
