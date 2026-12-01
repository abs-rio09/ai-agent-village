"""Village facts for the chat brain (DEV-M7-C): a short, read-only block added to the system prompt.

What goes in (and nothing else):
    open tasks       max 10, newest first: #id, title, status, agent, priority, due time (if any)
    approvals        the number of pending requests
    agents           max 15 that are not disabled: name, role (and "paused")
    schedules        the next 5 runs that are not paused: name, when, for which agent
    memories         DEV-M9-B: the owner's 5 newest personal memories (VILLAGE scope, written by the
                     Chairman), each cut to 120 characters — no agent's or Upazila's memory

Read-only: SELECTs only, no session writes. No secrets can be in it: it reads only the columns named
above — never task input/output/description, approval arguments, agent instructions, other memories,
sessions, passwords or anything from data/.env. The chat is the Chairman's, who may see all of
these on the Control Room pages.

The block is kept under BUDGET_TOKENS (num_ctx is 2048 on an 8 GB PC): long names are cut and, if
it is still too big, items are dropped from the end of the longest list ("… and N more").
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC as _UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.models import Agent, Approval, Schedule, Task
from app.scheduler import describe_trigger, next_run_time, village_timezone

OPEN_STATUSES = ("QUEUED", "ASSIGNED", "RUNNING", "WAITING_APPROVAL")
MAX_TASKS = 10
MAX_AGENTS = 15
MAX_SCHEDULES = 5
BUDGET_TOKENS = 600
TITLE_CHARS = 60
NAME_CHARS = 40
ROLE_CHARS = 40
MEMORY_CHARS = 120

STATUS_WORDS = {
    "QUEUED": "queued",
    "ASSIGNED": "assigned",
    "RUNNING": "running",
    "WAITING_APPROVAL": "waiting for approval",
}


# Held tasks (DEV-ROUTE-01): open, kept by the Central Manager, never run.
HELD_WORDS = {"reminder": "personal reminder, open", "general": "general task, open"}


def estimate_tokens(text: str) -> int:
    """A cautious token count without a tokenizer: ~4 ASCII characters per token, and one token
    per other character (Bangla and other scripts cost far more than English)."""
    ascii_chars = sum(1 for char in text if ord(char) < 128)
    return (ascii_chars + 3) // 4 + (len(text) - ascii_chars)


def _cut(text: str, limit: int) -> str:
    text = " ".join(text.split())  # one line: no newlines that could fake a heading
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


@dataclass
class _Section:
    title: str
    lines: list[str] = field(default_factory=list)
    total: int = 0  # how many exist (may be more than shown)
    empty: str = "none"

    def render(self) -> str:
        if not self.lines:
            return f"{self.title}: {self.empty}."
        more = self.total - len(self.lines)
        tail = [f"- … and {more} more"] if more > 0 else []
        return "\n".join([f"{self.title} ({self.total}):", *self.lines, *tail])


def _tasks(db: Session, now: datetime) -> _Section:
    tz = village_timezone(db)
    where = (Task.status.in_(OPEN_STATUSES), Task.kind != "health_check")
    total = db.execute(select(func.count()).select_from(Task).where(*where)).scalar_one()
    rows = db.execute(
        select(Task.id, Task.title, Task.status, Task.priority, Task.kind, Agent.display_name, Task.due_at)
        .outerjoin(Agent, Agent.id == Task.assigned_agent_id)
        .where(*where)
        .order_by(Task.id.desc())
        .limit(MAX_TASKS)
    ).all()
    lines = [
        f"- #{task_id} {_cut(title, TITLE_CHARS)} — "
        + (HELD_WORDS[kind] if kind in HELD_WORDS else STATUS_WORDS.get(status, status.lower()))
        + f", agent: {_cut(agent, NAME_CHARS) if agent else 'not assigned yet'}, priority {priority}"
        + (f", {due_words(due_at, now, tz)}" if due_at is not None else "")
        for task_id, title, status, priority, kind, agent, due_at in rows
    ]
    return _Section("Open tasks", lines, total)


def due_words(due_at: datetime, now: datetime, tz: ZoneInfo) -> str:
    """"due today (Tue 01 Dec) 15:00", "due tomorrow (Wed 02 Dec) 09:00", "OVERDUE since …" — the
    day word is worked out here because a small model gets "today/tomorrow" wrong (DEV-QA-01)."""
    local_due = due_at.replace(tzinfo=_UTC).astimezone(tz)
    today = now.replace(tzinfo=_UTC).astimezone(tz).date()
    stamp = f"{local_due:%a %d %b} {local_due:%H:%M}"
    if due_at <= now:
        return f"OVERDUE since {stamp}"
    days = (local_due.date() - today).days
    word = {0: "today", 1: "tomorrow"}.get(days)
    return f"due {word} ({local_due:%a %d %b}) {local_due:%H:%M}" if word else f"due {stamp}"


def _agents(db: Session) -> _Section:
    where = (Agent.lifecycle != "disabled",)
    total = db.execute(select(func.count()).select_from(Agent).where(*where)).scalar_one()
    rows = db.execute(
        select(Agent.display_name, Agent.role, Agent.lifecycle).where(*where).order_by(Agent.id).limit(MAX_AGENTS)
    ).all()
    lines = [
        f"- {_cut(name, NAME_CHARS)} — {_cut(role, ROLE_CHARS)}{' (paused)' if lifecycle == 'paused' else ''}"
        for name, role, lifecycle in rows
    ]
    return _Section("Agents", lines, total)


def _schedules(db: Session, now: datetime) -> _Section:
    tz = village_timezone(db)
    rows = db.execute(
        select(Schedule, Agent.display_name).outerjoin(Agent, Agent.id == Schedule.agent_id).where(Schedule.paused.is_(False))
    ).all()
    upcoming: list[tuple[datetime, str]] = []
    for schedule, agent in rows:
        when = next_run_time(schedule, now, tz)
        if when is None:
            continue
        local = when.replace(tzinfo=_UTC).astimezone(tz)
        who = f", agent: {_cut(agent, NAME_CHARS)}" if agent else ""
        upcoming.append(
            (when, f"- {_cut(schedule.name, NAME_CHARS)} — next {local:%a %d %b %H:%M} ({describe_trigger(schedule)}){who}")
        )
    upcoming.sort(key=lambda item: item[0])
    lines = [line for _, line in upcoming[:MAX_SCHEDULES]]
    return _Section(f"Next scheduled runs (times in {tz.key})", lines, len(upcoming))


def _memories(db: Session) -> _Section:
    """DEV-M9-B: the owner's newest personal memories (VILLAGE scope, written by the Chairman)."""
    from app.remember import PERSONAL_LIMIT, newest_personal

    rows = newest_personal(db, PERSONAL_LIMIT)
    lines = [f"- {_cut(row.content, MEMORY_CHARS)}" for row in rows]
    return _Section("The owner's personal memories (newest first)", lines, len(rows))


