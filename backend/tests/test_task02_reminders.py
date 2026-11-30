"""DEV-TASK-02: a reminder fires once at its due time (chat card + live hint), can be snoozed,
and fires once after a restart when it came due while the village was stopped."""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import update

from app import scheduler
from app.db import get_session_factory, utcnow
from app.models import Task
from app.reminders import fire_due_reminders
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_tasks import detail, send
from tests.test_m4_memory_schedules import live, wait_until  # noqa: F401  (live is a fixture)
from tests.test_m6_chat import new_chat, rows, say
from tests.test_m7_ai import done_of
from tests.test_part_b_auth import do_setup


def remind(api: TestClient, text: str = "remind me to call Rahim in 2 hours") -> tuple[int, int]:  # noqa: F811
    chat = new_chat(api)
    found, _ = say(api, chat["id"], text)
    return chat["id"], done_of(found)["task_id"]


def messages(api: TestClient, conversation_id: int) -> list[dict[str, Any]]:  # noqa: F811
    body = ok(api.get(f"/api/chat/conversations/{conversation_id}/messages"))
    return body["messages"] if isinstance(body, dict) else body


def reminder_messages(api: TestClient, conversation_id: int) -> list[dict[str, Any]]:  # noqa: F811
    return [message for message in messages(api, conversation_id) if message["content"].startswith("⏰ **Reminder:**")]


def due_of(api: TestClient, task_id: int) -> datetime:  # noqa: F811
    return datetime.fromisoformat(detail(api, task_id)["due_at"]).replace(tzinfo=None)


def test_a_reminder_fires_once_at_its_due_time(api: TestClient) -> None:  # noqa: F811
    chat_id, task_id = remind(api)
    due = due_of(api, task_id)
    assert fire_due_reminders(now=due - timedelta(minutes=1)) == []  # not yet
    assert ok(api.get("/api/tasks/reminders")) == []

    assert fire_due_reminders(now=due + timedelta(seconds=30)) == [task_id]
    assert fire_due_reminders(now=due + timedelta(minutes=2)) == []  # never twice
    shown = reminder_messages(api, chat_id)
    assert len(shown) == 1 and shown[0]["task_id"] == task_id and shown[0]["provider"] == "rules"
    assert "call Rahim" in shown[0]["content"] and "(Asia/Dhaka)" in shown[0]["content"]
    assert "shown late" not in shown[0]["content"]
    fired = ok(api.get("/api/tasks/reminders"))
    assert [item["id"] for item in fired] == [task_id] and fired[0]["reminded_at"]
    assert detail(api, task_id)["status"] == "ASSIGNED"  # still open until the owner marks it done


def test_snooze_moves_the_due_time_and_fires_again(api: TestClient) -> None:  # noqa: F811
    chat_id, task_id = remind(api)
    fire_due_reminders(now=due_of(api, task_id) + timedelta(seconds=1))
    snoozed = ok(api.post(f"/api/tasks/{task_id}/snooze", json={"minutes": 10}))
    assert snoozed["reminded_at"] is None
    new_due = datetime.fromisoformat(snoozed["due_at"]).replace(tzinfo=None)
    assert abs((new_due - (utcnow() + timedelta(minutes=10))).total_seconds()) < 60
    assert ok(api.get("/api/tasks/reminders")) == []
    assert fire_due_reminders(now=new_due - timedelta(seconds=5)) == []
    assert fire_due_reminders(now=new_due + timedelta(seconds=5)) == [task_id]
    assert len(reminder_messages(api, chat_id)) == 2
    ok(api.post(f"/api/tasks/{task_id}/snooze"))  # the body is optional: 10 minutes


def test_done_or_cancelled_reminders_never_fire(api: TestClient) -> None:  # noqa: F811
    _, done_id = remind(api)
    _, cancelled_id = remind(api, "remind me to pay the bill in 1 hour")
    ok(api.post(f"/api/tasks/{done_id}/done"))
    ok(api.post(f"/api/tasks/{cancelled_id}/cancel"))
    assert fire_due_reminders(now=utcnow() + timedelta(hours=3)) == []
    assert api.post(f"/api/tasks/{done_id}/snooze").status_code == 409


def test_snooze_refuses_other_tasks_and_bad_minutes(api: TestClient) -> None:  # noqa: F811
    request = send(api, "make a study plan")
    assert api.post(f"/api/tasks/{request['id']}/snooze").status_code == 409
    _, task_id = remind(api)
    assert api.post(f"/api/tasks/{task_id}/snooze", json={"minutes": 0}).status_code == 422
    assert api.post(f"/api/tasks/{task_id}/snooze", json={"minutes": 10, "x": 1}).status_code == 422


def test_a_late_reminder_says_so_and_a_deleted_chat_does_not_block_it(api: TestClient) -> None:  # noqa: F811
    chat_id, task_id = remind(api)
    fire_due_reminders(now=due_of(api, task_id) + timedelta(hours=5))
    assert "shown late" in reminder_messages(api, chat_id)[0]["content"]

    other_chat, other_id = remind(api, "remind me to stretch in 30 minutes")
    assert api.delete(f"/api/chat/conversations/{other_chat}").status_code in (200, 204)
    assert fire_due_reminders(now=due_of(api, other_id) + timedelta(seconds=1)) == [other_id]


def test_reminders_publish_the_tasks_and_chat_hints() -> None:
    from app.live import TABLE_TOPICS

    assert "tasks" in TABLE_TOPICS["task"] and "chat" in TABLE_TOPICS["chat_message"]


def test_the_scheduler_fires_a_missed_reminder_once_after_a_restart(live: Any) -> None:  # noqa: F811
    client = live.start()
    do_setup(client)
    assert scheduler.get_scheduler().has_reminder_job()
    assert ok(client.get("/api/health"))["scheduler_jobs"] == 2  # the system job is not a schedule
    chat_id, task_id = remind(client)
    live.stop()
    # It came due while the village was stopped.
    with get_session_factory()() as db:
        db.execute(update(Task).where(Task.id == task_id).values(due_at=utcnow() - timedelta(hours=1)))
        db.commit()
    client = live.start()  # the check runs at once on start
    wait_until(lambda: detail(client, task_id)["reminded_at"])
    assert len(reminder_messages(client, chat_id)) == 1
    client = live.restart()
    time.sleep(1.0)  # give the at-start check time to run again
    assert len(reminder_messages(client, chat_id)) == 1  # no duplicate after another restart
    assert rows(f"SELECT COUNT(*) FROM chat_message WHERE task_id = {task_id}")[0][0] == 2  # the reply + one reminder

