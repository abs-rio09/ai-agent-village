"""DEV-CHAT-01: a long chat never pushes the persona and the village facts out of the small
model's context (num_ctx 2048): the oldest messages go first; the system prompt is never cut."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.ai.context import CUT_MARK, MESSAGE_OVERHEAD, estimate_tokens, fit_history, history_budget
from app.ai.ollama import NUM_CTX, NUM_PREDICT
from app.ai.persona import PERSONA
from app.ai.providers import ChatTurn
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import new_chat, say
from tests.test_m7_ai import FakeOllama, done_of, ndjson, turn_on, use

SYSTEM = PERSONA + "\nVillage facts (…):\n" + "- #1 a task line that is reasonably long, agent: Mina\n" * 30


def total_tokens(system: str, history: tuple[ChatTurn, ...]) -> int:
    return estimate_tokens(system) + sum(estimate_tokens(turn.content) + MESSAGE_OVERHEAD for turn in history) + MESSAGE_OVERHEAD


def long_chat(pairs: int, words: int = 120) -> list[ChatTurn]:
    turns: list[ChatTurn] = []
    for number in range(pairs):
        turns.append(ChatTurn("user", f"question {number}: " + "tell me more about the study plan " * (words // 6)))
        turns.append(ChatTurn("assistant", f"answer {number}: " + "here is a long and careful answer " * (words // 6)))
    return turns


def test_short_chats_are_sent_whole() -> None:
    history = (ChatTurn("user", "hi"), ChatTurn("assistant", "Hello!"), ChatTurn("user", "what tasks are open?"))
    fitted = fit_history(SYSTEM, history, NUM_CTX, NUM_PREDICT)
    assert fitted.history == history and fitted.dropped == 0 and not fitted.cut


def test_a_long_chat_drops_the_oldest_messages_first_and_fits() -> None:
    history = tuple(long_chat(6)) + (ChatTurn("user", "and what is due tomorrow?"),)
    fitted = fit_history(SYSTEM, history, NUM_CTX, NUM_PREDICT)
    assert fitted.dropped > 0 and not fitted.cut
    assert fitted.history == history[-len(fitted.history) :]  # the newest ones, in order
    assert fitted.history[-1].content == "and what is due tomorrow?"  # the question is always kept
    assert total_tokens(SYSTEM, fitted.history) + NUM_PREDICT <= NUM_CTX


def test_a_too_long_question_is_cut_in_the_middle_but_never_the_system_prompt() -> None:
    question = "START " + "lorem ipsum dolor sit amet " * 600 + " what is the summary? END"
    history = (ChatTurn("user", "hi"), ChatTurn("assistant", "Hello!"), ChatTurn("user", question))
    fitted = fit_history(SYSTEM, history, NUM_CTX, NUM_PREDICT)
    assert fitted.cut and fitted.dropped == 2 and len(fitted.history) == 1
    sent = fitted.history[0].content
    assert sent.startswith("START ") and sent.endswith("END") and CUT_MARK in sent
    assert total_tokens(SYSTEM, fitted.history) + NUM_PREDICT <= NUM_CTX


@pytest.mark.parametrize("text", ["আমার পরীক্ষার পড়ার পরিকল্পনা " * 200, "x" * 9000])
def test_bangla_and_odd_text_fit_too(text: str) -> None:
    fitted = fit_history(SYSTEM, (ChatTurn("user", text),), NUM_CTX, NUM_PREDICT)
    assert fitted.cut and total_tokens(SYSTEM, fitted.history) + NUM_PREDICT <= NUM_CTX


def test_the_budget_leaves_room_for_the_answer() -> None:
    assert history_budget(SYSTEM, NUM_CTX, NUM_PREDICT) == NUM_CTX - NUM_PREDICT - estimate_tokens(SYSTEM) - MESSAGE_OVERHEAD - 64


def test_a_long_real_chat_sends_the_whole_system_prompt_to_ollama(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    fake = use(monkeypatch, FakeOllama(lambda request: ndjson("A long answer " * 120)))
    turn_on(api)
    chat_id = new_chat(api)["id"]
    for number in range(8):
        found, _ = say(api, chat_id, f"question {number}: " + "please explain the plan in detail " * 40)
        assert done_of(found)["provider"] == "ollama"
    body = fake.body()
    messages = body["messages"]
    system = messages[0]
    assert system["role"] == "system" and system["content"].startswith(PERSONA[:60]) and "Village facts" in system["content"]
    assert messages[-1]["content"].startswith("question 7:")  # the newest question
    sent = estimate_tokens(system["content"]) + sum(estimate_tokens(m["content"]) + MESSAGE_OVERHEAD for m in messages[1:])
    assert sent + body["options"]["num_predict"] <= body["options"]["num_ctx"] == NUM_CTX
    assert len(messages) - 1 < 6  # fewer than the 6-message window: long messages were dropped
    assert ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))  # nothing was deleted from the chat itself
    assert len(ok(api.get(f"/api/chat/conversations/{chat_id}/messages"))) == 16
