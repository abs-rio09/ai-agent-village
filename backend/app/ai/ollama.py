"""Ollama provider (D-AI-01, revised 2026-11-29): a small local model, over httpx, no SDK.

    POST http://127.0.0.1:11434/api/chat     stream=true → one JSON object per line (NDJSON)
    GET  http://127.0.0.1:11434/api/tags     the models that are pulled

The base URL is fixed to this PC (127.0.0.1): nothing leaves the machine. Settings are kept light
for 8 GB RAM, no GPU: the last 6 messages in a 2048-token context, at most ~512 answer tokens, and the model stays
loaded for 5 minutes after the last answer ("keep_alive") so Chrome gets the RAM back.
"""

from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import AsyncIterator, Sequence
from typing import Any

import httpx

from app.ai.providers import ChatProvider, ChatTurn, ProviderError

log = logging.getLogger("village.ai")

BASE_URL = "http://127.0.0.1:11434"  # fixed: this PC only
DEFAULT_MODEL = "qwen2.5:1.5b"
NUM_CTX = 2048
NUM_PREDICT = 512  # the longest answer, in tokens
KEEP_ALIVE = "5m"
HISTORY_MESSAGES = 6  # the last messages of the conversation sent as context
TIMEOUT_SECONDS = 60.0
WARMUP_TIMEOUT = 120.0  # a cold load from disk on this CPU; it runs in the background
# connect: Ollama is on this PC, so a slow connect means it is not running. read: the wait for the
# first piece (a cold model load on this CPU takes a while) and between two pieces.
TIMEOUT = httpx.Timeout(TIMEOUT_SECONDS, connect=3.0)

# Ollama model names: "qwen2.5:1.5b", "llama3.2:latest", "hf.co/user/repo:Q4_K_M" …
MODEL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/\-]{0,127}")


def badge(model: str) -> str:
    return f"Ollama · {model} (local)"


def _not_running() -> ProviderError:
    return ProviderError(
        "not_running",
        "Ollama is not running on this PC (nothing answers on 127.0.0.1:11434). "
        "Start Ollama (for example `ollama serve`), then try again.",
    )


def _timeout() -> ProviderError:
    return ProviderError(
        "timeout",
        f"Ollama took longer than {TIMEOUT_SECONDS:.0f} seconds to answer (timeout). "
        "The PC may be busy or short of free RAM; try again, or close some Chrome tabs.",
    )


def _error_for(status: int, body: bytes | str, model: str) -> ProviderError:
    """Plain words for an Ollama error answer (HTTP error or an {"error": …} line)."""
    try:
        text = str(json.loads(body or "{}").get("error", "")) if not isinstance(body, str) else body
    except (ValueError, AttributeError):
        text = ""
    lowered = text.lower()
    log.warning("ollama: HTTP %s (%s)", status, "model not found" if "not found" in lowered else "error")
    if status == 404 or ("model" in lowered and "not found" in lowered):
        return ProviderError(
            "model_missing",
            f"The model '{model}' is not pulled in Ollama. Pull it with `ollama pull {model}`, "
            "or choose another model in Control Room → Settings → AI brain.",
        )
    if "memory" in lowered:
        return ProviderError(
            "unavailable",
            f"Ollama could not load '{model}': not enough free RAM. Close some programs or Chrome tabs and try again.",
        )
    return ProviderError("unavailable", f"Ollama could not answer (HTTP {status}). Ollama's own log has the details.")


def _messages(system: str, history: Sequence[ChatTurn]) -> list[dict[str, str]]:
    return [{"role": "system", "content": system}, *({"role": turn.role, "content": turn.content} for turn in history)]


