"""DEV-M9-B: "remember that …" saves a personal memory, the brain's facts show the 5 newest,
"forget …" asks first and deletes only after "yes"."""

from __future__ import annotations

from datetime import timedelta

from fastapi.testclient import TestClient

from app import remember
from app.ai.context import BUDGET_TOKENS, estimate_tokens, village_facts
from app.db import get_session_factory, utcnow
from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import answer_text, new_chat, rows, say


def memories() -> list[tuple[str, str, str]]:
    return rows("SELECT scope, title, created_by FROM memory ORDER BY id")


def test_remember_saves_a_personal_village_memory(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remember that my exam is on Friday.")
    assert "Saved to **village memory**" in answer_text(found)
    [(scope, title, by)] = memories()
    assert (scope, title) == ("VILLAGE", "my exam is on Friday") and by.startswith("chairman:")
    listed = ok(api.get("/api/memory?scope=VILLAGE"))
    assert listed[0]["title"] == "my exam is on Friday" and listed[0]["created_by"].startswith("chairman:")
    assert rows("SELECT COUNT(*) FROM audit_log WHERE action = 'memory.created'") == [(1,)]
    assert rows("SELECT COUNT(*) FROM task") == [(0,)]  # not a task


def test_customer_data_is_refused(api: TestClient) -> None:  # noqa: F811
    found, _ = say(api, new_chat(api)["id"], "remember: Rahim's phone is 01711223344")
    assert "NOT DONE" in answer_text(found)
    assert memories() == []


def test_facts_show_the_five_newest_personal_memories_within_budget(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    for number in range(7):
        say(api, chat_id, f"remember that fact number {number} is " + "long " * 60)
    with get_session_factory()() as db:
        facts = village_facts(db)
    assert "personal memories (newest first) (5):" in facts
    assert "fact number 6" in facts and "fact number 2" in facts and "fact number 1" not in facts
    assert estimate_tokens(facts) <= BUDGET_TOKENS


def test_forget_asks_first_and_deletes_only_after_yes(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "remember that my exam is on Friday")
    say(api, chat_id, "remember that the shop opens at 9")
    found, _ = say(api, chat_id, "forget my exam")
    assert "Forget memory" in answer_text(found) and "my exam is on Friday" in answer_text(found)
    assert len(memories()) == 2  # nothing deleted yet
    found, _ = say(api, chat_id, "yes")
    assert "**DONE**" in answer_text(found)
    assert [title for _scope, title, _by in memories()] == ["the shop opens at 9"]
    assert rows("SELECT COUNT(*) FROM audit_log WHERE action = 'memory.deleted'") == [(1,)]


def test_anything_but_yes_keeps_it_and_other_chats_cannot_confirm(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "remember that my exam is on Friday")
    say(api, chat_id, "forget my exam")
    say(api, new_chat(api)["id"], "yes")  # another chat: not an answer to the question
    found, _ = say(api, chat_id, "no, keep it")
    assert "**DONE**" not in answer_text(found)
    found, _ = say(api, chat_id, "yes")  # the question is gone now
    assert "**DONE**" not in answer_text(found)
    assert len(memories()) == 1


def test_an_old_question_is_not_confirmed(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "remember that my exam is on Friday")
    say(api, chat_id, "forget my exam")
    with get_session_factory()() as db:
        pending = remember._pending(db)
        assert pending is not None
        pending["at"] = (utcnow() - timedelta(minutes=11)).isoformat()
        remember._set_pending(db, pending)
        db.commit()
    found, _ = say(api, chat_id, "yes")
    assert "older than 10 minutes" in answer_text(found) and len(memories()) == 1


def test_forget_without_a_single_match(api: TestClient) -> None:  # noqa: F811
    chat_id = new_chat(api)["id"]
    say(api, chat_id, "remember that my exam is on Friday")
    say(api, chat_id, "remember that my exam room is 204")
    found, _ = say(api, chat_id, "forget my exam")
    assert "More than one memory matches" in answer_text(found)
    found, _ = say(api, chat_id, "forget the weather")
    assert "none of your personal memories matches" in answer_text(found)
    assert len(memories()) == 2
