"""The owner's choice of chat brain: Demo (default) or Gemini.

- The choice is the `app_meta` row "chat_provider" ("demo" when missing): not a secret.
- The Gemini key lives only in data/.env (VILLAGE_GEMINI_API_KEY, mode 600), saved with
  `save_env_value` like the other secrets. It is never stored in the database, logged or returned:
  the API shows only "key set" and its last 4 characters.
- Gemini is used only when the owner chose it AND a key is set; otherwise every answer is Demo.
"""

from __future__ import annotations

from typing import Literal

import httpx
from sqlalchemy.orm import Session

from app.ai.gemini import GeminiProvider
from app.ai.providers import ChatProvider, ClaudeProvider, OllamaProvider
from app.config import get_settings, save_env_value
from app.db import utcnow
from app.models import AppMeta, get_meta

BrainChoice = Literal["demo", "gemini"]
CHOICES: tuple[BrainChoice, ...] = ("demo", "gemini")
META_KEY = "chat_provider"
GEMINI_ENV_KEY = "VILLAGE_GEMINI_API_KEY"

# Tests hand in an httpx.MockTransport here; None = the real network.
gemini_transport: httpx.AsyncBaseTransport | None = None

# Not enabled yet; listed so the Settings page can say so (D-AI-01: "later").
STUBS: tuple[ChatProvider, ...] = (ClaudeProvider(), OllamaProvider())


def choice(db: Session) -> BrainChoice:
    value = get_meta(db, META_KEY)
    return "gemini" if value == "gemini" else "demo"


def set_choice(db: Session, value: BrainChoice) -> None:
    """Caller commits."""
    row = db.get(AppMeta, META_KEY)
    if row is None:
        db.add(AppMeta(key=META_KEY, value=value, updated_at=utcnow()))
    else:
        row.value = value
        row.updated_at = utcnow()


def gemini_key() -> str | None:
    secret = get_settings().gemini_api_key
    return secret.get_secret_value() if secret is not None else None


def key_hint(key: str | None) -> str | None:
    """The last 4 characters, for "key set ✓ ····abcd". None when there is no key."""
    return key[-4:] if key and len(key) >= 8 else None


def save_gemini_key(key: str) -> None:
    save_env_value(GEMINI_ENV_KEY, key)


def remove_gemini_key() -> None:
    save_env_value(GEMINI_ENV_KEY, "")  # blank = no key (the setting treats it as None)


def gemini() -> GeminiProvider:
    return GeminiProvider(gemini_key(), get_settings().gemini_model, transport=gemini_transport)


def active(db: Session) -> GeminiProvider | None:
    """The AI provider that answers open questions now, or None for Demo."""
    if choice(db) != "gemini":
        return None
    provider = gemini()
    return provider if provider.is_configured() else None
