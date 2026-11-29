"""M7-A: the chat provider interface, the Gemini provider (mocked HTTP only), the AI brain
settings, the Demo fallback, and that the key never leaves data/.env."""

from __future__ import annotations

import asyncio
import json
import logging
import sqlite3
import stat
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app import chat
from app.ai import brain
from app.ai.gemini import BADGE, GeminiProvider
from app.ai.providers import ChatTurn, ClaudeProvider, DemoProvider, OllamaProvider, ProviderError
from app.api import chat as chat_api
from app.config import env_file_path, get_settings
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import answer_text, new_chat, say

KEY = "AIzaTEST-secret-key-1234567890-wxyz"


@pytest.fixture(autouse=True)
def _no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat_api, "CHUNK_DELAY", 0)


class FakeGoogle:
    """An httpx.MockTransport that records the requests and answers with `reply(request)`."""

    def __init__(self, reply: Callable[[httpx.Request], httpx.Response]) -> None:
        self.requests: list[httpx.Request] = []
        self._reply = reply
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self._reply(request)

    def body(self, index: int = -1) -> dict[str, Any]:
        return json.loads(self.requests[index].content)


def sse(*texts: str) -> httpx.Response:
    lines = "".join(
        "data: " + json.dumps({"candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}]}) + "\r\n\r\n"
        for text in texts
    )
    return httpx.Response(200, content=lines.encode(), headers={"Content-Type": "text/event-stream"})


def google_error(code: int, status: str, reason: str | None = None) -> httpx.Response:
    error: dict[str, Any] = {"code": code, "message": "Google's own words", "status": status}
    if reason:
        error["details"] = [{"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": reason}]
    return httpx.Response(code, json={"error": error})


def use(monkeypatch: pytest.MonkeyPatch, google: FakeGoogle) -> FakeGoogle:
    monkeypatch.setattr(brain, "gemini_transport", google.transport)
    return google


def turn_on(api: TestClient) -> dict[str, Any]:  # noqa: F811
    ok(api.put("/api/ai/gemini-key", json={"api_key": KEY}))
    return ok(api.put("/api/ai/brain", json={"brain": "gemini"}))


def done_of(found: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    finished = [data for name, data in found if name == "done"]
    assert len(finished) == 1, found
    return finished[0]


def stored(api: TestClient, conversation_id: int) -> list[dict[str, Any]]:  # noqa: F811
    return ok(api.get(f"/api/chat/conversations/{conversation_id}/messages"))


# ---------------------------------------------------------------- the interface


def collect(provider: Any, history: tuple[ChatTurn, ...] = (ChatTurn("user", "hi"),)) -> list[str]:
    async def run() -> list[str]:
        return [piece async for piece in provider.stream("system", history)]

    return asyncio.run(run())


def test_demo_provider_streams_the_whole_text_in_pieces() -> None:
    text = "A Demo answer that is longer than one piece."
    pieces = collect(DemoProvider(text))
    assert len(pieces) > 1 and "".join(pieces) == text
    assert DemoProvider(text).is_configured() and DemoProvider.name == "demo"


@pytest.mark.parametrize("stub", [ClaudeProvider(), OllamaProvider()])
def test_claude_and_ollama_are_stubs_not_enabled_not_tested(stub: Any) -> None:
    assert stub.enabled is False and stub.tested is False and stub.is_configured() is False
    with pytest.raises(ProviderError):
        collect(stub)


def test_gemini_provider_never_shows_its_key() -> None:
    provider = GeminiProvider(KEY, "gemini-3.8-flash")
    assert KEY not in repr(provider) and KEY not in str(provider.__dict__.keys())
    assert GeminiProvider(None, "m").is_configured() is False


def test_gemini_stream_request_shape_and_text() -> None:
    google = FakeGoogle(lambda request: sse("Hello ", "there", "!"))
    provider = GeminiProvider(KEY, "gemini-3.8-flash", transport=google.transport)
    history = (ChatTurn("assistant", "an old reply first"), ChatTurn("user", "Hi"), ChatTurn("assistant", "Hello"), ChatTurn("user", "How?"))
    assert collect(provider, history) == ["Hello ", "there", "!"]
    request = google.requests[0]
    assert request.method == "POST"
    assert request.url.path == "/v1beta/models/gemini-3.8-flash:streamGenerateContent"
    assert request.url.params["alt"] == "sse"
    assert request.headers["x-goog-api-key"] == KEY
    assert KEY not in str(request.url)  # never in the URL (URLs end up in logs)
    body = google.body()
    assert body["systemInstruction"] == {"parts": [{"text": "system"}]}
    # a leading assistant message is dropped: the contents start with the user
    assert [(item["role"], item["parts"][0]["text"]) for item in body["contents"]] == [
        ("user", "Hi"),
        ("model", "Hello"),
        ("user", "How?"),
    ]


def test_gemini_skips_thoughts_and_reports_blocked_and_empty() -> None:
    thoughts = 'data: {"candidates": [{"content": {"parts": [{"text": "hmm", "thought": true}, {"text": "Answer"}]}}]}\n\n'
    google = FakeGoogle(lambda request: httpx.Response(200, content=thoughts.encode()))
    assert collect(GeminiProvider(KEY, "m", transport=google.transport)) == ["Answer"]

    blocked = 'data: {"promptFeedback": {"blockReason": "SAFETY"}}\n\n'
    google = FakeGoogle(lambda request: httpx.Response(200, content=blocked.encode()))
    with pytest.raises(ProviderError) as caught:
        collect(GeminiProvider(KEY, "m", transport=google.transport))
    assert caught.value.kind == "blocked"

    google = FakeGoogle(lambda request: httpx.Response(200, content=b""))
    with pytest.raises(ProviderError) as caught:
        collect(GeminiProvider(KEY, "m", transport=google.transport))
    assert caught.value.kind == "empty"


def _raise(error: Exception) -> Callable[[httpx.Request], httpx.Response]:
    def reply(request: httpx.Request) -> httpx.Response:
        raise error

    return reply


@pytest.mark.parametrize(
    ("reply", "kind", "words"),
    [
        (lambda request: google_error(429, "RESOURCE_EXHAUSTED"), "rate_limit", "limit"),
        (lambda request: google_error(401, "UNAUTHENTICATED"), "bad_key", "did not accept"),
        (lambda request: google_error(403, "PERMISSION_DENIED"), "bad_key", "did not accept"),
        (lambda request: google_error(400, "INVALID_ARGUMENT", "API_KEY_INVALID"), "bad_key", "did not accept"),
        (lambda request: google_error(404, "NOT_FOUND"), "bad_model", "does not know the model"),
        (lambda request: google_error(503, "UNAVAILABLE"), "unavailable", "not available"),
        (_raise(httpx.ReadTimeout("slow")), "timeout", "too long"),
        (_raise(httpx.ConnectError("no route")), "offline", "internet"),
    ],
)
def test_gemini_errors_become_plain_words(reply: Any, kind: str, words: str) -> None:
    google = FakeGoogle(reply)
    with pytest.raises(ProviderError) as caught:
        collect(GeminiProvider(KEY, "m", transport=google.transport))
    assert caught.value.kind == kind and words in caught.value.message
    assert "Google's own words" not in caught.value.message and KEY not in caught.value.message


# ---------------------------------------------------------------- settings API


def test_default_is_demo_and_chat_works_as_before(api: TestClient) -> None:  # noqa: F811
    settings = ok(api.get("/api/ai/settings"))
    assert settings["brain"] == "demo"
    assert settings["gemini"] == {"key_set": False, "key_last4": None, "model": "gemini-3.8-flash", "badge": BADGE}
    ids = {item["id"]: item for item in settings["providers"]}
    assert ids["gemini"]["tested"] is False and ids["anthropic"]["enabled"] is False and ids["ollama"]["enabled"] is False

    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "What is the capital of France?")
    assert answer_text(found) == chat.demo_answer(None, "What is the capital of France?").text  # type: ignore[arg-type]
    assert done_of(found)["provider"] == "demo" and done_of(found)["notice"] is None


def test_gemini_needs_a_key_first(api: TestClient) -> None:  # noqa: F811
    response = api.put("/api/ai/brain", json={"brain": "gemini"})
    assert response.status_code == 409
    assert ok(api.get("/api/ai/settings"))["brain"] == "demo"
    assert api.put("/api/ai/brain", json={"brain": "anthropic"}).status_code == 422  # a stub cannot be chosen


@pytest.mark.parametrize("bad", ["short", "has a space in it 1234567890", "x" * 201, "line\nbreak-1234567890abcdef"])
def test_a_malformed_key_is_refused_and_not_echoed(api: TestClient, bad: str) -> None:  # noqa: F811
    response = api.put("/api/ai/gemini-key", json={"api_key": bad})
    assert response.status_code == 422
    assert bad not in response.text


def test_the_key_is_saved_in_env_only_and_never_returned(api: TestClient) -> None:  # noqa: F811
    saved = ok(api.put("/api/ai/gemini-key", json={"api_key": f"  {KEY}  "}))
    assert saved["gemini"]["key_set"] is True and saved["gemini"]["key_last4"] == "wxyz"
    assert saved["brain"] == "demo"  # saving a key does not switch the brain on
    for path in ("/api/ai/settings", "/api/health", "/api/village"):
        assert KEY not in api.get(path).text
    switched = api.put("/api/ai/brain", json={"brain": "gemini"})
    assert KEY not in switched.text and switched.json()["brain"] == "gemini"

    env_file = env_file_path()
    assert f"VILLAGE_GEMINI_API_KEY={KEY}" in env_file.read_text(encoding="utf-8").splitlines()
    assert stat.S_IMODE(env_file.stat().st_mode) == 0o600
    with sqlite3.connect(get_settings().db_file) as connection:
        dump = "\n".join(connection.iterdump())
    assert KEY not in dump and KEY[-12:] not in dump  # not in the DB (audit log included)
    assert "ai.key_saved" in dump and "ai.brain_changed" in dump


def test_removing_the_key_switches_back_to_demo(api: TestClient) -> None:  # noqa: F811
    turn_on(api)
    removed = ok(api.delete("/api/ai/gemini-key"))
    assert removed["brain"] == "demo" and removed["gemini"]["key_set"] is False
    assert f"VILLAGE_GEMINI_API_KEY=" in env_file_path().read_text(encoding="utf-8").splitlines()
    assert ok(api.get("/api/health"))["demo_mode"] is True


def test_health_demo_mode_follows_the_brain(api: TestClient) -> None:  # noqa: F811
    assert ok(api.get("/api/health"))["demo_mode"] is True
    ok(api.put("/api/ai/gemini-key", json={"api_key": KEY}))
    assert ok(api.get("/api/health"))["demo_mode"] is True  # a key alone does not turn Gemini on
    ok(api.put("/api/ai/brain", json={"brain": "gemini"}))
    assert ok(api.get("/api/health"))["demo_mode"] is False


def test_test_connection_ok_and_errors(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    result = ok(api.post("/api/ai/test"))
    assert result["ok"] is False and result["kind"] == "bad_key" and "No Gemini API key" in result["message"]

    ok(api.put("/api/ai/gemini-key", json={"api_key": KEY}))
    google = use(monkeypatch, FakeGoogle(lambda request: httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "OK"}]}}]})))
    result = ok(api.post("/api/ai/test"))
    assert result == {"ok": True, "message": "Connected: Google answered with model gemini-3.8-flash.", "kind": "ok"}
    assert len(google.requests) == 1 and google.requests[0].url.path.endswith(":generateContent")
    assert google.body()["generationConfig"]["maxOutputTokens"] == 16  # tiny

    use(monkeypatch, FakeGoogle(lambda request: google_error(429, "RESOURCE_EXHAUSTED")))
    result = ok(api.post("/api/ai/test"))
    assert result["ok"] is False and result["kind"] == "rate_limit"


