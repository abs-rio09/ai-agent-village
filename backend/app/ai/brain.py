"""The owner's choice of chat brain (D-AI-01, revised): Demo (default) or Ollama (local).

- The choice is the `app_meta` row "chat_provider" ("demo" when missing), the Ollama model the
  row "ollama_model" (default qwen2.5:1.5b). Neither is a secret; Ollama needs no key.
- Ollama is used only when the owner chose it. When it is off, not reachable, has not pulled the
  model or times out, that one reply says why and Demo answers it (app.api.chat).
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Literal

import httpx
from sqlalchemy.orm import Session

from app.ai.ollama import DEFAULT_MODEL, KEEP_ALIVE, MODEL_RE, OllamaProvider
from app.ai.providers import ChatProvider, ClaudeProvider, ProviderError
from app.config import get_settings
from app.db import utcnow
from app.models import AppMeta, get_meta

log = logging.getLogger("village.ai")

BrainChoice = Literal["demo", "ollama"]
CHOICES: tuple[BrainChoice, ...] = ("demo", "ollama")
META_KEY = "chat_provider"
MODEL_KEY = "ollama_model"

# Tests hand in an httpx.MockTransport here; None = the real Ollama on 127.0.0.1.
ollama_transport: httpx.AsyncBaseTransport | None = None

# Not enabled yet; listed so the Settings page can say so (D-AI-01: Claude API "later").
STUBS: tuple[ChatProvider, ...] = (ClaudeProvider(),)


def _set_meta(db: Session, key: str, value: str) -> None:
    row = db.get(AppMeta, key)
    if row is None:
        db.add(AppMeta(key=key, value=value, updated_at=utcnow()))
    else:
        row.value = value
        row.updated_at = utcnow()


def choice(db: Session) -> BrainChoice:
    return "ollama" if get_meta(db, META_KEY) == "ollama" else "demo"


def set_choice(db: Session, value: BrainChoice) -> None:
    """Caller commits."""
    _set_meta(db, META_KEY, value)


def model(db: Session) -> str:
    value = get_meta(db, MODEL_KEY)
    return value if value and MODEL_RE.fullmatch(value) else DEFAULT_MODEL


def set_model(db: Session, value: str) -> None:
    """Caller commits. `value` must match MODEL_RE (the API checks it)."""
    _set_meta(db, MODEL_KEY, value)


def ollama(db: Session) -> OllamaProvider:
    return OllamaProvider(model(db), transport=ollama_transport)


def active(db: Session) -> OllamaProvider | None:
    """The AI provider that answers open questions now, or None for Demo."""
    return ollama(db) if choice(db) == "ollama" else None


# ---------------------------------------------------------------- warm-up (DEV-PERF-01)


def warm_up_in_background(db: Session, model_name: str | None = None) -> threading.Thread | None:
    """Load the model in Ollama and let it read the current system prompt, on a background thread
    (the caller never waits). Logs how long it took, or why it failed. Returns the thread (tests
    join it), or None when switched off."""
    if not get_settings().model_warmup:
        return None
    from app.ai.context import current_system_prompt  # here: context imports the scheduler

    model_name = model_name or model(db)
    system = current_system_prompt(db)  # read now, in the caller's session; the thread gets text only
    provider = OllamaProvider(model_name, transport=ollama_transport)

    def run() -> None:
        try:
            seconds = asyncio.run(provider.warm_up(system))
            log.info("ollama warm-up: %s loaded and read the system prompt in %.1f s (kept for %s)", model_name, seconds, KEEP_ALIVE)
        except ProviderError as exc:
            log.warning("ollama warm-up of %s failed: %s", model_name, exc.message)
        except Exception:  # noqa: BLE001  (a warm-up must never take the village down)
            log.exception("ollama warm-up of %s failed unexpectedly", model_name)

    thread = threading.Thread(target=run, name="ollama-warmup", daemon=True)
    thread.start()
    return thread


def warm_up_if_chosen(db: Session) -> threading.Thread | None:
    """At village start: warm up only when the owner chose Ollama."""
    return warm_up_in_background(db) if choice(db) == "ollama" else None
