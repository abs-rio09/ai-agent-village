"""AI brain settings (M7-A, D-AI-01): Control Room → Settings → AI brain.

    GET    /api/ai/settings        which brain answers, whether a Gemini key is set (+ last 4)
    PUT    /api/ai/brain           {"brain": "demo" | "gemini"}  (Gemini needs a key)
    PUT    /api/ai/gemini-key      {"api_key": "..."}  → saved in data/.env (mode 600)
    DELETE /api/ai/gemini-key      removes it; the brain goes back to Demo
    POST   /api/ai/test            one tiny real Gemini call → {"ok": true/false, "message": ...}

The key is write-only: no response, audit entry or log line contains it.
"""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, SecretStr, field_validator
from sqlalchemy.orm import Session

from app import audit
from app.ai import brain
from app.ai.gemini import BADGE
from app.ai.providers import ProviderError
from app.config import get_settings
from app.db import get_session
from app.security import AuthContext, current_auth

log = logging.getLogger("village.ai")

router = APIRouter(prefix="/ai", tags=["ai"])


class ProviderInfo(BaseModel):
    id: str
    label: str
    enabled: bool  # False: not built yet (a stub)
    tested: bool  # tested with real credentials
    configured: bool


class GeminiInfo(BaseModel):
    key_set: bool
    key_last4: str | None
    model: str
    badge: str


class AiSettings(BaseModel):
    brain: brain.BrainChoice
    providers: list[ProviderInfo]
    gemini: GeminiInfo


class BrainChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brain: brain.BrainChoice


class KeyChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    api_key: SecretStr

    @field_validator("api_key")
    @classmethod
    def _plain_key(cls, value: SecretStr) -> SecretStr:
        key = value.get_secret_value().strip()
        if not 20 <= len(key) <= 200 or any(ch.isspace() for ch in key) or not key.isascii() or not key.isprintable():
            raise ValueError("paste the API key exactly as Google AI Studio shows it (one line, no spaces)")
        return SecretStr(key)


class TestResult(BaseModel):
    ok: bool
    message: str
    kind: Literal["ok", "rate_limit", "offline", "timeout", "bad_key", "bad_model", "unavailable", "blocked", "empty", "refused"]


def _settings(db: Session) -> AiSettings:
    key = brain.gemini_key()
    gemini = brain.gemini()
    return AiSettings(
        brain=brain.choice(db) if key else "demo",
        providers=[
            ProviderInfo(id="demo", label="Demo", enabled=True, tested=True, configured=True),
            ProviderInfo(id=gemini.name, label=BADGE, enabled=True, tested=gemini.tested, configured=gemini.is_configured()),
            *(
                ProviderInfo(id=stub.name, label=stub.label, enabled=stub.enabled, tested=stub.tested, configured=False)
                for stub in brain.STUBS
            ),
        ],
        gemini=GeminiInfo(key_set=key is not None, key_last4=brain.key_hint(key), model=get_settings().gemini_model, badge=BADGE),
    )


@router.get("/settings", response_model=AiSettings)
def get_ai_settings(db: Session = Depends(get_session)) -> AiSettings:
    return _settings(db)


@router.put("/brain", response_model=AiSettings)
def set_brain(body: BrainChange, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> AiSettings:
    if body.brain == "gemini" and brain.gemini_key() is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Save a Gemini API key first.")
    before = brain.choice(db)
    brain.set_choice(db, body.brain)
    if before != body.brain:
        audit.record(
            db,
            "ai.brain_changed",
            actor=audit.chairman(auth.user.username),
            summary=f"Chat brain switched from {before} to {body.brain}.",
            details={"from": before, "to": body.brain},
        )
    db.commit()
    return _settings(db)


@router.put("/gemini-key", response_model=AiSettings)
def save_key(body: KeyChange, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> AiSettings:
    brain.save_gemini_key(body.api_key.get_secret_value())
    audit.record(db, "ai.key_saved", actor=audit.chairman(auth.user.username), summary="Gemini API key saved (not shown).")
    db.commit()
    return _settings(db)


@router.delete("/gemini-key", response_model=AiSettings)
def remove_key(auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> AiSettings:
    brain.remove_gemini_key()
    brain.set_choice(db, "demo")  # no key, no Gemini
    audit.record(db, "ai.key_removed", actor=audit.chairman(auth.user.username), summary="Gemini API key removed; chat brain is Demo.")
    db.commit()
    return _settings(db)


@router.post("/test", response_model=TestResult)
async def test_connection(auth: AuthContext = Depends(current_auth)) -> TestResult:
    """One tiny real call with the saved key. The answer says OK or why not, in plain words."""
    provider = brain.gemini()
    try:
        await provider.test_connection()
    except ProviderError as exc:
        return TestResult(ok=False, message=exc.message, kind=exc.kind)
    except Exception:  # noqa: BLE001  (plain words, never a stack trace in the UI)
        log.exception("ai: the connection test failed unexpectedly")
        return TestResult(ok=False, message="The test failed for an unexpected reason (see the village log).", kind="refused")
    return TestResult(ok=True, message=f"Connected: Google answered with model {provider.model}.", kind="ok")
