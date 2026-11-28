"""Chat with the Village Assistant (M6 Chat, docs/ASSISTANT.md §4).

Only the Demo responder exists: rule-based, no AI model, no network. It answers "help" and
"status" from the database and says plainly that it is in Demo mode for everything else. It
never claims to be an AI model. Which AI brain comes later is decision D-AI-01 (PENDING).

The answer is streamed to the browser in small chunks over the per-message SSE response
(D-V2-02). The chunks are only a way of showing the text; the full answer is computed first.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Approval, Task

DEMO_PROVIDER = "demo"
DEFAULT_TITLE = "New chat"
TITLE_MAX = 120
CHUNK_CHARS = 12  # characters per "token" event

_HELP = re.compile(r"^\s*(help|\?|what can you do|commands|সাহায্য|হেল্প)\b", re.I)
_GREETING = re.compile(r"^\s*(hi|hello|hey|salam|assalamu ?alaikum|good (morning|afternoon|evening)|হ্যালো|সালাম)\b", re.I)
_STATUS = re.compile(r"\b(status|what'?s running|running tasks?|pending approvals?|approvals?|অবস্থা|স্ট্যাটাস)\b", re.I)

# Task statuses that are "open" — not finished yet.
_OPEN = ("QUEUED", "ASSIGNED", "RUNNING", "WAITING_APPROVAL")


@dataclass(frozen=True)
class Answer:
    text: str
    provider: str = DEMO_PROVIDER
    agent_id: int | None = None
    task_id: int | None = None


def help_text() -> str:
    return (
        "**Village Assistant — Demo mode.** I am a set of fixed rules, not an AI model: I can only "
        "do what is listed here.\n\n"
        "- `status` — open tasks and pending approvals, counted from the village database.\n"
        "- `help` — this list.\n\n"
        "Open questions get no real answer in Demo mode. A real AI brain comes in M7."
    )


def status_text(db: Session) -> str:
    counts = dict(
        db.execute(
            select(Task.status, func.count())
            .where(Task.status.in_(_OPEN), Task.kind != "health_check")
            .group_by(Task.status)
        ).all()
    )
    pending = db.execute(select(func.count()).select_from(Approval).where(Approval.status == "PENDING")).scalar_one()
    lines = [
        "**Village status** (counted from the database just now):",
        "",
        f"- Running tasks: **{counts.get('RUNNING', 0)}**",
        f"- Waiting to start (queued or assigned): **{counts.get('QUEUED', 0) + counts.get('ASSIGNED', 0)}**",
        f"- Waiting for your approval: **{counts.get('WAITING_APPROVAL', 0)}** task(s), **{pending}** pending approval request(s)",
    ]
    if pending:
        lines += ["", "Open the [Approval Center](/approvals) to decide them."]
    return "\n".join(lines)


def demo_answer(db: Session, text: str) -> Answer:
    """The Demo responder. Honest: it only knows help and status."""
    if _HELP.search(text):
        return Answer(help_text())
    if _STATUS.search(text):
        return Answer(status_text(db))
    if _GREETING.search(text):
        return Answer(
            "Hello! I am the Village Assistant in **Demo mode** — fixed rules, not an AI model. "
            "Type `help` to see what I can do, or `status` for the village's open work."
        )
    return Answer(
        "I am in **Demo mode**: I have no AI model, so I cannot answer open questions. "
        "I did not guess an answer.\n\n"
        "Type `help` to see what I can do in Demo mode."
    )


def title_from(text: str) -> str:
    """A conversation title from its first message: the first line, cut at a word."""
    first = " ".join(text.strip().split("\n", 1)[0].split())
    if len(first) <= 60:
        return first or DEFAULT_TITLE
    cut = first[:60].rsplit(" ", 1)[0] or first[:60]
    return cut + "…"


def chunks(text: str, size: int = CHUNK_CHARS) -> Iterator[str]:
    """Split the answer into small pieces for the "token" events (whole text, no loss)."""
    for start in range(0, len(text), size):
        yield text[start : start + size]


def like_pattern(query: str) -> str:
    """A LIKE pattern that finds `query` literally (% and _ are escaped with \\)."""
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
