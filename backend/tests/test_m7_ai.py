"""M7: the chat provider interface, the Ollama provider (mocked HTTP), the AI brain settings,
the Demo fallback, the doctor check, and that the removed cloud provider left nothing behind
(DEV-M7-B)."""

from __future__ import annotations

import asyncio
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app import aicheck, chat
from app.ai import brain, ollama
from app.ai.ollama import OllamaProvider
from app.ai.providers import ChatTurn, ClaudeProvider, DemoProvider, ProviderError
from app.api import chat as chat_api
from app.config import Settings, get_settings
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import answer_text, new_chat, say

ROOT = Path(__file__).resolve().parents[2]
MODEL = "qwen2.5:1.5b"
# The removed provider (D-AI-01 revised). Built from two halves so that `grep -ri` for its name
# over backend/ and frontend/src finds nothing, this guard included.
GONE = "gem" + "ini"


@pytest.fixture(autouse=True)
def _no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(chat_api, "CHUNK_DELAY", 0)


class FakeOllama:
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

    def chats(self) -> list[httpx.Request]:
        return [request for request in self.requests if request.url.path == "/api/chat"]


def ndjson(*texts: str, model: str = MODEL) -> httpx.Response:
    lines = [json.dumps({"model": model, "message": {"role": "assistant", "content": text}, "done": False}) for text in texts]
    lines.append(json.dumps({"model": model, "message": {"role": "assistant", "content": ""}, "done": True, "eval_count": 9}))
    return httpx.Response(200, content=("\n".join(lines) + "\n").encode(), headers={"Content-Type": "application/x-ndjson"})


def missing_model(request: httpx.Request) -> httpx.Response:
    name = json.loads(request.content or b"{}").get("model", "?")
    return httpx.Response(404, json={"error": f"model '{name}' not found"})


def _raise(error: Exception) -> Callable[[httpx.Request], httpx.Response]:
    def reply(request: httpx.Request) -> httpx.Response:
        raise error

    return reply


NOT_RUNNING = _raise(httpx.ConnectError("[Errno 111] Connection refused"))
TIMEOUT = _raise(httpx.ReadTimeout("timed out"))


def tags(*names: str) -> httpx.Response:
    return httpx.Response(200, json={"models": [{"name": name, "model": name, "size": 1} for name in names]})


def use(monkeypatch: pytest.MonkeyPatch, fake: FakeOllama) -> FakeOllama:
    monkeypatch.setattr(brain, "ollama_transport", fake.transport)
    return fake


def turn_on(api: TestClient) -> dict[str, Any]:  # noqa: F811
    return ok(api.put("/api/ai/brain", json={"brain": "ollama"}))


