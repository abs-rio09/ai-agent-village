"""The daily brief (DEV-M9-A): one chat card a day at the owner's time (08:00 Asia/Dhaka by default).

Counted from the database by rule — no AI model writes it, nothing is estimated:
    due today · overdue · open tasks · failed since yesterday's brief time · pending approvals.
It is posted as ONE assistant message in the chat "Daily brief" (made on first use, kept in
`app_meta` "brief.conversation_id"; a deleted chat is made again).

At most one per day: the day is claimed first with a conditional UPDATE of `app_meta`
"brief.last_day" (… WHERE value IS NOT today), so two checks, or a restart, never post twice.
Nothing to say (all counts 0) → the day is claimed, nothing is posted ("skipped").
The scheduler's system job calls `check` every minute and once at start, so a village started
after the brief time still gets that day's brief once.

Preferences (app.preferences): "pref.brief_time" ("HH:MM", default 08:00), "pref.brief_on".
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from app import preferences
from app.db import get_session_factory, utcnow
from app.models import AppMeta, Approval, ChatMessage, Conversation, Task
from app.scheduler import village_timezone

log = logging.getLogger("village.brief")

LAST_DAY = "brief.last_day"
CONVERSATION = "brief.conversation_id"
TITLE = "Daily brief"
OPEN = ("QUEUED", "ASSIGNED", "RUNNING", "WAITING_APPROVAL")
SYSTEM_KINDS = ("health_check", "daily_report")
LIST_MAX = 5


@dataclass(frozen=True)
class Brief:
    day: date
    due_today: list[tuple[int, str, datetime]]
    overdue: list[tuple[int, str, datetime]]
    open_count: int
    failed: list[tuple[int, str, str]]
    pending_approvals: int

    @property
    def empty(self) -> bool:
        return not (self.due_today or self.overdue or self.open_count or self.failed or self.pending_approvals)


def _local(value: datetime, tz: ZoneInfo) -> datetime:
    return value.replace(tzinfo=UTC).astimezone(tz)


def build(db: Session, now: datetime, tz: ZoneInfo, brief_time: str) -> Brief:
    today = _local(now, tz).date()
    start = datetime(today.year, today.month, today.day, tzinfo=tz)
    end = (start + timedelta(days=1)).astimezone(UTC).replace(tzinfo=None)
    hour, minute = (int(part) for part in brief_time.split(":"))
    since = (start.replace(hour=hour, minute=minute) - timedelta(days=1)).astimezone(UTC).replace(tzinfo=None)
    not_system = Task.kind.notin_(SYSTEM_KINDS)
    due = db.execute(
        select(Task.id, Task.title, Task.due_at)
        .where(Task.status.in_(OPEN), Task.due_at.is_not(None), Task.due_at < end, not_system)
        .order_by(Task.due_at, Task.id)
    ).all()
    overdue = [(row[0], row[1], row[2]) for row in due if row[2] <= now]
    due_today = [(row[0], row[1], row[2]) for row in due if row[2] > now]
    open_count = db.execute(
        select(func.count()).select_from(Task).where(Task.status.in_(OPEN), Task.parent_task_id.is_(None), not_system)
    ).scalar_one()
    failed_rows = db.execute(
        select(Task.id, Task.title, Task.error)
        .where(Task.status == "FAILED", Task.parent_task_id.is_(None), Task.completed_at >= since, not_system)
        .order_by(Task.id)
    ).all()
    failed = [(row[0], row[1], (row[2] or "no reason recorded").splitlines()[0][:140]) for row in failed_rows]
    pending = db.execute(select(func.count()).select_from(Approval).where(Approval.status == "PENDING")).scalar_one()
    return Brief(today, due_today, overdue, open_count, failed, pending)


def render(brief: Brief, tz: ZoneInfo) -> str:
    def items(rows: list[tuple[int, str, datetime]]) -> list[str]:
        lines = [f"  - #{task_id} {title} — {_local(due, tz):%H:%M}" if _local(due, tz).date() == brief.day else f"  - #{task_id} {title} — {_local(due, tz):%a %d %b, %H:%M}" for task_id, title, due in rows[:LIST_MAX]]
        if len(rows) > LIST_MAX:
            lines.append(f"  - … and {len(rows) - LIST_MAX} more")
        return lines

    lines = [f"☀️ **Daily brief — {brief.day:%a %d %b}** (counted from the village database; times in {tz.key})", ""]
    lines.append(f"- **Due today:** {len(brief.due_today)}")
    lines += items(brief.due_today)
    lines.append(f"- **Overdue:** {len(brief.overdue)}")
    lines += items(brief.overdue)
    lines.append(f"- **Open tasks:** {brief.open_count}")
    lines.append(f"- **Failed since yesterday:** {len(brief.failed)}")
    lines += [f"  - #{task_id} {title} — {reason}" for task_id, title, reason in brief.failed[:LIST_MAX]]
    if len(brief.failed) > LIST_MAX:
        lines.append(f"  - … and {len(brief.failed) - LIST_MAX} more")
    lines.append(f"- **Waiting for your approval:** {brief.pending_approvals}")
    links = ["[Task Center](/tasks)"] + (["[Approvals](/approvals)"] if brief.pending_approvals else [])
    lines += ["", "Open " + " · ".join(links) + ". The brief time can be changed in Settings."]
    return "\n".join(lines)


def _claim_day(db: Session, day: str) -> bool:
    """Claim `day` for the brief (True once per day, whoever asks)."""
    row = db.get(AppMeta, LAST_DAY)
    if row is None:
        db.add(AppMeta(key=LAST_DAY, value=day, updated_at=utcnow()))
        try:
            db.flush()
        except Exception:  # noqa: BLE001  (another check inserted it first)
            db.rollback()
            return False
        return True
    claimed = db.execute(
        update(AppMeta)
        .where(AppMeta.key == LAST_DAY, AppMeta.value != day)
        .values(value=day, updated_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    return claimed.rowcount == 1


def _conversation(db: Session, now: datetime) -> Conversation:
    stored = db.get(AppMeta, CONVERSATION)
    conversation = db.get(Conversation, int(stored.value)) if stored is not None and stored.value.isdigit() else None
    if conversation is None:
        conversation = Conversation(title=TITLE, created_at=now, updated_at=now)
        db.add(conversation)
        db.flush()
        if stored is None:
            db.add(AppMeta(key=CONVERSATION, value=str(conversation.id), updated_at=now))
        else:
            stored.value, stored.updated_at = str(conversation.id), now
    return conversation


def send_if_due(now: datetime | None = None, session_factory: sessionmaker[Session] | None = None) -> str:
    """Post today's brief if its time has come and it was not sent today.
    Returns "sent", "skipped" (nothing to say), "off", "not yet" or "done" (already today)."""
    factory = session_factory or get_session_factory()
    with factory() as db:
        if not preferences.brief_on(db):
            return "off"
        moment = now or utcnow()
        tz = village_timezone(db)
        brief_time = preferences.brief_time(db)
        local = _local(moment, tz)
        hour, minute = (int(part) for part in brief_time.split(":"))
        if (local.hour, local.minute) < (hour, minute):
            return "not yet"
        day = local.date().isoformat()
        if not _claim_day(db, day):
            db.rollback()
            return "done"
        brief = build(db, moment, tz, brief_time)
        if brief.empty:
            db.commit()  # the day is used up: nothing to say today
            log.info("daily brief %s: nothing to say, skipped", day)
            return "skipped"
        conversation = _conversation(db, moment)
        db.add(ChatMessage(conversation_id=conversation.id, role="assistant", content=render(brief, tz), provider="rules", created_at=moment))
        conversation.updated_at = moment
        db.commit()
        log.info("daily brief %s posted to chat #%s", day, conversation.id)
        return "sent"


def check() -> None:
    """What APScheduler calls every minute. It must never raise."""
    try:
        send_if_due()
    except Exception:  # noqa: BLE001
        log.exception("daily brief: the check failed")
