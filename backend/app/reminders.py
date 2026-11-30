"""Reminders at their due time (DEV-TASK-02).

Once a minute the scheduler calls `fire_due_reminders`. A reminder fires when it is an open
reminder task (kind "reminder", ASSIGNED) whose `due_at` has come and that was not shown yet
(`reminded_at` IS NULL). Firing means:

  • `reminded_at` is set with a conditional UPDATE (… WHERE reminded_at IS NULL), so a reminder
    fires exactly once — also when two checks overlap or the village restarts;
  • a chat message "⏰ Reminder: …" with the task's card is added to the conversation that made the
    reminder (if it still exists);
  • the commit publishes the "tasks" and "chat" live hints; open pages then show the toast and
    the browser notification (frontend `ReminderAlerts`).

Reminders that came due while the village was stopped fire once at the next check after the
start (they say how late they are). Snooze moves `due_at` and clears `reminded_at`.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.db import get_session_factory, utcnow
from app.due import describe
from app.models import ChatMessage, Conversation, Task
from app.scheduler import village_timezone
from app.task_status import ASSIGNED

log = logging.getLogger("village.reminders")

REMINDER = "reminder"
RULES_PROVIDER = "rules"
LATE_AFTER = timedelta(minutes=5)  # a reminder shown later than this says so
MAX_PER_CHECK = 50


def due_reminders(db: Session, now: datetime) -> list[Task]:
    return list(
        db.execute(
            select(Task)
            .where(Task.kind == REMINDER, Task.status == ASSIGNED, Task.due_at.is_not(None), Task.due_at <= now, Task.reminded_at.is_(None))
            .order_by(Task.due_at, Task.id)
            .limit(MAX_PER_CHECK)
        ).scalars()
    )


def reminder_text(task: Task, now: datetime, *, due_text: str = "") -> str:
    late = ""
    if task.due_at is not None and now - task.due_at > LATE_AFTER:
        late = " — shown late: the village was not running at the due time"
    return f"⏰ **Reminder:** {task.title}\n\nDue {due_text}{late}. Mark it done or snooze it on the card below."


def fire_due_reminders(now: datetime | None = None, session_factory: sessionmaker[Session] | None = None) -> list[int]:
    """Fire every reminder that is due and not shown yet. Returns the ids that fired NOW."""
    factory = session_factory or get_session_factory()
    fired: list[int] = []
    with factory() as db:
        moment = now or utcnow()
        tz = village_timezone(db)
        for task in due_reminders(db, moment):
            claimed = db.execute(
                update(Task)
                .where(Task.id == task.id, Task.reminded_at.is_(None), Task.status == ASSIGNED)
                .values(reminded_at=moment, updated_at=moment)
                .execution_options(synchronize_session=False)
            )
            if claimed.rowcount != 1:  # someone else fired, finished or snoozed it first
                db.rollback()
                continue
            conversation_id = (task.input or {}).get("conversation_id") if isinstance(task.input, dict) else None
            conversation = db.get(Conversation, conversation_id) if isinstance(conversation_id, int) else None
            if conversation is not None:
                db.add(
                    ChatMessage(
                        conversation_id=conversation.id,
                        role="assistant",
                        content=reminder_text(task, moment, due_text=describe(task.due_at, tz) if task.due_at else ""),
                        provider=RULES_PROVIDER,
                        agent_id=task.assigned_agent_id,
                        task_id=task.id,
                        created_at=moment,
                    )
                )
                conversation.updated_at = moment
            db.commit()
            fired.append(task.id)
            log.info("reminder #%s fired (due %s UTC)", task.id, task.due_at)
    return fired


def check() -> None:
    """What APScheduler calls every minute. It must never raise."""
    try:
        fire_due_reminders()
    except Exception:  # noqa: BLE001
        log.exception("reminders: the check failed")
