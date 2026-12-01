"""DEV-ROUTE-01: work requests never fail only because no routing keyword matched."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app import central_manager as manager_rules
from app.ai.context import village_facts
from app.db import get_session_factory
from app.task_runner import drain, run_once
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import make_agent
from tests.test_m3_tasks import detail, send
from tests.test_m6_chat import answer_text, new_chat, say
from tests.test_m7_ai import MODEL, FakeOllama, done_of, ndjson, turn_on, use

NLP = "remind me to submit NLP lab report tomorrow at 9am"  # a clear time (DEV-TASK-01)


def tasks(api: TestClient) -> list[dict[str, Any]]:  # noqa: F811
    return ok(api.get("/api/tasks?top_level=true"))


def manager_id(api: TestClient) -> int:  # noqa: F811
    return next(agent for agent in ok(api.get("/api/agents")) if agent["is_central_manager"])["id"]


def picks(name: str) -> FakeOllama:
    """Ollama that answers the routing question with `name` and a chat question with a sentence."""

    def reply(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if body.get("stream") is False:  # the AI pick (and Test connection): one JSON answer
            return httpx.Response(200, json={"model": MODEL, "message": {"role": "assistant", "content": name}, "done": True})
        return ndjson("An answer.")

    return FakeOllama(reply)


# ---------------------------------------------------------------- remind me


@pytest.mark.parametrize("text", [NLP, "Please remind me to call mum", "can you remind me about the meeting"])
def test_remind_me_always_creates_a_reminder_kept_by_the_central_manager(api: TestClient, text: str) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], text)  # no agent, no matching Upazila needed
    reply = answer_text(found)
    assert "personal reminder" in reply and "Central Manager" in reply and "NOT DONE" not in reply
    # honest about what a reminder does (DEV-TASK-02: an alert only when a time was given)
    if text == NLP:
        assert "At the due time I post a ⏰ reminder in this chat" in reply
    else:
        assert "No time was given, so there is no alert at a set time" in reply
    task = detail(api, done_of(found)["task_id"])
    assert (task["kind"], task["status"], task["assigned_agent"]["id"]) == ("reminder", "ASSIGNED", manager_id(api))
    assert task["title"] == text.strip() and task["error"] is None

    assert run_once() is False and drain() == 0  # held: the worker never runs it …
    assert detail(api, task["id"])["status"] == "ASSIGNED"  # … and it is not failed
    ok(api.post(f"/api/tasks/{task['id']}/cancel"))  # the Chairman can close it
    assert detail(api, task["id"])["status"] == "CANCELLED"


# ---------------------------------------------------------------- keywords


@pytest.mark.parametrize("word", ["lab", "report", "assignment", "homework", "class", "course", "nlp", "quiz", "presentation"])
def test_study_words_route_to_the_study_upazila(word: str) -> None:
    upazila = manager_rules.UpazilaInfo(id=1, name="Study Upazila", template_key="study", sort_order=0)
    found = manager_rules.classify(f"prepare the {word} for monday", [upazila])
    assert found.upazila == upazila and word in found.matched


def test_keyword_hit_is_routed_and_says_so(api: TestClient) -> None:  # noqa: F811
    mina = make_agent(api, name="Mina")
    found, _ = say(api, new_chat(api)["id"], "make an outline for my NLP lab report")
    reply = answer_text(found)
    assert "goes to **Mina**" in reply and "routed by keyword (" in reply and "nlp" in reply
    task = detail(api, done_of(found)["task_id"])
    assert task["kind"] == "request" and "routing" not in json.dumps(task.get("input", {}))
    drain()
    done = detail(api, task["id"])
    assert done["status"] == "SUCCEEDED" and done["children"][0]["assigned_agent"]["id"] == mina["id"]


# ---------------------------------------------------------------- AI pick


def test_ai_pick_valid_name_is_used_and_kept_for_the_worker(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    mina = make_agent(api, name="Mina")
    turn_on(api)
    fake = use(monkeypatch, picks('"mina".'))  # quotes, case and a full stop are forgiven
    found, _ = say(api, new_chat(api)["id"], "make a packing list for my trip")
    reply = answer_text(found)
    assert "goes to **Mina**" in reply and f"picked by AI (Ollama · {MODEL}), because no keyword matched" in reply
    question = fake.body(0)
    assert question["stream"] is False and question["options"]["num_predict"] == 16
    prompt = question["messages"][0]["content"]
    assert "- Mina (Study Assistant, Study Upazila)" in prompt and "Central Manager" not in prompt
    assert "packing list" in prompt and "exact name" in prompt

    asked = len(fake.requests)
    drain()  # the worker uses the stored pick: it does not ask again, and does not fall back
    later = [fake.body(index) for index in range(asked, len(fake.requests))]
    # DEV-WORK-01: the only new call is Mina's own work (her role prompt), never a routing question
    assert [body["options"]["num_predict"] for body in later] == [700]
    assert "You are Mina" in later[0]["messages"][0]["content"]
    task = detail(api, done_of(found)["task_id"])
    assert task["status"] == "SUCCEEDED" and task["children"][0]["assigned_agent"]["id"] == mina["id"]
    routing = task["messages"][0]["payload"]["routing"]
    assert routing["method"] == f"picked by AI (Ollama · {MODEL})"


@pytest.mark.parametrize(
    "answer",
    ["Bob", "Mina or Rafi", "NONE", "", "I think the best agent is Mina because she studies."],
)
def test_ai_pick_invalid_answer_falls_back_to_a_general_task(api: TestClient, monkeypatch: pytest.MonkeyPatch, answer: str) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    turn_on(api)
    use(monkeypatch, picks(answer))
    found, _ = say(api, new_chat(api)["id"], "make a packing list for my trip")
    reply = answer_text(found)
    assert "general task, kept by the Central Manager" in reply
    assert "The AI could not pick an agent either (the model did not name exactly one agent from the list)." in reply
    task = detail(api, done_of(found)["task_id"])
    assert (task["kind"], task["status"], task["assigned_agent"]["id"]) == ("general", "ASSIGNED", manager_id(api))


def test_ai_pick_when_ollama_is_down_falls_back_too(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    turn_on(api)

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    use(monkeypatch, FakeOllama(down))
    found, _ = say(api, new_chat(api)["id"], "make a packing list for my trip")
    assert "The AI could not pick an agent either (Ollama did not answer)." in answer_text(found)
    assert detail(api, done_of(found)["task_id"])["kind"] == "general"


def test_shared_names_never_count_as_a_pick() -> None:
    class A:  # only display_name is read; rows are (agent, template, office, ward, union, upazila)
        def __init__(self, name: str) -> None:
            self.display_name = name

    rows = [(A("Mina"), None, None, None, None, None), (A("mina"), None, None, None, None, None), (A("Rafi"), None, None, None, None, None)]
    assert manager_rules.parse_ai_pick("Mina", rows) is None  # two agents answer to that name
    assert manager_rules.parse_ai_pick("@Rafi\nbecause …", rows) is rows[2]  # first line, @ ignored
    assert manager_rules.parse_ai_pick("**Rafi**", rows) is rows[2]


# ---------------------------------------------------------------- fallback without Ollama


def test_demo_mode_no_keyword_is_a_general_task_not_a_failure(api: TestClient) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    found, _ = say(api, new_chat(api)["id"], "make me a coffee")
    reply = answer_text(found)
    assert "general task, kept by the Central Manager" in reply and "no routing keyword matched" in reply
    assert "AI could not pick" not in reply  # Demo mode: no AI was asked
    task = detail(api, done_of(found)["task_id"])
    assert task["output"].startswith("General task, kept by the Central Manager")
    drain()
    assert detail(api, task["id"])["status"] == "ASSIGNED"  # never FAILED for "no keyword"


def test_task_center_request_without_keyword_is_held_by_the_worker(api: TestClient) -> None:  # noqa: F811
    make_agent(api, name="Mina")
    task = send(api, "hello there")  # the Task Center path: routed by the worker
    drain()
    held = detail(api, task["id"])
    assert (held["status"], held["kind"], held["error"]) == ("ASSIGNED", "general", None)
    assert "could not tell which Upazila" in held["output"]


def test_task_center_request_gets_an_ai_pick_in_the_worker(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    mina = make_agent(api, name="Mina")
    turn_on(api)
    use(monkeypatch, picks("Mina"))
    task = send(api, "hello there")
    drain()
    done = detail(api, task["id"])
    assert done["status"] == "SUCCEEDED" and done["children"][0]["assigned_agent"]["id"] == mina["id"]


# ---------------------------------------------------------------- facts


def test_facts_name_held_tasks_and_say_none_explicitly(api: TestClient) -> None:  # noqa: F811
    with get_session_factory()() as db:
        empty = village_facts(db)
    assert "Open tasks: none." in empty and "Pending approvals: 0." in empty

    found, _ = say(api, new_chat(api)["id"], NLP)
    with get_session_factory()() as db:
        text = village_facts(db)
    task_id = done_of(found)["task_id"]
    assert f"- #{task_id} {NLP} — personal reminder, open, agent: Central Manager, priority normal" in text
    assert "Open tasks (1):" in text
