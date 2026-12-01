"""DEV-M7-C: the read-only "Village facts" block the Ollama chat brain gets."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from itertools import takewhile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import chat
from app.ai import persona
from app.ai.context import BUDGET_TOKENS, MAX_AGENTS, MAX_TASKS, estimate_tokens, village_facts
from app.config import env_file_path, get_settings
from app.db import get_session_factory
from app.models import Agent, Approval, AuditLog, Schedule, Task
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m3_agents import make_agent
from tests.test_m4_memory_schedules import new_schedule
from tests.test_m6_chat import new_chat, say
from tests.test_part_b_auth import PASSWORD
from tests.test_m7_ai import FakeOllama, done_of, ndjson, turn_on, use

NOW = datetime(2026, 11, 30, 6, 0)  # 12:00 in Asia/Dhaka


def facts() -> str:
    with get_session_factory()() as db:
        return village_facts(db, now=NOW)


def test_empty_village(migrated: Path) -> None:
    text = facts()
    assert text.startswith("Village facts (read from the village database just now, Mon 30 Nov 2026 12:00 Asia/Dhaka; read-only):")
    assert "Open tasks: none." in text  # explicit, so the model can say "There are no open tasks."
    assert "Pending approvals: 0." in text
    assert "Due times are in Asia/Dhaka; a task without “due” has no due date." in text
    assert "Agents (1):\n- Central Manager — Village Manager" in text  # created by the migrations
    assert "Next scheduled runs (times in Asia/Dhaka): none." in text


def test_contents(api: TestClient) -> None:  # noqa: F811
    mina = make_agent(api, name="Mina")
    ok(api.get("/api/schedules"))  # creates the built-in schedules, as the running scheduler does
    new_schedule(api, mina["id"], "Plan tomorrow", trigger_type="daily", daily_time="20:30")
    first = ok(api.post("/api/tasks", json={"title": "help me prepare for my exam", "priority": "high"}), 201)
    second = ok(api.post("/api/tasks", json={"title": "water the plants"}), 201)
    with get_session_factory()() as db:
        task = db.get(Task, second["id"])
        assert task is not None
        task.status, task.assigned_agent_id = "RUNNING", mina["id"]
        db.add(Approval(agent_id=mina["id"], task_id=first["id"], tool_key="message.send", action="send", status="PENDING"))
        db.add(Task(title="done already", created_by="chairman", status="SUCCEEDED"))
        db.add(Task(title="the health check", created_by="system", kind="health_check", status="QUEUED"))
        paused = Agent(display_name="Rafi", role="Gardener", lifecycle="paused")
        gone = Agent(display_name="Old Bot", role="Retired", lifecycle="disabled")
        db.add_all([paused, gone])
        health = db.execute(select(Schedule).where(Schedule.builtin_key == "health_check")).scalar_one()
        health.anchor_at = NOW - timedelta(minutes=1)  # interval runs are anchor + k × 10 minutes
        db.commit()

    text = facts()
    assert "Open tasks (2):" in text
    assert f"- #{second['id']} water the plants — running, agent: Mina, priority normal" in text
    assert f"- #{first['id']} help me prepare for my exam — queued, agent: not assigned yet, priority high" in text
    assert text.index("water the plants") < text.index("help me prepare")  # newest first
    assert "done already" not in text and "the health check" not in text  # finished / built-in work
    assert "Pending approvals: 1." in text
    assert "- Mina — Study Assistant" in text and "- Rafi — Gardener (paused)" in text
    assert "Old Bot" not in text  # disabled agents are left out
    after = text.split("Next scheduled runs (times in Asia/Dhaka) (3):\n", 1)[1].splitlines()
    schedules = list(takewhile(lambda line: line.startswith("- "), after))
    assert after[len(schedules)] == "The owner's personal memories (newest first): none."  # DEV-M9-B
    assert schedules == [  # soonest first, from 12:00 Dhaka
        "- Agent health check — next Mon 30 Nov 12:09 (every 10 minutes)",
        "- Plan tomorrow — next Mon 30 Nov 20:30 (every day at 20:30), agent: Mina",
        "- Daily report — next Mon 30 Nov 21:00 (every day at 21:00)",
    ]


def test_size_cap_with_a_big_village(migrated: Path) -> None:
    long_bangla = "আমার পরীক্ষার জন্য প্রস্তুতি নিতে সাহায্য করো " * 6
    with get_session_factory()() as db:
        db.add_all(Agent(display_name=f"Agent number {n} with a long name", role="A role " * 10) for n in range(40))
        db.add_all(Task(title=f"{n} {long_bangla}", created_by="chairman") for n in range(40))
        db.commit()
    text = facts()
    assert estimate_tokens(text) <= BUDGET_TOKENS
    assert "Open tasks (40):" in text and "- … and" in text  # it says that more exist
    shown_tasks = text.split("Open tasks (40):\n", 1)[1].split("\n- …", 1)[0].count("\n- #") + 1
    assert 1 <= shown_tasks <= MAX_TASKS
    assert text.count("- Agent number") <= MAX_AGENTS
    assert all(len(line) < 200 for line in text.splitlines())  # long names are cut
    # the cap holds for any budget, down to the bare headings
    with get_session_factory()() as db:
        assert estimate_tokens(village_facts(db, now=NOW, budget=150)) <= 150


def test_token_estimate_is_cautious_for_bangla() -> None:
    assert estimate_tokens("abcd" * 10) == 10
    assert estimate_tokens("আমার") == 4  # one per character for non-ASCII text


def test_no_secrets_in_the_block(api: TestClient) -> None:  # noqa: F811
    mina = make_agent(api, name="Mina", system_instructions="SECRET-INSTRUCTIONS")
    task = ok(api.post("/api/tasks", json={"title": "visible title", "description": "SECRET-DESCRIPTION"}), 201)
    with get_session_factory()() as db:
        row = db.get(Task, task["id"])
        assert row is not None
        row.input, row.output = {"note": "SECRET-INPUT"}, "SECRET-OUTPUT"
        db.add(Approval(agent_id=mina["id"], task_id=task["id"], tool_key="message.send", action="SECRET-ACTION", args={"to": "SECRET-ARG"}))
        db.commit()
    text = facts()
    assert "visible title" in text
    for secret in ("SECRET-", PASSWORD, "password", "token_hash"):
        assert secret not in text, secret
    for name, value in _env_values().items():
        assert value not in text, name  # nothing from the .env file (secret key, any API key)


def _env_values() -> dict[str, str]:
    """Every value in the test's .env file long enough to be a secret, plus the secret key."""
    values = {}
    for line in env_file_path().read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and len(value.strip()) >= 8:
            values[key] = value.strip()
    values["VILLAGE_SECRET_KEY"] = get_settings().secret_key.get_secret_value()
    return values