class OllamaProvider(ChatProvider):
    name = "ollama"
    tested = False  # set from the owner's Test connection, not here

    def __init__(self, model: str = DEFAULT_MODEL, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.model = model
        self._transport = transport  # tests hand in an httpx.MockTransport

    def __repr__(self) -> str:
        return f"OllamaProvider(model={self.model!r})"

    @property
    def label(self) -> str:  # type: ignore[override]
        return badge(self.model)

    def is_configured(self) -> bool:
        return True  # no key needed; whether it runs is found out by calling it

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=BASE_URL, timeout=TIMEOUT, transport=self._transport, trust_env=False)

    def _body(self, messages: list[dict[str, str]], stream: bool, num_predict: int) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "keep_alive": KEEP_ALIVE,
            "options": {"num_ctx": NUM_CTX, "num_predict": num_predict},
        }

    async def stream(self, system: str, history: Sequence[ChatTurn]) -> AsyncIterator[str]:
        body = self._body(_messages(system, history), stream=True, num_predict=NUM_PREDICT)
        got_text = False
        try:
            async with self._client() as client:
                async with client.stream("POST", "/api/chat", json=body) as response:
                    if response.status_code != 200:
                        raise _error_for(response.status_code, await response.aread(), self.model)
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            chunk = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(chunk, dict):
                            continue
                        if chunk.get("error"):
                            raise _error_for(500, str(chunk["error"]), self.model)
                        text = (chunk.get("message") or {}).get("content")
                        if isinstance(text, str) and text:
                            got_text = True
                            yield text
                        if chunk.get("done"):
                            break
        except ProviderError:
            raise
        except (httpx.ConnectError, httpx.ConnectTimeout):
            log.warning("ollama: not reachable")
            raise _not_running() from None
        except httpx.TimeoutException:
            log.warning("ollama: timed out")
            raise _timeout() from None
        except httpx.TransportError:
            log.warning("ollama: the connection broke")
            raise ProviderError("unavailable", "The connection to Ollama broke off. Try again.") from None
        if not got_text:
            raise ProviderError("empty", "Ollama sent an empty answer.")

    async def warm_up(self, system: str) -> float:
        """Load the model into RAM AND let Ollama read the chat's system prompt once (one answer
        token), with the chat's own num_ctx — a different num_ctx would make Ollama load the model
        again. Ollama keeps that prompt prefix cached, so the next answer starts in a fraction of a
        second instead of re-reading persona + facts (measured: ~4–5 s → ~0.15 s on this PC).
        Kept for KEEP_ALIVE. Returns the seconds it took. Raises ProviderError."""
        started = time.perf_counter()
        body = self._body([{"role": "system", "content": system}], stream=False, num_predict=1)
        try:
            async with self._client() as client:
                response = await client.post("/api/chat", json=body, timeout=httpx.Timeout(WARMUP_TIMEOUT, connect=3.0))
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise _not_running() from None
        except httpx.TimeoutException:
            raise ProviderError("timeout", f"Ollama did not load '{self.model}' within {WARMUP_TIMEOUT:.0f} seconds.") from None
        except httpx.TransportError:
            raise _not_running() from None
        if response.status_code != 200:
            raise _error_for(response.status_code, response.content, self.model)
        return time.perf_counter() - started

    async def list_models(self) -> list[str]:
        """The names of the pulled models (GET /api/tags)."""
        try:
            async with self._client() as client:
                response = await client.get("/api/tags", timeout=httpx.Timeout(5.0, connect=3.0))
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise _not_running() from None
        except httpx.TimeoutException:
            raise ProviderError("timeout", "Ollama did not list its models within 5 seconds.") from None
        except httpx.TransportError:
            raise _not_running() from None
        if response.status_code != 200:
            raise _error_for(response.status_code, response.content, self.model)
        try:
            models = response.json().get("models") or []
        except (ValueError, AttributeError):
            raise ProviderError("unavailable", "Ollama answered /api/tags with something unexpected.") from None
        return sorted({str(item["name"]) for item in models if isinstance(item, dict) and item.get("name")})

    async def test_connection(self) -> tuple[float, str]:
        """One tiny real call (a few answer tokens). Returns (seconds taken, the reply text).
        Raises ProviderError when it fails."""
        messages = [{"role": "user", "content": "Reply with the single word OK."}]
        started = time.perf_counter()
        try:
            async with self._client() as client:
                response = await client.post("/api/chat", json=self._body(messages, stream=False, num_predict=8))
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise _not_running() from None
        except httpx.TimeoutException:
            raise _timeout() from None
        except httpx.TransportError:
            raise _not_running() from None
        seconds = time.perf_counter() - started
        if response.status_code != 200:
            raise _error_for(response.status_code, response.content, self.model)
        try:
            data = response.json()
        except ValueError:
            raise ProviderError("unavailable", "Ollama answered with something unexpected.") from None
        if isinstance(data, dict) and data.get("error"):
            raise _error_for(500, str(data["error"]), self.model)
        reply = str(((data or {}).get("message") or {}).get("content") or "").strip()
        return seconds, reply[:60]
