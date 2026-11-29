"""The chat provider interface: one async method that streams the answer in text pieces.

A provider gets only the system prompt and the last messages of the conversation (plain text).
It has no database session, no tools and no shell or file access: it can only produce text.
Work messages ("remind me…", "@Agent …") never reach it — they become Tasks (app.chat).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Literal

# Characters per piece when a fixed text is streamed (the Demo answers).
CHUNK_CHARS = 12

ErrorKind = Literal["rate_limit", "offline", "timeout", "bad_key", "bad_model", "unavailable", "blocked", "empty", "refused"]


@dataclass(frozen=True)
class ChatTurn:
    role: Literal["user", "assistant"]
    content: str


class ProviderError(Exception):
    """A provider could not answer. `message` is safe to show in the chat: plain words, no key,
    no stack trace, no raw response."""

    def __init__(self, kind: ErrorKind, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message


class ChatProvider(ABC):
    name: str  # stored in chat_message.provider: "demo", "gemini", …
    label: str  # shown on the badge
    enabled: bool = True  # False: a stub that cannot be chosen yet
    tested: bool = False  # True only when it was tested with real credentials

    @abstractmethod
    def is_configured(self) -> bool:
        """True when the provider can answer right now (for example: its key is set)."""

    @abstractmethod
    def stream(self, system: str, history: Sequence[ChatTurn]) -> AsyncIterator[str]:
        """The answer to the last user turn of `history`, piece by piece.

        Raises ProviderError when no (further) answer can be given."""


def text_pieces(text: str, size: int = CHUNK_CHARS) -> list[str]:
    """A fixed text cut into small pieces (whole text, no loss)."""
    return [text[start : start + size] for start in range(0, len(text), size)]


class DemoProvider(ChatProvider):
    """Rule-based, no AI model and no network. The rules (help, status, the Demo reply) live in
    app.chat and need the database, so the answer is worked out first and handed in here."""

    name = "demo"
    label = "Demo"
    tested = True  # it is code in this repository and has its own tests

    def __init__(self, text: str) -> None:
        self.text = text

    def is_configured(self) -> bool:
        return True

    async def stream(self, system: str, history: Sequence[ChatTurn]) -> AsyncIterator[str]:
        for piece in text_pieces(self.text):
            yield piece


class _NotBuilt(ChatProvider):
    """A placeholder that keeps its place in the interface. Not enabled, NOT tested."""

    enabled = False
    tested = False

    def is_configured(self) -> bool:
        return False

    async def stream(self, system: str, history: Sequence[ChatTurn]) -> AsyncIterator[str]:
        raise ProviderError("refused", f"{self.label} is not built yet.")
        yield ""  # pragma: no cover  (makes this an async generator)


class ClaudeProvider(_NotBuilt):
    """Claude API (D-AI-01: later, through this same interface). Stub — not enabled, not tested."""

    name = "anthropic"
    label = "Claude API"


class OllamaProvider(_NotBuilt):
    """A local model through Ollama (D-AI-01: later). Stub — not enabled, not tested."""

    name = "ollama"
    label = "Local model (Ollama)"
