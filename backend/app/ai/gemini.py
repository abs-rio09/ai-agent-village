"""Gemini API provider (D-AI-01): Google's REST API over httpx, no SDK.

    POST https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse

The key is sent in the `x-goog-api-key` header, never in the URL, so it cannot end up in a log
line that prints the request URL. Google's free tier may use the content to improve its
products (Google's pricing page), which is why the chat badge says so.

NOT tested with a real key by the assistant (no key was available); the request and response
shapes follow Google's API reference and are covered by tests with mocked HTTP only.
"""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator, Sequence
from typing import Any

import httpx

from app.ai.providers import ChatProvider, ChatTurn, ProviderError

log = logging.getLogger("village.ai")

API_BASE = "https://generativelanguage.googleapis.com/v1beta"
BADGE = "Gemini (free tier — Google may use this data)"
MAX_OUTPUT_TOKENS = 2048
TIMEOUT = httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0)


def _contents(history: Sequence[ChatTurn]) -> list[dict[str, Any]]:
    turns = list(history)
    while turns and turns[0].role != "user":  # the conversation sent must start with the user
        turns.pop(0)
    return [{"role": "user" if turn.role == "user" else "model", "parts": [{"text": turn.content}]} for turn in turns]


def _error_for(status: int, body: bytes, model: str) -> ProviderError:
    """A friendly error for an HTTP error answer. Google's own text is not passed on."""
    reason = ""
    try:
        error = json.loads(body or b"{}").get("error", {})
        reason = f"{error.get('status', '')} {json.dumps(error.get('details', ''))}"
    except (ValueError, AttributeError):
        pass
    log.warning("gemini: HTTP %s (%s)", status, reason.split(" ", 1)[0] or "no status")
    if status == 429:
        return ProviderError(
            "rate_limit",
            "Gemini's free-tier limit is used up for now (HTTP 429). Wait a minute and try again; "
            "if the daily limit is reached, it resets at midnight Pacific time.",
        )
    if status in (401, 403) or (status == 400 and ("API_KEY_INVALID" in reason or "API key" in reason)):
        return ProviderError(
            "bad_key",
            "Google did not accept the Gemini API key. Check it in Control Room → Settings → AI brain.",
        )
    if status == 404:
        return ProviderError("bad_model", f"Google does not know the model '{model}' (HTTP 404).")
    if status >= 500:
        return ProviderError("unavailable", f"Gemini is not available right now (HTTP {status}). Try again later.")
    return ProviderError("refused", f"Gemini refused the request (HTTP {status}).")


def _texts(chunk: dict[str, Any]) -> tuple[str, str | None]:
    """(text of this chunk, the block reason if the answer was blocked)."""
    feedback = chunk.get("promptFeedback") or {}
    if feedback.get("blockReason"):
        return "", str(feedback["blockReason"])
    text = ""
    for candidate in (chunk.get("candidates") or [])[:1]:
        for part in (candidate.get("content") or {}).get("parts") or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str) and not part.get("thought"):
                text += part["text"]
        reason = candidate.get("finishReason")
        if not text and reason in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION"):
            return "", str(reason)
    return text, None


class GeminiProvider(ChatProvider):
    name = "gemini"
    label = BADGE
    tested = False  # NOT tested with a real key

    def __init__(self, api_key: str | None, model: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._key = api_key
        self.model = model
        self._transport = transport  # tests hand in an httpx.MockTransport

    def __repr__(self) -> str:  # never shows the key
        return f"GeminiProvider(model={self.model!r}, key_set={self._key is not None})"

    def is_configured(self) -> bool:
        return bool(self._key)

    def _client(self) -> httpx.AsyncClient:
        assert self._key
        return httpx.AsyncClient(
            base_url=API_BASE,
            headers={"x-goog-api-key": self._key, "Content-Type": "application/json"},
            timeout=TIMEOUT,
            transport=self._transport,
        )

    async def stream(self, system: str, history: Sequence[ChatTurn]) -> AsyncIterator[str]:
        if not self._key:
            raise ProviderError("bad_key", "No Gemini API key is set.")
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": _contents(history),
            "generationConfig": {"maxOutputTokens": MAX_OUTPUT_TOKENS},
        }
        got_text = False
        try:
            async with self._client() as client:
                async with client.stream(
                    "POST", f"/models/{self.model}:streamGenerateContent", params={"alt": "sse"}, json=body
                ) as response:
                    if response.status_code != 200:
                        raise _error_for(response.status_code, await response.aread(), self.model)
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        try:
                            chunk = json.loads(line[5:].strip())
                        except ValueError:
                            continue
                        text, blocked = _texts(chunk)
                        if blocked:
                            raise ProviderError("blocked", f"Gemini did not answer this message (blocked: {blocked}).")
                        if text:
                            got_text = True
                            yield text
        except ProviderError:
            raise
        except httpx.TimeoutException:
            log.warning("gemini: timed out")
            raise ProviderError("timeout", "Gemini took too long to answer (timeout). Try again.") from None
        except httpx.TransportError:
            log.warning("gemini: could not connect")
            raise ProviderError("offline", "Could not reach Google's Gemini API. Is the internet connection up?") from None
        if not got_text:
            raise ProviderError("empty", "Gemini sent an empty answer.")

    async def test_connection(self) -> None:
        """One tiny real call (a few output tokens). Raises ProviderError when it fails."""
        if not self._key:
            raise ProviderError("bad_key", "No Gemini API key is set.")
        body = {
            "contents": [{"role": "user", "parts": [{"text": "Reply with the single word OK."}]}],
            "generationConfig": {"maxOutputTokens": 16},
        }
        try:
            async with self._client() as client:
                response = await client.post(f"/models/{self.model}:generateContent", json=body)
        except httpx.TimeoutException:
            raise ProviderError("timeout", "Gemini took too long to answer (timeout).") from None
        except httpx.TransportError:
            raise ProviderError("offline", "Could not reach Google's Gemini API. Is the internet connection up?") from None
        if response.status_code != 200:
            raise _error_for(response.status_code, response.content, self.model)
