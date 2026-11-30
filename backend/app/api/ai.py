"""AI brain settings (D-AI-01, revised): Control Room → Settings → AI brain.

    GET  /api/ai/settings        which brain answers, the Ollama model and its fixed limits
    PUT  /api/ai/brain           {"brain": "demo" | "ollama"}
    PUT  /api/ai/ollama-model    {"model": "qwen2.5:1.5b"}
    GET  /api/ai/ollama-models   the models Ollama has pulled (GET /api/tags) → {"models", "error"}
    POST /api/ai/test            one tiny real Ollama call → {"ok", "message", "kind", "seconds"}

Ollama runs on this PC (127.0.0.1:11434, fixed). There is no key, so nothing secret is stored.
"""

from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.orm import Session

from app import audit
from app.ai import brain, ollama
from app.ai.providers import ProviderError
from app.db import get_session
from app.security import AuthContext, current_auth

log = logging.getLogger("village.ai")

router = APIRouter(prefix="/ai", tags=["ai"])

TestKind = Literal["ok", "not_running", "model_missing", "timeout", "unavailable", "empty", "refused"]


class ProviderInfo(BaseModel):
    id: str
    label: str
    enabled: bool  # False: not built yet (a stub)
    tested: bool  # tested with real credentials / a real call by the assistant's own tests


class OllamaInfo(BaseModel):
    model: str
    badge: str
    base_url: str
    num_ctx: int
    max_answer_tokens: int
    keep_alive: str
    history_messages: int
    timeout_seconds: int


class AiSettings(BaseModel):
    brain: brain.BrainChoice
    providers: list[ProviderInfo]
    ollama: OllamaInfo


class BrainChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brain: brain.BrainChoice


class ModelChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str

    @field_validator("model")
    @classmethod
    def _model_name(cls, value: str) -> str:
        value = value.strip()
        if not ollama.MODEL_RE.fullmatch(value):
            raise ValueError("an Ollama model name such as qwen2.5:1.5b")
        return value


class ModelList(BaseModel):
    models: list[str]
    error: str | None  # plain words when Ollama could not be asked


class TestResult(BaseModel):
    ok: bool
    message: str
    kind: TestKind
    seconds: float | None  # time taken by the real call (None when it did not get that far)


def _settings(db: Session) -> AiSettings:
    model = brain.model(db)
    return AiSettings(
        brain=brain.choice(db),
        providers=[
            ProviderInfo(id="demo", label="Demo", enabled=True, tested=True),
            ProviderInfo(id="ollama", label=ollama.badge(model), enabled=True, tested=False),
            *(ProviderInfo(id=stub.name, label=stub.label, enabled=stub.enabled, tested=stub.tested) for stub in brain.STUBS),
        ],
        ollama=OllamaInfo(
            model=model,
            badge=ollama.badge(model),
            base_url=ollama.BASE_URL,
            num_ctx=ollama.NUM_CTX,
            max_answer_tokens=ollama.NUM_PREDICT,
            keep_alive=ollama.KEEP_ALIVE,
            history_messages=ollama.HISTORY_MESSAGES,
            timeout_seconds=int(ollama.TIMEOUT_SECONDS),
        ),
    )


@router.get("/settings", response_model=AiSettings)
def get_ai_settings(db: Session = Depends(get_session)) -> AiSettings:
    return _settings(db)


@router.put("/brain", response_model=AiSettings)
def set_brain(body: BrainChange, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> AiSettings:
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
    if body.brain == "ollama":
        brain.warm_up_in_background(db)  # DEV-PERF-01: the first answer finds it loaded
    return _settings(db)


@router.put("/ollama-model", response_model=AiSettings)
def set_model(body: ModelChange, auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> AiSettings:
    before = brain.model(db)
    brain.set_model(db, body.model)
    if before != body.model:
        audit.record(
            db,
            "ai.model_changed",
            actor=audit.chairman(auth.user.username),
            summary=f"Ollama model changed from {before} to {body.model}.",
            details={"from": before, "to": body.model},
        )
    db.commit()
    if before != body.model and brain.choice(db) == "ollama":
        brain.warm_up_in_background(db, body.model)
    return _settings(db)


@router.get("/ollama-models", response_model=ModelList)
async def list_models(db: Session = Depends(get_session)) -> ModelList:
    provider = brain.ollama(db)
    db.close()  # no database connection held while Ollama is asked
    try:
        return ModelList(models=await provider.list_models(), error=None)
    except ProviderError as exc:
        return ModelList(models=[], error=exc.message)
    except Exception:  # noqa: BLE001  (plain words, never a stack trace in the UI)
        log.exception("ai: listing the Ollama models failed unexpectedly")
        return ModelList(models=[], error="Could not ask Ollama for its models (see the village log).")


@router.post("/test", response_model=TestResult)
async def test_connection(auth: AuthContext = Depends(current_auth), db: Session = Depends(get_session)) -> TestResult:
    """One tiny real call to the chosen Ollama model: OK and the seconds taken, or why not."""
    provider = brain.ollama(db)
    db.close()
    try:
        seconds, reply = await provider.test_connection()
    except ProviderError as exc:
        return TestResult(ok=False, message=exc.message, kind=exc.kind, seconds=None)
    except Exception:  # noqa: BLE001
        log.exception("ai: the connection test failed unexpectedly")
        return TestResult(ok=False, message="The test failed for an unexpected reason (see the village log).", kind="refused", seconds=None)
    said = f' (it said "{reply}")' if reply else ""
    return TestResult(
        ok=True,
        message=f"Ollama answered with {provider.model} in {seconds:.1f} s{said}.",
        kind="ok",
        seconds=round(seconds, 2),
    )