# ---------------------------------------------------------------- chat with Gemini


def test_open_questions_go_to_gemini_with_the_last_10_messages(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    conversation = new_chat(api)
    for number in range(6):  # 12 messages in Demo mode first
        say(api, conversation["id"], f"question {number}")
    turn_on(api)
    google = use(monkeypatch, FakeGoogle(lambda request: sse("Paris is the ", "capital of France.")))
    found, _ = say(api, conversation["id"], "What is the capital of France?")
    assert answer_text(found) == "Paris is the capital of France."
    done = done_of(found)
    assert done["provider"] == "gemini" and done["notice"] is None
    assert stored(api, conversation["id"])[-1]["provider"] == "gemini"
    assert stored(api, conversation["id"])[-1]["content"] == "Paris is the capital of France."

    body = google.body()
    contents = body["contents"]
    # the last 10 messages: 9 earlier ones + the new question; Gemini's list starts with the user,
    # so the oldest of the 10 (an assistant reply) is left out
    assert len(contents) == 9 and contents[0]["role"] == "user" and contents[0]["parts"][0]["text"] == "question 2"
    assert contents[-1] == {"role": "user", "parts": [{"text": "What is the capital of France?"}]}
    system = body["systemInstruction"]["parts"][0]["text"]
    assert "Village Assistant" in system and "I don't know" in system and "Bangla" in system
    assert "Do not claim to be Claude" in system


@pytest.mark.parametrize(
    ("reply", "words"),
    [
        (lambda request: google_error(429, "RESOURCE_EXHAUSTED"), "free-tier limit"),
        (lambda request: google_error(400, "INVALID_ARGUMENT", "API_KEY_INVALID"), "did not accept the Gemini API key"),
        (_raise(httpx.ConnectError("no route")), "internet"),
        (_raise(httpx.ReadTimeout("slow")), "too long"),
    ],
)
def test_gemini_failure_falls_back_to_demo_for_that_reply(
    api: TestClient, monkeypatch: pytest.MonkeyPatch, reply: Any, words: str  # noqa: F811
) -> None:
    turn_on(api)
    use(monkeypatch, FakeGoogle(reply))
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "Tell me a joke")
    text = answer_text(found)
    assert text.startswith("**Gemini could not answer:**") and words in text
    assert "This reply comes from Demo mode instead." in text and "Demo mode" in text
    assert "Traceback" not in text and "Google's own words" not in text
    done = done_of(found)
    assert done["provider"] == "demo" and words in done["notice"]
    assert stored(api, conversation["id"])[-1]["provider"] == "demo"
    assert ok(api.get("/api/ai/settings"))["brain"] == "gemini"  # one failure does not switch it off