def done_of(found: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    finished = [data for name, data in found if name == "done"]
    assert len(finished) == 1, found
    return finished[0]


def stored(api: TestClient, conversation_id: int) -> list[dict[str, Any]]:  # noqa: F811
    return ok(api.get(f"/api/chat/conversations/{conversation_id}/messages"))


def collect(provider: Any, history: tuple[ChatTurn, ...] = (ChatTurn("user", "hi"),)) -> list[str]:
    async def run() -> list[str]:
        return [piece async for piece in provider.stream("system", history)]

    return asyncio.run(run())


# ---------------------------------------------------------------- the interface


def test_demo_provider_streams_the_whole_text_in_pieces() -> None:
    text = "A Demo answer that is longer than one piece."
    pieces = collect(DemoProvider(text))
    assert len(pieces) > 1 and "".join(pieces) == text
    assert DemoProvider(text).is_configured() and DemoProvider.name == "demo"


def test_claude_is_a_stub_not_enabled_not_tested() -> None:
    stub = ClaudeProvider()
    assert stub.enabled is False and stub.tested is False and stub.is_configured() is False
    with pytest.raises(ProviderError):
        collect(stub)


# ---------------------------------------------------------------- the Ollama provider


def test_ollama_stream_request_shape_and_text() -> None:
    fake = FakeOllama(lambda request: ndjson("Hello ", "there", "!"))
    provider = OllamaProvider(MODEL, transport=fake.transport)
    history = (ChatTurn("assistant", "an old reply"), ChatTurn("user", "Hi"), ChatTurn("assistant", "Hello"), ChatTurn("user", "How?"))
    assert collect(provider, history) == ["Hello ", "there", "!"]
    request = fake.requests[0]
    assert request.method == "POST" and str(request.url) == "http://127.0.0.1:11434/api/chat"
    body = fake.body()
    assert body["model"] == MODEL and body["stream"] is True and body["keep_alive"] == "5m"
    assert body["options"] == {"num_ctx": 2048, "num_predict": 512}
    assert body["messages"] == [
        {"role": "system", "content": "system"},
        {"role": "assistant", "content": "an old reply"},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
        {"role": "user", "content": "How?"},
    ]


def test_the_base_url_is_fixed_to_this_pc() -> None:
    assert ollama.BASE_URL == "http://127.0.0.1:11434"
    # not configurable (checked on the class: no data/.env is read here)
    assert not any("ollama" in name for name in Settings.model_fields)


@pytest.mark.parametrize(
    ("reply", "kind", "words"),
    [
        (NOT_RUNNING, "not_running", "Ollama is not running"),
        (_raise(httpx.ConnectTimeout("slow connect")), "not_running", "Ollama is not running"),
        (missing_model, "model_missing", f"ollama pull {MODEL}"),
        (TIMEOUT, "timeout", "longer than 60 seconds"),
        (lambda request: httpx.Response(500, json={"error": "model requires more system memory (5.1 GiB) than is available"}), "unavailable", "not enough free RAM"),
        (lambda request: httpx.Response(500, json={"error": "something else"}), "unavailable", "HTTP 500"),
        (lambda request: httpx.Response(200, content=b'{"error": "model \'x\' not found"}\n'), "model_missing", "not pulled"),
        (lambda request: ndjson(), "empty", "empty answer"),
    ],
)
def test_ollama_errors_become_plain_words(reply: Any, kind: str, words: str) -> None:
    with pytest.raises(ProviderError) as caught:
        collect(OllamaProvider(MODEL, transport=FakeOllama(reply).transport))
    assert caught.value.kind == kind and words in caught.value.message
    assert "Errno" not in caught.value.message and "Traceback" not in caught.value.message


def test_the_timeout_is_60_seconds() -> None:
    assert ollama.TIMEOUT.read == 60.0 and ollama.TIMEOUT_SECONDS == 60.0


def test_list_models_and_test_connection() -> None:
    fake = FakeOllama(lambda request: tags("tinyllama:latest", MODEL) if request.url.path == "/api/tags" else httpx.Response(
        200, json={"model": MODEL, "message": {"role": "assistant", "content": " OK "}, "done": True}
    ))
    provider = OllamaProvider(MODEL, transport=fake.transport)
    assert asyncio.run(provider.list_models()) == [MODEL, "tinyllama:latest"]
    seconds, reply = asyncio.run(provider.test_connection())
    assert seconds >= 0 and reply == "OK"
    body = fake.body()
    assert body["stream"] is False and body["options"]["num_predict"] == 8  # tiny

    for reply_fn, kind in ((NOT_RUNNING, "not_running"), (missing_model, "model_missing"), (TIMEOUT, "timeout")):
        broken = OllamaProvider(MODEL, transport=FakeOllama(reply_fn).transport)
        with pytest.raises(ProviderError) as caught:
            asyncio.run(broken.test_connection())
        assert caught.value.kind == kind
    with pytest.raises(ProviderError) as caught:
        asyncio.run(OllamaProvider(MODEL, transport=FakeOllama(NOT_RUNNING).transport).list_models())
    assert caught.value.kind == "not_running"


# ---------------------------------------------------------------- settings API


def test_default_is_demo_and_chat_works_as_before(api: TestClient) -> None:  # noqa: F811
    settings = ok(api.get("/api/ai/settings"))
    assert settings["brain"] == "demo"
    assert settings["ollama"] == {
        "model": MODEL,
        "badge": f"Ollama · {MODEL} (local)",
        "base_url": "http://127.0.0.1:11434",
        "num_ctx": 2048,
        "max_answer_tokens": 512,
        "keep_alive": "5m",
        "history_messages": 6,
        "timeout_seconds": 60,
    }
    ids = {item["id"]: item for item in settings["providers"]}
    assert set(ids) == {"demo", "ollama", "anthropic"}
    assert ids["anthropic"]["enabled"] is False and ids["ollama"]["enabled"] is True

    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "What is the capital of France?")
    assert answer_text(found) == chat.demo_answer(None, "What is the capital of France?").text  # type: ignore[arg-type]
    done = done_of(found)
    assert done["provider"] == "demo" and done["model"] is None and done["notice"] is None


