"""DEV-PERF-01: the Ollama model is loaded in the background when the brain is switched on and at
village start; the time to the first word of every answer is logged."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai import brain
from app.config import get_settings
from app.db import get_session_factory
from tests.conftest import BASE_URL
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import new_chat, say
from tests.test_m7_ai import FakeOllama, done_of, ndjson, turn_on, use


def warm_ollama() -> FakeOllama:
    def reply(request: httpx.Request) -> httpx.Response:
        if json.loads(request.content).get("stream") is False:  # the warm-up: one JSON answer
            return httpx.Response(200, json={"model": "qwen2.5:1.5b", "message": {"role": "assistant", "content": "O"}, "done": True})
        return ndjson("Hello ", "there.")

    return FakeOllama(reply)


@pytest.fixture
def warmup_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VILLAGE_MODEL_WARMUP", "1")
    get_settings.cache_clear()


def generate_calls(fake: FakeOllama) -> list[dict[str, Any]]:
    """The warm-up requests: a chat with the system prompt only, one answer token."""
    bodies = [json.loads(request.content) for request in fake.requests if request.url.path == "/api/chat"]
    return [body for body in bodies if body.get("stream") is False]


def wait_for(condition: Any, seconds: float = 5.0) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.02)
    raise AssertionError("timed out")


def test_switching_the_brain_on_loads_the_model_in_the_background(api: TestClient, warmup_on: None, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    fake = use(monkeypatch, warm_ollama())
    turn_on(api)
    wait_for(lambda: generate_calls(fake))
    [warm] = generate_calls(fake)
    assert warm["model"] == "qwen2.5:1.5b" and warm["keep_alive"] == "5m"
    # the chat's own num_ctx (another value would reload the model) and one answer token
    assert warm["options"] == {"num_ctx": 2048, "num_predict": 1}
    [system] = warm["messages"]
    assert system["role"] == "system" and "Village Assistant" in system["content"] and "Village facts" in system["content"]
    ok(api.put("/api/ai/brain", json={"brain": "demo"}))  # switching off loads nothing
    ok(api.put("/api/ai/ollama-model", json={"model": "llama3.2:1b"}))  # Demo is the brain: no load
    time.sleep(0.1)
    assert len(generate_calls(fake)) == 1


def test_a_new_model_is_loaded_when_ollama_is_the_brain(api: TestClient, warmup_on: None, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    fake = use(monkeypatch, warm_ollama())
    turn_on(api)
    wait_for(lambda: len(generate_calls(fake)) == 1)
    ok(api.put("/api/ai/ollama-model", json={"model": "llama3.2:1b"}))
    wait_for(lambda: len(generate_calls(fake)) == 2)
    assert generate_calls(fake)[-1]["model"] == "llama3.2:1b"


def test_the_village_start_loads_the_chosen_model(api: TestClient, warmup_on: None, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    with get_session_factory()() as db:
        brain.set_choice(db, "ollama")
        db.commit()
    fake = use(monkeypatch, warm_ollama())
    from app.main import create_app

    with TestClient(create_app(), base_url=BASE_URL):
        wait_for(lambda: generate_calls(fake))
    assert generate_calls(fake)[0]["keep_alive"] == "5m"


def test_no_warm_up_at_start_when_demo_is_the_brain(api: TestClient, warmup_on: None, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    fake = use(monkeypatch, warm_ollama())
    from app.main import create_app

    with TestClient(create_app(), base_url=BASE_URL):
        time.sleep(0.1)
    assert generate_calls(fake) == []


def test_a_failed_warm_up_is_logged_and_harmless(api: TestClient, warmup_on: None, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    use(monkeypatch, FakeOllama(down))
    with caplog.at_level(logging.WARNING, logger="village.ai"), get_session_factory()() as db:
        thread = brain.warm_up_in_background(db, "qwen2.5:1.5b")
        assert thread is not None
        thread.join(5)
    assert "ollama warm-up of qwen2.5:1.5b failed: Ollama is not running" in caplog.text


def test_switched_off_means_no_thread(migrated: Any) -> None:
    with get_session_factory()() as db:
        assert brain.warm_up_in_background(db, "qwen2.5:1.5b") is None  # VILLAGE_MODEL_WARMUP=0 (conftest)


def test_the_warm_up_prompt_is_the_chat_prompt(api: TestClient, warmup_on: None, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    """The same system prompt as the next chat answer, so Ollama can reuse its cached prefix."""
    fake = use(monkeypatch, warm_ollama())
    turn_on(api)
    wait_for(lambda: generate_calls(fake))
    say(api, new_chat(api)["id"], "Why is the sky blue?")
    chat_body = next(json.loads(r.content) for r in fake.requests if json.loads(r.content).get("stream") is True)
    assert chat_body["messages"][0] == generate_calls(fake)[0]["messages"][0]
    assert chat_body["options"]["num_ctx"] == generate_calls(fake)[0]["options"]["num_ctx"]


def test_the_time_to_the_first_word_is_logged(api: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:  # noqa: F811
    use(monkeypatch, warm_ollama())
    turn_on(api)
    with caplog.at_level(logging.INFO, logger="village.chat"):
        found, _ = say(api, new_chat(api)["id"], "Why is the sky blue?")
    assert done_of(found)["provider"] == "ollama"
    assert "chat: qwen2.5:1.5b first word after " in caplog.text
    assert "answered in " in caplog.text and "(first word " in caplog.text