def test_an_unexpected_provider_bug_also_falls_back(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    turn_on(api)
    use(monkeypatch, FakeGoogle(_raise(RuntimeError("bug"))))
    found, _ = say(api, new_chat(api)["id"], "Tell me a joke")
    assert "Gemini could not answer" in answer_text(found) and done_of(found)["provider"] == "demo"


def test_gemini_stopping_half_way_keeps_the_text_and_says_why(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    turn_on(api)

    class HalfStream(httpx.AsyncByteStream):
        async def __aiter__(self):  # type: ignore[no-untyped-def]
            yield b'data: {"candidates": [{"content": {"parts": [{"text": "The first half"}]}}]}\n\n'
            raise httpx.ReadError("connection lost")

    use(monkeypatch, FakeGoogle(lambda request: httpx.Response(200, stream=HalfStream())))
    found, _ = say(api, new_chat(api)["id"], "A long story please")
    text = answer_text(found)
    assert text.startswith("The first half") and "Gemini stopped before the end" in text
    assert done_of(found)["provider"] == "gemini"


def test_rules_and_work_still_skip_gemini(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    turn_on(api)
    google = use(monkeypatch, FakeGoogle(lambda request: sse("should not be used")))
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "status")
    assert "Village status" in answer_text(found) and done_of(found)["provider"] == "demo"
    found, _ = say(api, conversation["id"], "help")
    assert "Gemini (free tier)" in answer_text(found)
    found, _ = say(api, conversation["id"], "remind me to water the plants")
    assert done_of(found)["task_id"] is not None or "NOT DONE" in answer_text(found)
    found, _ = say(api, conversation["id"], "@Nobody do the dishes")
    assert "NOT DONE" in answer_text(found)
    assert google.requests == []


def test_the_key_is_never_logged(api: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    caplog.set_level(logging.DEBUG)
    turn_on(api)
    conversation = new_chat(api)
    for reply in (
        lambda request: sse("fine"),
        lambda request: google_error(429, "RESOURCE_EXHAUSTED"),
        lambda request: google_error(400, "INVALID_ARGUMENT", "API_KEY_INVALID"),
        _raise(httpx.ConnectError("no route")),
        _raise(RuntimeError("bug")),
    ):
        use(monkeypatch, FakeGoogle(reply))
        say(api, conversation["id"], "hello there, how are you")
        api.post("/api/ai/test")
    assert caplog.records  # something was logged …
    assert KEY not in caplog.text and KEY[-12:] not in caplog.text  # … but never the key
    log_dir = Path(get_settings().log_path)
    for path in log_dir.glob("*.log") if log_dir.exists() else []:
        assert KEY not in path.read_text(encoding="utf-8", errors="replace")


def test_every_ai_route_needs_a_session(api: TestClient) -> None:  # noqa: F811
    from tests.test_m2_org import api_routes

    ai_routes = {route for route in api_routes(api.app) if route[1].startswith("/api/ai")}
    assert ai_routes == {
        ("GET", "/api/ai/settings"),
        ("PUT", "/api/ai/brain"),
        ("PUT", "/api/ai/gemini-key"),
        ("DELETE", "/api/ai/gemini-key"),
        ("POST", "/api/ai/test"),
    }
    api.cookies.clear()
    for method, path in sorted(ai_routes):
        body = {"brain": "gemini"} if path.endswith("brain") else {"api_key": KEY} if path.endswith("key") else None
        response = api.request(method, path, json=body)
        assert response.status_code == 401, (method, path, response.text)
    assert "VILLAGE_GEMINI_API_KEY" not in env_file_path().read_text(encoding="utf-8")  # nothing was saved
