"""The owner's interface preferences (DEV-UX-02), kept as `app_meta` rows (no migration needed).

    pref.show_upcoming   "1" / "0"   show pages and options that are not built yet (default off)

Nothing here is a secret. The caller commits.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.db import utcnow
from app.models import AppMeta, get_meta

SHOW_UPCOMING = "pref.show_upcoming"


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
