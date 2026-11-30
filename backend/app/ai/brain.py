"""The owner's choice of chat brain (D-AI-01, revised): Demo (default) or Ollama (local).

- The choice is the `app_meta` row "chat_provider" ("demo" when missing), the Ollama model the
  row "ollama_model" (default qwen2.5:1.5b). Neither is a secret; Ollama needs no key.
- Ollama is used only when the owner chose it. When it is off, not reachable, has not pulled the
  model or times out, that one reply says why and Demo answers it (app.api.chat).
"""

from __future__ import annotations

from typing import Literal

import httpx
from sqlalchemy.orm import Session

from app.ai.ollama import DEFAULT_MODEL, MODEL_RE, OllamaProvider
from app.ai.providers import ChatProvider, ClaudeProvider
from app.db import utcnow
from app.models import AppMeta, get_meta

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
