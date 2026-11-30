"""DEV-QA-01 fix: "what is due today / tomorrow?" is answered from the database by rule — real
qwen2.5:1.5b called a reminder due today "tomorrow" (docs/QA-chat.md)."""

from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app import chat
from app.db import get_session_factory
from app.models import Task
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import answer_text, new_chat, say
from tests.test_m7_ai import FakeOllama, done_of, ndjson, turn_on, use

NOW = datetime(2026, 12, 1, 6, 0)  # Tue 01 Dec 12:00 in Dhaka


def reminder(api: TestClient, title: str, due: datetime) -> int:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], f"remind me to {title}")
    task_id = done_of(found)["task_id"]
    with get_session_factory()() as db:
        db.execute(update(Task).where(Task.id == task_id).values(due_at=due))
        db.commit()
    return task_id


@pytest.fixture
def village(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:  # noqa: F811
    monkeypatch.setattr(chat, "utcnow", lambda: NOW)
    return {
        "late": reminder(api, "send the form", datetime(2026, 12, 1, 4, 0)),  # 10:00 today: overdue
        "today": reminder(api, "drink water", datetime(2026, 12, 1, 9, 56)),  # 15:56 today
        "tomorrow": reminder(api, "call Rahim", datetime(2026, 12, 2, 3, 0)),  # Wed 09:00
        "later": reminder(api, "pay the bill", datetime(2026, 12, 4, 11, 0)),  # Fri 17:00
    }


def test_due_tomorrow_lists_only_tomorrow(api: TestClient, village: dict[str, int]) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "Which reminders are due tomorrow?")
    text = answer_text(found)
    assert "**Tomorrow (Wed 02 Dec):**" in text and f"#{village['tomorrow']} remind me to call Rahim — Wed 02 Dec, 09:00" in text
    assert "drink water" not in text and "pay the bill" not in text and "send the form" not in text


def test_due_today_lists_overdue_and_today(api: TestClient, village: dict[str, int]) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "what is due today?")
    text = answer_text(found)
    assert "**Overdue:**" in text and "send the form — Tue 01 Dec, 10:00" in text
    assert "**Today (Tue 01 Dec):**" in text and "drink water — Tue 01 Dec, 15:56" in text
    assert "call Rahim" not in text and "pay the bill" not in text


def test_whats_due_lists_every_group_and_says_nothing_when_empty(api: TestClient, village: dict[str, int]) -> None:  # noqa: F811
    ok(api.post(f"/api/tasks/{village['tomorrow']}/done"))  # finished tasks are not due any more
    found, _ = say(api, new_chat(api)["id"], "What's due?")
    text = answer_text(found)
    assert "**Overdue:**" in text and "**Later:**" in text and "pay the bill — Fri 04 Dec, 17:00" in text
    assert "**Tomorrow (Wed 02 Dec):**\n- nothing" in text
    assert "- nothing\n\n**Later:**" in text or "\n\n**Later:**" in text  # groups are separate Markdown blocks


def test_with_ollama_on_the_rule_answers_not_the_model(api: TestClient, village: dict[str, int], monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    fake = use(monkeypatch, FakeOllama(lambda request: ndjson("Everything is due tomorrow.")))
    turn_on(api)
    found, _ = say(api, new_chat(api)["id"], "Which reminders are due today?")
    assert done_of(found)["provider"] == "rules" and "drink water" in answer_text(found)
    assert fake.requests == []


@pytest.mark.parametrize("text", ["When is my NLP lab report reminder due?", "What tasks are open?", "status"])
def test_other_questions_are_not_taken_by_the_rule(text: str) -> None:
    assert chat._DUE_QUESTION.search(text) is None


def test_a_reminder_with_a_day_word_is_still_work_not_a_due_question(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remind me to check what is due tomorrow at 9am")
    assert "personal reminder" in answer_text(found) and done_of(found)["task_id"] is not None
