"""The owner's interface preferences (Control Room → Settings).

    GET /api/preferences     {"show_upcoming": false}
    PUT /api/preferences     {"show_upcoming": true}   (only the fields that change)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app import audit, preferences
from app.db import get_session
from app.security import AuthContext, current_auth

router = APIRouter(prefix="/preferences", tags=["preferences"])


class Preferences(BaseModel):
    show_upcoming: bool


class PreferencesChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    show_upcoming: bool | None = None


def _read(db: Session) -> Preferences:
    return Preferences(show_upcoming=preferences.show_upcoming(db))


@router.get("", response_model=Preferences)
def get_preferences(db: Session = Depends(get_session)) -> Preferences:
    return _read(db)


@router.put("", response_model=Preferences)
def change_preferences(body: PreferencesChange, db: Session = Depends(get_session), auth: AuthContext = Depends(current_auth)) -> Preferences:
    changed = body.model_dump(exclude_none=True)
    if "show_upcoming" in changed:
        preferences.set_show_upcoming(db, body.show_upcoming is True)
    if changed:
        audit.record(db, "settings.preferences", actor=audit.chairman(auth.user.username), summary=f"Preferences changed: {changed}")
    db.commit()
    return _read(db)
