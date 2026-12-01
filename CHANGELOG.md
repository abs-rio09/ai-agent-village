# Changelog

One line per piece of work. The details, tests and known limits of each are in
[`PROGRESS.md`](PROGRESS.md); the decisions in [`docs/DECISIONS.md`](docs/DECISIONS.md).

## 2026-12-01 (DEV-LONG-01, owner away)

- `273654c` **DEV-WORK-01** — agents write real task results with Ollama (role prompt, 700 tokens, 120 s); the system adds DONE / PARTLY DONE / NOT DONE; result block on chat cards and in the Task Center.
- `a13a273` **DEV-UX-02** — pages and options that are not built yet are hidden; Settings → Interface → "Show upcoming features" (off by default) brings them back.
- `fdd4ecd` **DEV-WORK-02** — "Save as note" (memory, scope of your choice) and "Download .md" on every finished agent result.
- `3bf72b8` **DEV-WORK-03** — recurring reminders from the chat ("every day at 9pm", "every Monday at 8am", "every 2 hours"), one firing per occurrence, pause/delete in Schedules; migration 0015.
- `2889cdc` **DEV-WORK-04** — failed tasks show a one-line reason and a Retry button (a new, linked attempt with the same input).
- `55f1220` **DEV-M9-A** — daily brief at 08:00 (changeable, can be off) as one chat card: due today, overdue, open, failed since yesterday, approvals; never twice a day.
- `e6f8d5e` **DEV-M9-B** — "remember that …" saves a personal memory the AI brain can see (5 newest); "forget …" deletes one after a "yes".
- `e946435` **DEV-M9-C** — 👍/👎 on answers and agent results, feature ideas ("idea: …"), Settings → Export feedback + ideas (.md); migration 0016.
- `78ea8ce` **DEV-QA-02** — 10 real-work prompts with qwen2.5:1.5b (`docs/QA-chat.md`); fix: STATUS lines anywhere in an agent's answer are removed and judged.

## 2026-12-01 / 2026-12-02 (DEV-NIGHT-02, overnight)

- `8119959` **DEV-OPS-01** — one PID file per instance (database + port): a scratch `./village` can no longer stop the live village.
- `25e0d68` **DEV-TASK-01** — reminders get a due time ("tomorrow at 9am", "in 2 hours"; unclear → asked); Mark done for held tasks; migration 0013.
- `cc83f31` **DEV-TASK-02** — reminders fire once at their due time (chat card, toast, opt-in browser notification), Snooze 10 min; migration 0014.
- `5cc7289` **DEV-CHAT-01** — long chats drop the oldest messages so persona + facts always fit Ollama's 2048-token context.
- `063c7ce` **DEV-UX-01** — suggestion chips on the empty chat, "thinking…" indicator, Done / Cancel on chat task cards.
- `7856533` **DEV-PERF-01** — Ollama warm-up with the chat prompt (first word 5.4 s → 0.6 s here); first-word time logged.
- `856b358` **DEV-ROUTE-02** — keyword ties are never decided by list order: AI pick among the tied, else the owner is asked.
- `cb19560` **DEV-QA-01** — `docs/QA-chat.md` (15/15 with real qwen2.5:1.5b); "what is due today/tomorrow?" answered by rule.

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
