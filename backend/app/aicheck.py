"""Is the chat brain in order? Used by `./village doctor` (D-AI-01 revised).

Usage: python -m app.aicheck     prints "STATUS<TAB>message"

When the owner chose Ollama as the chat brain, checks that Ollama answers on 127.0.0.1:11434 and
that the chosen model is pulled (GET /api/tags — no model is loaded, nothing is generated). A
problem is a WARN, never a FAIL: chat still works, Demo answers instead. With Demo chosen it only
says so (INFO). Nothing is started or changed; the database is opened read-only.
"""

from __future__ import annotations

import json
import sqlite3
import urllib.request

from app.ai.ollama import BASE_URL, DEFAULT_MODEL, MODEL_RE


def _meta(db_file: str) -> dict[str, str]:
    with sqlite3.connect(f"file:{db_file}?mode=ro", uri=True) as connection:
        found = connection.execute("SELECT key, value FROM app_meta WHERE key IN ('chat_provider', 'ollama_model')").fetchall()
    return {key: value for key, value in found}


def _tags() -> list[str] | None:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(BASE_URL + "/api/tags", timeout=3) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001  (not running, or not Ollama)
        return None
    return [str(item.get("name")) for item in data.get("models") or [] if isinstance(item, dict)]


def check() -> tuple[str, str]:
    from app.config import get_settings

    settings = get_settings()
    if not settings.db_file.exists():
        return "INFO", "ai: database not created yet — the chat brain is Demo"
    try:
        meta = _meta(str(settings.db_file))
    except sqlite3.Error:
        return "INFO", "ai: cannot read the chat brain choice — Demo is assumed"
    if meta.get("chat_provider") != "ollama":
        return "INFO", "ai: chat brain is Demo (Ollama not checked; switch in Settings → AI brain)"
    model = meta.get("ollama_model") or DEFAULT_MODEL
    if not MODEL_RE.fullmatch(model):
        model = DEFAULT_MODEL
    names = _tags()
    if names is None:
        return "WARN", f"ai: chat brain is Ollama, but nothing answers on {BASE_URL} — start Ollama; Demo answers meanwhile"
    if model not in names and f"{model}:latest" not in names:
        return "WARN", f"ai: Ollama is reachable, but the model {model} is not pulled (ollama pull {model}); Demo answers meanwhile"
    return "PASS", f"ai: Ollama reachable on {BASE_URL}, model {model} present"


if __name__ == "__main__":
    status, message = check()
    print(f"{status}\t{message}")
