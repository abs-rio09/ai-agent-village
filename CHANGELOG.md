# Changelog

One line per piece of work. The details, tests and known limits of each are in
[`PROGRESS.md`](PROGRESS.md); the decisions in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## 2026-11-29 / 2026-11-30

- `da484c9` **DEV-PREP-01** — health check, live database migrated to 0011, M6 Chat pushed, `docs/SPEC.md` links to `docs/ASSISTANT.md`.
- `444abcc` **DEV-CI-01** — CI backend job builds the repo `.venv` like `./village setup` and runs `../.venv/bin/pytest`; all three jobs green.
- `b87e27a` **M7-A** — chat provider interface (`app/ai/providers.py`), Village Assistant persona, Settings → AI brain, first opt-in cloud brain.
- `ddbe0fa` **M7-B** — Gemini replaced by Ollama running on this PC (`qwen2.5:1.5b` by default, no key, nothing leaves the PC); migration 0012.
- `ca4ede0` **DEV-UI-01** — Claude-style chat home layout (frontend only).
- `2d4e923` **DEV-UI-01 badge fix** — replies made by fixed rules show a "Rules" badge when Ollama is on.
- `9b14bce` **DEV-UI-02** — stale "Cannot reach the Village server" banner clears itself; header pill shows the chat brain.
- `3994c29` **DEV-M7-C** — the Ollama chat brain reads read-only village facts (tasks, approvals, agents, schedules).
- `300e764` **DEV-ROUTE-01** — "remind me …" becomes a reminder Task; work with no keyword match is picked by Ollama or kept as a general Task, never failed.
