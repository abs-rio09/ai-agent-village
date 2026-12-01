"""The owner's interface preferences (DEV-UX-02), kept as `app_meta` rows (no migration needed).

    pref.show_upcoming   "1" / "0"   show pages and options that are not built yet (default off)
    pref.brief_on        "1" / "0"   post the daily brief (DEV-M9-A; default on)
    pref.brief_time      "HH:MM"     when, in the village's timezone (default 08:00)

Nothing here is a secret. The caller commits.
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.db import utcnow
from app.models import AppMeta, get_meta

SHOW_UPCOMING = "pref.show_upcoming"
BRIEF_ON = "pref.brief_on"
BRIEF_TIME = "pref.brief_time"
DEFAULT_BRIEF_TIME = "08:00"
CLOCK = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


def _set(db: Session, key: str, value: str) -> None:
    row = db.get(AppMeta, key)
    if row is None:
        db.add(AppMeta(key=key, value=value, updated_at=utcnow()))
    else:
        row.value = value
        row.updated_at = utcnow()


def show_upcoming(db: Session) -> bool:
    return get_meta(db, SHOW_UPCOMING) == "1"


def set_show_upcoming(db: Session, value: bool) -> None:
    _set(db, SHOW_UPCOMING, "1" if value else "0")


def brief_on(db: Session) -> bool:
    return get_meta(db, BRIEF_ON) != "0"


def set_brief_on(db: Session, value: bool) -> None:
    _set(db, BRIEF_ON, "1" if value else "0")


def brief_time(db: Session) -> str:
    value = get_meta(db, BRIEF_TIME)
    return value if value and CLOCK.fullmatch(value) else DEFAULT_BRIEF_TIME


def set_brief_time(db: Session, value: str) -> None:
    """`value` must match CLOCK (the API checks it)."""
    _set(db, BRIEF_TIME, value)
