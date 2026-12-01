"""DEV-WORK-03: recurring reminders — parsed from the chat, kept as schedules, one reminder task
per occurrence that fires once (also after a restart), pause/delete on the Schedules page."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from alembic import command
from fastapi.testclient import TestClient

from app import recurring, reminders, scheduler
from app.db import get_session_factory
from app.dbcheck import alembic_config
from app.models import Schedule
from tests.test_m2_org import api, delete, ok  # noqa: F401  (api is a fixture)
from tests.test_m5_fix01_events import listener  # noqa: F401  (a fixture)
from tests.test_m6_chat import answer_text, new_chat, rows, say

DHAKA = ZoneInfo("Asia/Dhaka")


def local(text: str) -> datetime:
    """A Dhaka wall-clock time → naive UTC."""
    return datetime.fromisoformat(text).replace(tzinfo=DHAKA).astimezone(ZoneInfo("UTC")).replace(tzinfo=None)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("remind me every day at 9pm to drink water", ("daily", None, "21:00", None, "drink water")),
        ("remind me to take medicine every day at 9pm", ("daily", None, "21:00", None, "take medicine")),
        ("remind me every Monday at 8am to call mum", ("daily", None, "08:00", 0, "call mum")),
        ("every 2 hours drink water", ("interval", 120, None, None, "drink water")),
        ("remind me every night at 10 to read", ("daily", None, "22:00", None, "read")),
        ("remind me daily at 21:30 to journal", ("daily", None, "21:30", None, "journal")),
        ("every fri at 5:30 pm water the plants", ("daily", None, "17:30", 4, "water the plants")),
    ],
)
def test_parse_clear_repeats(text: str, expected: tuple[Any, ...]) -> None:
    rule = recurring.parse(text)
    assert rule is not None and rule.question is None
    assert (rule.trigger_type, rule.interval_minutes, rule.daily_time, rule.weekday, rule.what) == expected


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("remind me every day to walk", "needs a time"),
        ("remind me every day at 7 to walk", "am or pm"),
        ("remind me every 1 minute to blink", "too often"),
        ("remind me every weekend to clean", "how often"),
        ("remind me every hour", "what to remind"),
    ],
)
def test_unclear_repeats_ask_and_never_guess(text: str, words: str) -> None:
    rule = recurring.parse(text)
    assert rule is not None and rule.question is not None and words in rule.question


def test_no_repeat_words_is_not_recurring() -> None:
    assert recurring.parse("remind me to call mum tomorrow at 9am") is None


def test_weekly_times() -> None:
    row = Schedule(trigger_type="daily", daily_time="08:00", weekday=0, paused=False, anchor_at=local("2026-12-01T00:00"))
    now = local("2026-12-01T10:00")  # a Tuesday
    assert scheduler.next_run_time(row, now, DHAKA) == local("2026-12-07T08:00")  # the next Monday
    assert scheduler.scheduled_time(row, now, DHAKA) == local("2026-11-30T08:00")  # the last Monday
    assert scheduler.scheduled_time(row, local("2026-12-07T08:00"), DHAKA) == local("2026-12-07T08:00")
    assert scheduler.describe_trigger(row) == "every Monday at 08:00"


def test_chat_creates_a_reminder_schedule_not_a_task(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    found, _ = say(api, chat_id, "remind me every day at 9pm to drink water")
    reply = answer_text(found)
    assert "recurring reminder" in reply and "drink water" in reply and "every day at 21:00" in reply
    page = ok(api.get("/api/schedules"))
    mine = [row for row in page["schedules"] if row["action"] == "reminder"]
    assert len(mine) == 1 and mine[0]["trigger_text"] == "every day at 21:00"
    assert mine[0]["agent"]["is_central_manager"] and mine[0]["name"] == "Reminder: drink water"
    assert rows("SELECT COUNT(*) FROM task WHERE kind = 'reminder'") == [(0,)]  # nothing yet: only the schedule


def test_unclear_repeat_creates_nothing(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remind me every day to walk")
    assert "NOT DONE" in answer_text(found) and "needs a time" in answer_text(found)
    assert rows("SELECT COUNT(*) FROM schedule WHERE action = 'reminder'") == [(0,)]
    assert rows("SELECT COUNT(*) FROM task WHERE kind = 'reminder'") == [(0,)]


def test_every_without_remind_me_only_when_clear(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    found, _ = say(api, chat_id, "every 2 hours stand up and stretch")
    assert "recurring reminder" in answer_text(found)
    found, _ = say(api, chat_id, "every day I feel tired, why?")
    assert "recurring reminder" not in answer_text(found)  # an open question, not a reminder
    assert rows("SELECT COUNT(*) FROM schedule WHERE action = 'reminder'") == [(1,)]


def _reminder_schedule(api: TestClient) -> tuple[int, int]:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "remind me every day at 9pm to drink water")
    schedule_id = rows("SELECT id FROM schedule WHERE action = 'reminder'")[0][0]
    return chat_id, schedule_id


def test_each_occurrence_fires_once_and_never_twice(api: TestClient) -> None:  # noqa: F811
    chat_id, schedule_id = _reminder_schedule(api)
    first = local("2026-12-01T21:00")
    task_id = scheduler.run_schedule(schedule_id, now=first + timedelta(seconds=2))
    assert task_id is not None
    assert scheduler.run_schedule(schedule_id, now=first + timedelta(seconds=40)) is None  # same run: nothing
    assert reminders.fire_due_reminders(now=first + timedelta(minutes=1)) == [task_id]
    assert reminders.fire_due_reminders(now=first + timedelta(minutes=2)) == []  # never twice
    task = ok(api.get(f"/api/tasks/{task_id}"))
    assert (task["kind"], task["status"], task["title"]) == ("reminder", "ASSIGNED", "drink water")
    messages = ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))
    assert sum("⏰ **Reminder:** drink water" in message["content"] for message in messages) == 1

    # the next day: a new occurrence; the old one (fired, not marked done) is closed with the reason
    second = scheduler.run_schedule(schedule_id, now=first + timedelta(days=1, seconds=1))
    assert second is not None and second != task_id
    old = ok(api.get(f"/api/tasks/{task_id}"))
    assert old["status"] == "CANCELLED" and "next occurrence" in old["error"]


def test_paused_and_deleted_schedules_create_nothing(api: TestClient) -> None:  # noqa: F811
    _chat, schedule_id = _reminder_schedule(api)
    ok(api.post(f"/api/schedules/{schedule_id}/pause"))
    assert scheduler.run_schedule(schedule_id, now=local("2026-12-01T21:00")) is None
    ok(api.post(f"/api/schedules/{schedule_id}/resume"))
    ok(delete(api, f"/api/schedules/{schedule_id}"))
    assert scheduler.run_schedule(schedule_id, now=local("2026-12-02T21:00")) is None
    assert rows("SELECT COUNT(*) FROM task WHERE kind = 'reminder'") == [(0,)]


def test_0015_upgrade_and_downgrade(env: Path) -> None:
    command.upgrade(alembic_config(), "head")
    with get_session_factory()() as db:
        db.add(Schedule(name="r", kind="builtin", builtin_key="x", trigger_type="interval", interval_minutes=5, action="reminder"))
        db.commit()
    command.downgrade(alembic_config(), "0014")
    assert rows("SELECT COUNT(*) FROM schedule") == [(0,)]
    command.upgrade(alembic_config(), "head")
    assert rows("SELECT action FROM schedule") == []


def test_a_reminder_schedule_publishes_the_schedules_hint(api: TestClient, listener: Any) -> None:  # noqa: F811
    say(api, new_chat(api)["id"], "remind me every day at 9pm to drink water")
    topics = listener.topics()
    assert "schedules" in topics and "tasks" not in topics  # a schedule is not a task (yet)