def _pending_approvals(db: Session) -> int:
    return db.execute(select(func.count()).select_from(Approval).where(Approval.status == "PENDING")).scalar_one()


def village_facts(db: Session, now: datetime | None = None, budget: int = BUDGET_TOKENS) -> str:
    """The "Village facts" block, read from the database just now. Always under `budget` tokens
    (estimated), however big the village is."""
    now = now or utcnow()
    tz = village_timezone(db)
    header = (
        f"Village facts (read from the village database just now, {now.replace(tzinfo=_UTC).astimezone(tz):%a %d %b %Y %H:%M} "
        f"{tz.key}; read-only):"
    )
    sections = [_tasks(db, now), _agents(db), _schedules(db, now), _memories(db)]
    approvals = f"Pending approvals: {_pending_approvals(db)}."
    note = f"Due times are in {tz.key}; a task without “due” has no due date."

    def render() -> str:
        return "\n".join([header, sections[0].render(), approvals, note, sections[1].render(), sections[2].render(), sections[3].render()])

    text = render()
    while estimate_tokens(text) > budget:
        longest = max(sections, key=lambda section: len(section.lines))
        if not longest.lines:
            break
        longest.lines.pop()
        text = render()
    return text



# ---------------------------------------------------------------- long chats (DEV-CHAT-01)
#
# Ollama keeps at most num_ctx tokens: the prompt AND the answer. When a prompt is longer, Ollama
# silently drops its BEGINNING — the persona and the village facts — and the model starts making
# things up. So the history is fitted here first: the system prompt (persona + facts, itself
# capped by BUDGET_TOKENS) is never trimmed; the oldest messages are dropped first; the newest
# message (the question being answered) is always kept, cut in the middle only when it alone is
# too long. The estimate is the cautious `estimate_tokens`.