def test_switching_the_brain_and_the_model(api: TestClient) -> None:  # noqa: F811
    assert turn_on(api)["brain"] == "ollama"
    assert ok(api.get("/api/health"))["demo_mode"] is False
    changed = ok(api.put("/api/ai/ollama-model", json={"model": "llama3.2:3b"}))
    assert changed["ollama"]["model"] == "llama3.2:3b" and changed["ollama"]["badge"] == "Ollama · llama3.2:3b (local)"
    assert ok(api.put("/api/ai/brain", json={"brain": "demo"}))["brain"] == "demo"
    assert ok(api.get("/api/health"))["demo_mode"] is True
    assert api.put("/api/ai/brain", json={"brain": "anthropic"}).status_code == 422  # a stub cannot be chosen
    assert api.put("/api/ai/brain", json={"brain": GONE}).status_code == 422  # removed
    for bad in ("", " ", "bad name", "a" * 200, "../etc", "-x"):
        assert api.put("/api/ai/ollama-model", json={"model": bad}).status_code == 422, bad
    with sqlite3.connect(get_settings().db_file) as connection:
        dump = "\n".join(connection.iterdump())
    assert "ai.brain_changed" in dump and "ai.model_changed" in dump


def test_model_list_from_ollama_tags(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    use(monkeypatch, FakeOllama(lambda request: tags(MODEL, "phi3:mini")))
    assert ok(api.get("/api/ai/ollama-models")) == {"models": ["phi3:mini", MODEL], "error": None}
    use(monkeypatch, FakeOllama(NOT_RUNNING))
    result = ok(api.get("/api/ai/ollama-models"))
    assert result["models"] == [] and "Ollama is not running" in result["error"]


def test_test_connection_ok_and_errors(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    fake = use(monkeypatch, FakeOllama(lambda request: httpx.Response(200, json={"message": {"content": "OK"}, "done": True})))
    result = ok(api.post("/api/ai/test"))
    assert result["ok"] is True and result["kind"] == "ok" and isinstance(result["seconds"], float)
    assert result["message"].startswith(f"Ollama answered with {MODEL} in ") and '(it said "OK")' in result["message"]
    assert len(fake.requests) == 1

    for reply, kind in ((NOT_RUNNING, "not_running"), (missing_model, "model_missing"), (TIMEOUT, "timeout")):
        use(monkeypatch, FakeOllama(reply))
        result = ok(api.post("/api/ai/test"))
        assert result["ok"] is False and result["kind"] == kind and result["seconds"] is None


# ---------------------------------------------------------------- chat with Ollama


def test_open_questions_go_to_ollama_with_the_last_6_messages(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    conversation = new_chat(api)
    turn_on(api)
    count = iter(range(100))
    use(monkeypatch, FakeOllama(lambda request: ndjson(f"answer {next(count)}")))
    for number in range(5):  # 10 messages answered by Ollama first
        say(api, conversation["id"], f"question {number}")
    fake = use(monkeypatch, FakeOllama(lambda request: ndjson("Paris is the ", "capital of France.")))
    found, _ = say(api, conversation["id"], "What is the capital of France?")
    assert answer_text(found) == "Paris is the capital of France."
    done = done_of(found)
    assert done["provider"] == "ollama" and done["model"] == MODEL and done["notice"] is None
    last = stored(api, conversation["id"])[-1]
    assert last["provider"] == "ollama" and last["model"] == MODEL and last["content"] == "Paris is the capital of France."

    messages = fake.body()["messages"]
    assert messages[0]["role"] == "system" and len(messages) == 1 + 6
    # the last 6 of 11: answer 2, question 3, answer 3, question 4, answer 4, the new question
    assert [item["role"] for item in messages[1:]] == ["assistant", "user", "assistant", "user", "assistant", "user"]
    assert messages[1] == {"role": "assistant", "content": "answer 2"}
    assert messages[2] == {"role": "user", "content": "question 3"}
    assert messages[-1] == {"role": "user", "content": "What is the capital of France?"}
    system = messages[0]["content"]
    assert "Village Assistant" in system and "I don't know" in system and "Bangla" in system
    assert "Ollama" in system and "Do not claim to be Claude" in system


def test_rule_and_demo_exchanges_stay_out_of_the_model_history(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """DEV-ROUTE-01: qwen2.5:1.5b copied a fixed rule reply instead of answering, so exchanges answered
    by rules or by the Demo fallback are not sent; the village facts carry what they changed."""
    conversation = new_chat(api)
    say(api, conversation["id"], "question in demo mode")  # Demo reply
    turn_on(api)
    fake = use(monkeypatch, FakeOllama(lambda request: ndjson("A real answer.")))
    say(api, conversation["id"], "What is a cloud?")  # Ollama
    say(api, conversation["id"], "remind me to submit NLP lab report tomorrow at 9am")  # rules → reminder task
    say(api, conversation["id"], "help")  # rules
    say(api, conversation["id"], "what tasks are open?")
    messages = fake.body()["messages"]
    assert messages[1:] == [
        {"role": "user", "content": "What is a cloud?"},
        {"role": "assistant", "content": "A real answer."},
        {"role": "user", "content": "what tasks are open?"},
    ]
    assert "remind me to submit NLP lab report tomorrow at 9am — personal reminder, open" in messages[0]["content"]  # in the facts


@pytest.mark.parametrize(
    ("reply", "words"),
    [
        (NOT_RUNNING, "Ollama is not running"),
        (missing_model, "is not pulled in Ollama"),
        (TIMEOUT, "longer than 60 seconds"),
    ],
)
def test_ollama_failure_falls_back_to_demo_for_that_reply(
    api: TestClient, monkeypatch: pytest.MonkeyPatch, reply: Any, words: str  # noqa: F811
) -> None:
    turn_on(api)
    use(monkeypatch, FakeOllama(reply))
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "Tell me a joke")
    text = answer_text(found)
    assert text.startswith("**Ollama could not answer:**") and words in text
    assert "This reply comes from Demo mode instead." in text
    assert text.endswith(chat.demo_answer(None, "Tell me a joke").text)  # type: ignore[arg-type]
    assert "Traceback" not in text and "Errno" not in text
    done = done_of(found)
    assert done["provider"] == "demo" and done["model"] is None and words in done["notice"]
    last = stored(api, conversation["id"])[-1]
    assert last["provider"] == "demo" and last["model"] is None
    assert ok(api.get("/api/ai/settings"))["brain"] == "ollama"  # one failure does not switch it off


def test_an_unexpected_provider_bug_also_falls_back(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    turn_on(api)
    use(monkeypatch, FakeOllama(_raise(RuntimeError("bug"))))
    found, _ = say(api, new_chat(api)["id"], "Tell me a joke")
    assert "Ollama could not answer" in answer_text(found) and done_of(found)["provider"] == "demo"


def test_ollama_stopping_half_way_keeps_the_text_and_says_why(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    turn_on(api)

    class HalfStream(httpx.AsyncByteStream):
        async def __aiter__(self):  # type: ignore[no-untyped-def]
            yield b'{"message": {"role": "assistant", "content": "The first half"}, "done": false}\n'
            raise httpx.ReadTimeout("slow")

    use(monkeypatch, FakeOllama(lambda request: httpx.Response(200, stream=HalfStream())))
    found, _ = say(api, new_chat(api)["id"], "A long story please")
    text = answer_text(found)
    assert text.startswith("The first half") and "Ollama stopped before the end" in text
    assert done_of(found)["provider"] == "ollama"


def test_rules_and_work_still_skip_ollama(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """With Ollama on, replies made by fixed rules are marked "rules" (badge "Rules", DEV-UI-01)."""
    turn_on(api)
    fake = use(monkeypatch, FakeOllama(lambda request: ndjson("should not be used")))
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "status")
    assert "Village status" in answer_text(found) and done_of(found)["provider"] == "rules"
    found, _ = say(api, conversation["id"], "help")
    assert "Ollama (local)" in answer_text(found) and done_of(found)["provider"] == "rules"
    assert done_of(found)["model"] is None
    found, _ = say(api, conversation["id"], "remind me to water the plants")
    assert done_of(found)["task_id"] is not None or "NOT DONE" in answer_text(found)
    assert done_of(found)["provider"] == "rules"
    found, _ = say(api, conversation["id"], "@Nobody do the dishes")
    assert "NOT DONE" in answer_text(found) and done_of(found)["provider"] == "rules"
    assert fake.requests == []
    # saved that way too, so the badge stays "Rules" when the chat is opened again
    answers = [row for row in stored(api, conversation["id"]) if row["role"] == "assistant"]
    assert [row["provider"] for row in answers] == ["rules"] * 4


def test_in_demo_mode_rule_replies_keep_the_demo_badge(api: TestClient) -> None:  # noqa: F811
    conversation = new_chat(api)
    for text in ("status", "help", "remind me to water the plants", "@Nobody do the dishes"):
        found, _ = say(api, conversation["id"], text)
        assert done_of(found)["provider"] == "demo", text
    answers = [row for row in stored(api, conversation["id"]) if row["role"] == "assistant"]
    assert {row["provider"] for row in answers} == {"demo"}


def test_an_ai_answer_keeps_the_ollama_badge_next_to_rule_replies(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    turn_on(api)
    use(monkeypatch, FakeOllama(lambda request: ndjson("Paris.")))
    conversation = new_chat(api)
    found, _ = say(api, conversation["id"], "help")
    assert done_of(found)["provider"] == "rules"
    found, _ = say(api, conversation["id"], "Capital of France?")
    assert done_of(found)["provider"] == "ollama" and done_of(found)["model"] == "qwen2.5:1.5b"


def test_every_ai_route_needs_a_session(api: TestClient) -> None:  # noqa: F811
    from tests.test_m2_org import api_routes

    ai_routes = {route for route in api_routes(api.app) if route[1].startswith("/api/ai")}
    assert ai_routes == {
        ("GET", "/api/ai/settings"),
        ("PUT", "/api/ai/brain"),
        ("PUT", "/api/ai/ollama-model"),
        ("GET", "/api/ai/ollama-models"),
        ("POST", "/api/ai/test"),
    }
    api.cookies.clear()
    for method, path in sorted(ai_routes):
        body = {"brain": "ollama"} if path.endswith("brain") else {"model": MODEL} if path.endswith("model") else None
        response = api.request(method, path, json=body)
        assert response.status_code == 401, (method, path, response.text)


def test_the_wizard_choice_ollama_turns_the_brain_on(client: TestClient) -> None:
    from tests.test_part_b_auth import do_setup

    response = do_setup(client, ai_mode="ollama", ollama_url="http://127.0.0.1:11434")
    assert response.status_code == 201, response.text
    assert ok(client.get("/api/ai/settings"))["brain"] == "ollama"


# ---------------------------------------------------------------- doctor


def test_doctor_check(migrated: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert aicheck.check()[0] == "INFO"  # Demo: Ollama is not checked
    with sqlite3.connect(get_settings().db_file) as connection:
        connection.execute("INSERT INTO app_meta (key, value, updated_at) VALUES ('chat_provider', 'ollama', CURRENT_TIMESTAMP)")
    monkeypatch.setattr(aicheck, "_tags", lambda: None)
    status, message = aicheck.check()
    assert status == "WARN" and "nothing answers" in message
    monkeypatch.setattr(aicheck, "_tags", lambda: ["phi3:mini"])
    status, message = aicheck.check()
    assert status == "WARN" and f"ollama pull {MODEL}" in message
    monkeypatch.setattr(aicheck, "_tags", lambda: [MODEL])
    assert aicheck.check() == ("PASS", f"ai: Ollama reachable on http://127.0.0.1:11434, model {MODEL} present")


# ---------------------------------------------------------------- the removed provider


def test_no_code_or_route_of_the_removed_provider_is_left(api: TestClient) -> None:  # noqa: F811
    from tests.test_m2_org import api_routes

    assert not any(GONE in path for _, path in api_routes(api.app))
    assert not hasattr(get_settings(), f"{GONE}_api_key") and not hasattr(get_settings(), f"{GONE}_model")
    for folder in (ROOT / "backend" / "app", ROOT / "frontend" / "src"):
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".ts", ".tsx"}:
                assert GONE not in path.read_text(encoding="utf-8").lower(), path
