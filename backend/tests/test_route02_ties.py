"""DEV-ROUTE-02: a keyword tie (e.g. "shop report": Study has "report", Business has "shop") is
never decided by list order. With Ollama on, the AI picks among the tied Upazilas only; without
it, the chat asks the owner which one and creates nothing."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app import central_manager as cm
from app.task_runner import drain
from tests.test_m2_org import api, make_upazila, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_tasks import STANDARD, agent_in, detail, send
from tests.test_m6_chat import answer_text, new_chat, say
from tests.test_m7_ai import MODEL, FakeOllama, done_of, ndjson, turn_on, use

TIE = "make the monthly shop report"


def village(api: TestClient) -> dict[str, Any]:  # noqa: F811
    study = make_upazila(api, "Study Upazila", template_key="study")
    business = make_upazila(api, "Business Upazila", template_key="business")
    personal = make_upazila(api, "Personal Upazila", template_key="personal")
    return {
        "mina": agent_in(api, study, "study_assistant", "Mina"),
        "rahim": agent_in(api, business, "study_assistant", "Rahim"),
        "lily": agent_in(api, personal, "study_assistant", "Lily"),
    }


def picks(name: str) -> FakeOllama:
    def reply(request: httpx.Request) -> httpx.Response:
        if json.loads(request.content).get("stream") is False:
            return httpx.Response(200, json={"model": MODEL, "message": {"role": "assistant", "content": name}, "done": True})
        return ndjson("An answer.")

    return FakeOllama(reply)


def test_classify_reports_a_tie_and_route_refuses_it() -> None:
    found = cm.classify("exam project", STANDARD)
    assert [(upazila.template_key, matched) for upazila, matched in found.tied] == [("study", ("exam",)), ("project", ("project",))]
    assert cm.classify("exam and homework for my project", STANDARD).tied == ()  # 2 : 1 is not a tie
    assert cm.classify("help me prepare for my exam", STANDARD).tied == ()


def test_a_tie_in_demo_mode_asks_which_one_and_creates_nothing(api: TestClient) -> None:  # noqa: F811
    village(api)
    before = len(ok(api.get("/api/tasks")))
    found, _ = say(api, new_chat(api)["id"], TIE)
    reply = answer_text(found)
    assert "NOT DONE" in reply and "do not pick one by list order" in reply
    assert "'Study Upazila' (report)" in reply and "'Business Upazila' (shop)" in reply
    assert "`@Mina` (Study Upazila)" in reply and "`@Rahim` (Business Upazila)" in reply
    assert done_of(found)["task_id"] is None and len(ok(api.get("/api/tasks"))) == before
    # naming one of them settles it: a clear keyword majority is routed as before
    found, _ = say(api, new_chat(api)["id"], "@Rahim make the monthly shop report")
    assert detail(api, done_of(found)["task_id"])["assigned_agent"]["display_name"] == "Rahim"


def test_with_ollama_the_ai_picks_among_the_tied_upazilas_only(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    village(api)
    turn_on(api)
    fake = use(monkeypatch, picks("Rahim"))
    found, _ = say(api, new_chat(api)["id"], TIE)
    reply = answer_text(found)
    assert "**Rahim**" in reply and "because the keywords matched 'Study Upazila' (report) and 'Business Upazila' (shop) equally" in reply
    prompt = json.loads(fake.requests[0].content)["messages"][0]["content"]
    assert "- Mina (" in prompt and "- Rahim (" in prompt and "Lily" not in prompt  # only the tied Upazilas
    drain()
    task = detail(api, done_of(found)["task_id"])
    assert task["children"][0]["assigned_agent"]["display_name"] == "Rahim"


def test_an_ai_answer_outside_the_tie_is_not_taken(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    village(api)
    turn_on(api)
    use(monkeypatch, picks("Lily"))  # Lily is in Personal, not one of the tied Upazilas
    found, _ = say(api, new_chat(api)["id"], TIE)
    reply = answer_text(found)
    assert "NOT DONE" in reply and "The AI could not choose either" in reply
    assert done_of(found)["task_id"] is None


def test_a_tie_sent_from_the_task_center_is_held_with_the_reason(api: TestClient) -> None:  # noqa: F811
    village(api)
    task = send(api, TIE)
    drain()
    held = detail(api, task["id"])
    assert (held["kind"], held["status"]) == ("general", "ASSIGNED")  # kept open, not given by list order
    assert held["children"] == []
    assert "did not pick one by list order" in (held["output"] or "")
