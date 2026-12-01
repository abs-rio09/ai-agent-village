"""DEV-WORK-01: agents do real work with Ollama (mocked HTTP here; the real model is checked on a
scratch server, see PROGRESS.md). DONE / PARTLY DONE / NOT DONE are written by the system."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai import work
from app.providers import AgentContext, TaskContext
from app.task_runner import drain
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import make_agent
from tests.test_m3_tasks import detail, send
from tests.test_m4_approvals import support_agent
from tests.test_m6_chat import new_chat, say
from tests.test_m7_ai import MODEL, NOT_RUNNING, TIMEOUT, FakeOllama, done_of, turn_on, use


def answers(text: str, done_reason: str = "stop") -> FakeOllama:
    """Ollama whose non-streamed answer (the work call) is `text`."""

    def reply(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"model": MODEL, "message": {"role": "assistant", "content": text}, "done": True, "done_reason": done_reason}
        )

    return FakeOllama(reply)


def direct(api: TestClient, agent: dict[str, Any], text: str) -> dict[str, Any]:  # noqa: F811
    """"@Agent text" in a chat → a direct task for that agent; run the queue; its detail."""
    found, _ = say(api, new_chat(api)["id"], f"@{agent['display_name']} {text}")
    drain()
    return detail(api, done_of(found)["task_id"])


@pytest.fixture
def mina(api: TestClient) -> dict[str, Any]:  # noqa: F811
    return make_agent(api, name="Mina")


def test_role_prompt_names_the_agent_its_rules_and_the_status_line() -> None:
    prompt = work.role_prompt(AgentContext(display_name="Mina", role="Study Assistant", location="Study › Ward 1", system_instructions="Be  brief."))
    assert "You are Mina, the Study Assistant in Study › Ward 1" in prompt
    assert "Be brief." in prompt and "NO tools" in prompt and "STATUS: DONE" in prompt


def test_the_request_is_cut_to_fit_num_ctx() -> None:
    message = work.task_message(TaskContext(title="plan", description="x" * 10_000))
    assert len(message) <= work.REQUEST_CHARS + len("Task: ")


def test_body_keeps_the_light_limits() -> None:
    body = work.OllamaWorker(MODEL).body(AgentContext(display_name="A", role="B"), TaskContext(title="t"))
    assert body["options"] == {"num_ctx": 2048, "num_predict": 700} and body["stream"] is False
    assert work.TIMEOUT_SECONDS == 120


@pytest.mark.parametrize(
    ("text", "claim", "reason"),
    [
        ("Plan\nSTATUS: DONE", "DONE", ""),
        ("Plan\n**STATUS: PARTLY DONE: no dates given**", "PARTLY DONE", "no dates given"),
        ("Sorry\nStatus: not done — I need the exam date.", "NOT DONE", "I need the exam date"),
        ("Plan without a status line", None, ""),
        # DEV-QA-02: a small model may put the line first, or write several
        ("**STATUS: PARTLY DONE**\n\n# Notes\n- one", "PARTLY DONE", ""),
        ("STATUS: PARTLY DONE: no date\n\nSTATUS: NOT DONE: no subjects\n\n# Plan", "NOT DONE", "no date; no subjects"),
    ],
)
def test_split_status(text: str, claim: str | None, reason: str) -> None:
    body, found, why = work.split_status(text)
    assert (found, why) == (claim, reason) and "STATUS:" not in body.upper()


def test_done_result_is_saved_with_the_system_report(api: TestClient, monkeypatch: pytest.MonkeyPatch, mina: dict[str, Any]) -> None:  # noqa: F811
    turn_on(api)
    fake = use(monkeypatch, answers("## Week plan\n- Mon: maths\nSTATUS: DONE"))
    task = direct(api, mina, "make a week plan for maths")
    assert task["status"] == "SUCCEEDED"
    assert task["output"].startswith("## Week plan") and "**DONE** — Mina (local model qwen2.5:1.5b)" in task["output"]
    assert "STATUS:" not in task["output"]
    sent = fake.body()
    assert sent["messages"][0]["role"] == "system" and "You are Mina" in sent["messages"][0]["content"]
    assert sent["messages"][1]["content"] == "Task: make a week plan for maths"


def test_not_done_with_a_real_result_is_partly_done(api: TestClient, monkeypatch: pytest.MonkeyPatch, mina: dict[str, Any]) -> None:  # noqa: F811
    turn_on(api)
    plan = "## Week plan\n" + "- Monday: revise chapter one and do the practice questions\n" * 6
    use(monkeypatch, answers(f"STATUS: NOT DONE: no exam subjects given\n\n{plan}"))
    task = direct(api, mina, "make a week plan for my exams")
    assert task["status"] == "SUCCEEDED"
    assert task["output"].startswith("## Week plan") and "STATUS" not in task["output"]
    assert "**PARTLY DONE**" in task["output"] and "no exam subjects given" in task["output"]


def test_cut_answer_is_partly_done(api: TestClient, monkeypatch: pytest.MonkeyPatch, mina: dict[str, Any]) -> None:  # noqa: F811
    turn_on(api)
    use(monkeypatch, answers("A long plan that stops in the mid", done_reason="length"))
    task = direct(api, mina, "make a long plan")
    assert task["status"] == "SUCCEEDED" and "**PARTLY DONE**" in task["output"] and "length limit" in task["output"]


def test_model_says_not_done_fails_with_its_reason(api: TestClient, monkeypatch: pytest.MonkeyPatch, mina: dict[str, Any]) -> None:  # noqa: F811
    turn_on(api)
    use(monkeypatch, answers("I cannot.\nSTATUS: NOT DONE: I need the exam date"))
    task = direct(api, mina, "make my exam plan")
    assert task["status"] == "FAILED"
    assert task["error"] == "NOT DONE — Mina could not do it: I need the exam date."


@pytest.mark.parametrize(("fake", "words"), [(NOT_RUNNING, "not running"), (TIMEOUT, "120 seconds")])
def test_ollama_failure_is_not_done_with_a_plain_reason(api: TestClient, monkeypatch: pytest.MonkeyPatch, mina: dict[str, Any], fake: Any, words: str) -> None:  # noqa: F811
    turn_on(api)
    use(monkeypatch, FakeOllama(fake))
    task = direct(api, mina, "make a plan")
    assert task["status"] == "FAILED" and task["error"].startswith("NOT DONE — ") and words in task["error"]


def test_sensitive_send_still_needs_approval_and_carries_the_draft(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    sumi = support_agent(api)
    turn_on(api)
    use(monkeypatch, answers("Dear customer, your order is ready.\nSTATUS: DONE"))
    task = direct(api, sumi, "send message to customer about the order")
    assert task["status"] == "WAITING_APPROVAL"  # nothing is sent without the Chairman
    approval = ok(api.get(f"/api/approvals/{task['pending_approval_id']}"))
    assert approval["status"] == "PENDING" and "Dear customer, your order is ready." in json.dumps(approval)
    assert "**DONE**" not in json.dumps(approval)  # the draft only, not the system's report


def test_demo_mode_is_unchanged(api: TestClient, mina: dict[str, Any]) -> None:  # noqa: F811
    task = direct(api, mina, "make a plan")
    assert task["status"] == "SUCCEEDED" and task["output"].startswith("[Demo]")


def test_routed_request_report_names_the_model_not_demo(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    turn_on(api)

    def reply(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        system = body["messages"][0]["content"] if body["messages"][0]["role"] == "system" else ""
        content = "A plan.\nSTATUS: DONE" if "You are Mina" in system else "Mina"
        return httpx.Response(200, json={"model": MODEL, "message": {"role": "assistant", "content": content}, "done": True})

    use(monkeypatch, FakeOllama(reply))
    task = send(api, "hello there, plan my week")
    drain()
    done = detail(api, task["id"])
    assert done["status"] == "SUCCEEDED"
    assert done["output"].startswith("Central Manager report") and "local model (qwen2.5:1.5b)" in done["output"]
    assert "No AI model was used" not in done["output"]