def test_reading_the_facts_writes_nothing(api: TestClient) -> None:  # noqa: F811
    ok(api.post("/api/tasks", json={"title": "a task"}), 201)
    with get_session_factory()() as db:
        before = db.execute(select(func.count()).select_from(AuditLog)).scalar_one()
        village_facts(db, now=NOW)
        assert not db.new and not db.dirty and not db.deleted
        assert db.execute(select(func.count()).select_from(AuditLog)).scalar_one() == before


def test_ollama_gets_the_facts_and_the_rule(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    ok(api.post("/api/tasks", json={"title": "help me prepare for my exam"}), 201)
    turn_on(api)
    fake = use(monkeypatch, FakeOllama(lambda request: ndjson("One task is open.")))
    found, _ = say(api, new_chat(api)["id"], "What tasks are open?")
    assert done_of(found)["provider"] == "ollama"
    system = json.loads(fake.requests[-1].content)["messages"][0]
    assert system["role"] == "system"
    assert "Village facts (read from the village database just now" in system["content"]
    assert "help me prepare for my exam — queued" in system["content"]
    assert "I don't see that in the village." in system["content"]
    assert "You have NO access to the village's data" not in system["content"]


def test_the_persona_alone_has_the_rule_and_no_facts() -> None:
    text = persona.system_prompt("Shantipur")
    assert "ONLY from those facts" in text and "I don't see that in the village." in text
    assert "Village facts (read" not in text


def test_help_text_says_what_the_model_can_read() -> None:
    text = chat.help_text("ollama")
    assert "The model can read your open tasks, agents and schedules (read-only)." in text
    assert "cannot see the village" not in text
