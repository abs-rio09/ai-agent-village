""""remember that …" / "forget …" in the chat (DEV-M9-B).

    remember that my exam is on Friday     → a VILLAGE memory, written by the Chairman (audited)
    remember: the shop opens at 9          → the same
    forget my exam                         → finds ONE personal memory that matches and ASKS:
                                             "Forget #12 …? Reply yes to confirm." Nothing is deleted yet.
    yes  (in the same chat, within 10 min) → that memory is deleted (audited); anything else keeps it.

Personal memories = VILLAGE memories written by the Chairman. The chat brain's village facts list
the newest five (app.ai.context). Customer data (e-mail, phone) never goes into VILLAGE memory:
such a "remember" is NOT DONE with the reason (app.memory rules), and nothing is saved.

The pending "forget" lives in `app_meta` "forget.pending" ({"conversation": id, "memory": id,
"at": iso}); only one at a time.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import audit
from app import memory as rules
from app.db import utcnow
from app.models import AppMeta, Memory

PENDING = "forget.pending"
CONFIRM_MINUTES = 10
PERSONAL_LIMIT = 5

_REMEMBER = re.compile(r"^\s*(?:please\s+)?remember(?:\s+that\b|\s*:)\s*(?P<fact>.+)$", re.I | re.S)
_FORGET = re.compile(r"^\s*(?:please\s+)?forget(?:\s+(?:that|about|the\s+memory))?\s*:?\s+(?P<what>.+)$", re.I | re.S)
_YES = re.compile(r"^\s*(?:yes|yes,?\s*(?:please|forget\s+it|delete\s+it)|y|confirm|ok(?:ay)?)\s*[.!]?\s*$", re.I)
_WORD = re.compile(r"[\w']{3,}", re.U)
_STOP = {"the", "that", "this", "about", "and", "for", "with", "from", "remember", "forget", "please", "memory", "note", "notes"}


@dataclass(frozen=True)
class Reply:
    text: str


def personal(db: Session) -> select:  # type: ignore[valid-type]
    return select(Memory).where(Memory.scope == rules.VILLAGE, Memory.created_by.like("chairman:%"))


def newest_personal(db: Session, limit: int = PERSONAL_LIMIT) -> list[Memory]:
    return list(db.execute(personal(db).order_by(Memory.id.desc()).limit(limit)).scalars())


def _title(fact: str) -> str:
    line = " ".join(fact.split())
    return line if len(line) <= rules.TITLE_MAX else line[: rules.TITLE_MAX - 1].rstrip() + "…"


def save(db: Session, fact: str, username: str) -> Reply:
    fact = fact.strip().rstrip(".").strip()
    if len(fact) < 3:
        return Reply("**NOT DONE** — nothing was saved.\n\n- Reason: there is nothing to remember after “remember that”.\n- What I need from you: the fact, for example “remember that my exam is on Friday”.")
    if len(fact) > rules.CONTENT_MAX:
        return Reply(f"**NOT DONE** — nothing was saved.\n\n- Reason: it is longer than {rules.CONTENT_MAX} characters.\n- What I need from you: a shorter note, or add it on the Memory page.")
    try:
        rules.check_customer_data(rules.VILLAGE, fact, fact, False)
    except rules.MemoryRefused as exc:
        return Reply(
            f"**NOT DONE** — nothing was saved.\n\n- Reason: {exc}\n"
            "- What I need from you: save it on the [Memory](/memory) page in an Agent's or an Upazila's memory instead."
        )
    actor = audit.chairman(username)
    row = Memory(scope=rules.VILLAGE, title=_title(fact), content=fact, contains_customer_data=False, created_by=actor, updated_by=actor)
    db.add(row)
    db.flush()
    audit.record(db, "memory.created", actor=actor, summary=f"Added '{row.title}' to village memory (from the chat).", details={"memory_id": row.id, "scope": row.scope})
    db.commit()
    return Reply(
        f"Saved to **village memory** (memory **#{row.id}**): “{row.title}”.\n\n"
        "It is on the [Memory](/memory) page. The AI brain sees your five newest personal memories; "
        "say “forget …” to remove one."
    )


def _words(text: str) -> set[str]:
    return {word.lower() for word in _WORD.findall(text)} - _STOP


def find(db: Session, what: str) -> tuple[Memory | None, list[Memory]]:
    """(the one best match, the tied best matches when there is no single one)."""
    wanted = _words(what)
    if not wanted:
        return None, []
    scored: list[tuple[int, Memory]] = []
    for row in db.execute(personal(db).order_by(Memory.id.desc()).limit(200)).scalars():
        score = len(wanted & _words(f"{row.title} {row.content}"))
        if score:
            scored.append((score, row))
    if not scored:
        return None, []
    best = max(score for score, _ in scored)
    top = [row for score, row in scored if score == best]
    return (top[0], []) if len(top) == 1 else (None, top[:5])


def _set_pending(db: Session, value: dict[str, object] | None) -> None:
    row = db.get(AppMeta, PENDING)
    text = json.dumps(value) if value else ""
    if row is None:
        db.add(AppMeta(key=PENDING, value=text, updated_at=utcnow()))
    else:
        row.value, row.updated_at = text, utcnow()


def _pending(db: Session) -> dict[str, object] | None:
    row = db.get(AppMeta, PENDING)
    if row is None or not row.value:
        return None
    try:
        value = json.loads(row.value)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def ask_forget(db: Session, what: str, conversation_id: int) -> Reply:
    match, tied = find(db, what)
    if match is None:
        if tied:
            listed = "\n".join(f"- #{row.id} {row.title}" for row in tied)
            return Reply(f"**NOT DONE** — nothing was deleted. More than one memory matches:\n\n{listed}\n\nSay “forget” with more words from the one you mean.")
        return Reply("**NOT DONE** — nothing was deleted: none of your personal memories matches that. The [Memory](/memory) page lists them all.")
    _set_pending(db, {"conversation": conversation_id, "memory": match.id, "at": utcnow().isoformat()})
    db.commit()
    return Reply(f"Forget memory **#{match.id}** “{match.title}”? Reply **yes** to delete it; anything else keeps it. Nothing is deleted yet.")


def confirm(db: Session, text: str, conversation_id: int, username: str) -> Reply | None:
    """The answer to a pending "forget" in this chat, or None when nothing is pending here. Any
    message ends the question: "yes" deletes, everything else keeps the memory."""
    pending = _pending(db)
    if pending is None or pending.get("conversation") != conversation_id:
        return None
    _set_pending(db, None)
    try:
        asked = datetime.fromisoformat(str(pending.get("at")))
    except ValueError:
        asked = utcnow() - timedelta(days=1)
    if not _YES.match(text):
        db.commit()
        return None  # not a confirmation: the memory is kept and the message is answered as usual
    if utcnow() - asked > timedelta(minutes=CONFIRM_MINUTES):
        db.commit()
        return Reply(f"**NOT DONE** — nothing was deleted: the question is older than {CONFIRM_MINUTES} minutes. Say “forget …” again.")
    row = db.get(Memory, pending.get("memory")) if isinstance(pending.get("memory"), int) else None
    if row is None:
        db.commit()
        return Reply("**NOT DONE** — that memory is already gone.")
    title = row.title
    audit.record(db, "memory.deleted", actor=audit.chairman(username), summary=f"Deleted '{title}' from village memory (from the chat).", details={"memory_id": row.id, "scope": row.scope})
    db.delete(row)
    db.commit()
    return Reply(f"**DONE** — memory #{pending.get('memory')} “{title}” was deleted.")


def handle(db: Session, text: str, conversation_id: int, username: str) -> Reply | None:
    """A remember / forget / yes message, or None when the message is none of these."""
    confirmed = confirm(db, text, conversation_id, username)
    if confirmed is not None:
        return confirmed
    if found := _REMEMBER.match(text):
        return save(db, found.group("fact"), username)
    if found := _FORGET.match(text):
        return ask_forget(db, found.group("what"), conversation_id)
    return None