MESSAGE_OVERHEAD = 8  # tokens per message for the chat template (role markers, separators)
SAFETY_MARGIN = 64
CUT_MARK = "\n[… part of this message was left out: too long for the local model …]\n"


@dataclass(frozen=True)
class Fitted:
    history: tuple[Any, ...]
    dropped: int  # older messages left out
    cut: bool  # the newest message itself had to be shortened


def history_budget(system: str, num_ctx: int, reserve: int) -> int:
    """Tokens left for the conversation once the system prompt and the answer are counted."""
    return num_ctx - reserve - estimate_tokens(system) - MESSAGE_OVERHEAD - SAFETY_MARGIN


def _cut_middle(text: str, budget: int) -> str:
    """`text` shortened to about `budget` tokens: its start and its end (a question is often at
    the end of a long paste), with a mark where the middle was."""
    if estimate_tokens(text) <= budget:
        return text
    keep = max(budget - estimate_tokens(CUT_MARK), 16)
    low, high = 0, len(text)
    while low < high:  # the longest head+tail (60/40) that fits
        middle = (low + high + 1) // 2
        head, tail = text[: middle * 6 // 10], text[len(text) - (middle - middle * 6 // 10) :] if middle else ""
        if estimate_tokens(head) + estimate_tokens(tail) <= keep:
            low = middle
        else:
            high = middle - 1
    head = text[: low * 6 // 10]
    tail = text[len(text) - (low - low * 6 // 10) :] if low else ""
    return head.rstrip() + CUT_MARK + tail.lstrip()


def fit_history(system: str, history: Sequence[Any], num_ctx: int, reserve: int) -> Fitted:
    """The newest messages of `history` (ChatTurns, oldest first) that fit next to `system` and
    an answer of `reserve` tokens in `num_ctx`."""
    budget = history_budget(system, num_ctx, reserve)
    if not history:
        return Fitted((), 0, False)
    kept: list[Any] = []
    used = 0
    for turn in reversed(history):
        cost = estimate_tokens(turn.content) + MESSAGE_OVERHEAD
        if kept and used + cost > budget:
            break
        kept.append(turn)
        used += cost
    kept.reverse()
    newest = kept[-1]
    cut = False
    if estimate_tokens(newest.content) + MESSAGE_OVERHEAD > budget:  # only the question is left, and it is too long
        newest = replace(newest, content=_cut_middle(newest.content, budget - MESSAGE_OVERHEAD))
        kept[-1] = newest
        cut = True
    return Fitted(tuple(kept), len(history) - len(kept), cut)


def current_system_prompt(db: Session) -> str:
    """The chat brain's system prompt right now: persona, village name and village facts."""
    from app.ai.persona import system_prompt  # persona has no imports; kept local for clarity
    from app.models import Village

    village = db.execute(select(Village)).scalars().first()
    return system_prompt(village.name if village else None, facts=village_facts(db))
