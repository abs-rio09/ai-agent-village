"""DEV-UX-02: the owner's interface preferences (Show upcoming features, off by default)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.test_m2_org import api, ok  # noqa: F401  (api is a fixture)
from tests.test_m6_chat import rows


def test_show_upcoming_is_off_by_default_and_can_be_switched(api: TestClient) -> None:  # noqa: F811
    assert ok(api.get("/api/preferences")) == {"show_upcoming": False}
    assert ok(api.put("/api/preferences", json={"show_upcoming": True})) == {"show_upcoming": True}
    assert ok(api.get("/api/preferences")) == {"show_upcoming": True}
    assert ok(api.put("/api/preferences", json={})) == {"show_upcoming": True}  # nothing changes
    assert ok(api.put("/api/preferences", json={"show_upcoming": False})) == {"show_upcoming": False}
    assert rows("SELECT COUNT(*) FROM audit_log WHERE action = 'settings.preferences'") == [(2,)]


def test_unknown_fields_are_refused(api: TestClient) -> None:  # noqa: F811
    assert api.put("/api/preferences", json={"theme": "pink"}).status_code == 422


def test_preferences_need_a_session(client: TestClient) -> None:
    assert client.get("/api/preferences").status_code == 401
    assert client.put("/api/preferences", json={"show_upcoming": True}).status_code in (401, 403)
