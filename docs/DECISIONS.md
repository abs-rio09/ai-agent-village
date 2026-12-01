# Decisions

The decisions this project is built on. The first section is fixed by the owner (the same list
as `CLAUDE.md`; if the two ever differ, `CLAUDE.md` wins and this file must be corrected).
The later sections record choices made while building; they can be changed, but only on purpose.

## Fixed decisions (do not change without the owner)

| # | Decision |
|---|----------|
| F1 | Local-first, single user. One Ubuntu PC (Ryzen 7 5700G, 8 GB RAM). Keep dependencies light. |
| F2 | Python >= 3.12, Node >= 20. |
| F3 | Backend: FastAPI + Pydantic v2 + SQLAlchemy 2 (typed `Mapped[]`) + Alembic. |
| F4 | Database: SQLite in WAL mode. No Postgres, Redis, Docker or any other server. |
| F5 | Frontend: React + TypeScript + Vite + Tailwind + Lucide + React Router. Tests: Vitest + RTL. No Playwright in the repo. |
| F6 | One process: a single uvicorn worker on `http://127.0.0.1:8000` serves `/api` and the built frontend. |
| F7 | Bind to 127.0.0.1 only. The configuration rejects any non-loopback host. Remote access is only through a local proxy (Tailscale), see `docs/MOBILE.md`. |
| F8 | Never use sudo and never install system packages; print the exact `apt` command instead. |
| F9 | Demo Mode must work with no API key. Never claim Ollama or Anthropic works unless it was tested with real credentials. |
| F10 | Secrets live in `data/.env` (mode 600) — never in the database, the logs or an API response. |
| F11 | Every schema change is an Alembic migration. Never `create_all()`. Timestamps are stored as naive UTC. |
| F12 | Everything under `/api` needs a session unless its path is on the public allowlist in `security.py`. |
| F13 | No fake data in the UI. An unbuilt page says "Coming in M<n>". A feature is only called working when it was run or tested. |
| F14 | Work one milestone part at a time; `docs/SPEC.md` describes features, not the build order. |

## Organisation and agents (M2, M3)

- A Union holds at most 9 Wards (`backend/app/limits.py`).
- An agent stores only its Office; Upazila, Union and Ward are derived from it.
- There is exactly one Central Manager. It routes and reports; it never does delegated work.
  It cannot be paused, disabled, deleted or moved.
- Routing in Demo Mode is keyword matching (`backend/app/routing_keywords.py`), not understanding.
- An agent with history (tasks or messages) cannot be deleted, only disabled.
- Deleting a Ward, Union or Upazila keeps its agents: they lose the Office and are disabled.
- Delegation is at most 3 levels deep.

## Control (M4)

- **One registry, one check.** Every tool is registered in `backend/app/tools`. The only way to
  run one is `call_tool`, and the only permission check is `check_tool_use(agent, tool)`: the
  agent must be ACTIVE, the tool must be assigned to it, and it must hold the permission the
  tool needs. The check reads the agent's own row and nothing else, so no task text, message or
  tool argument can grant a tool.
- **Tool keys are `area.verb`** (`task.create_child`). The free-form M3 keys were renamed by
  migration 0007. Existing agents only got the rename; no migration assigns a tool to an agent.
- **No shell, no free file access, no network tool.** A tool gets the calling agent, its task
  and a database session — nothing else.
- **SENSITIVE tools always need the Chairman's approval** and are never a template default, and
  neither are the permissions they require. The four that exist (`message.send_external`,
  `file.delete`, `money.spend`, `marketing.publish`) are placeholders: there is no connector
  behind them, and they say so.
- **Approvals.** A SENSITIVE call writes a request and the task waits (WAITING_APPROVAL). The
  Chairman decides once; a second decision is a 409. Approve → the task continues and the agent
  is checked again at that moment. Reject → the task fails with "rejected by Chairman". A request
  whose task is cancelled first becomes CANCELLED ("withdrawn") — never "rejected", because
  nobody decided. An approval can be used exactly once.
- **A tool that is not built answers "not available yet".** It is never simulated.
- **A refused or failed tool call fails the task** with the reason. (There is no AI model yet
  that could react to a refusal and try something else.)
- **The audit log is append-only**: the application only inserts, there is no update or delete
  API, and database triggers refuse UPDATE and DELETE. Entries are not foreign keys to agents or
  tasks, so they outlive them. Passwords, tokens and API keys never reach it; the typed username
  of a failed login is not stored (people type passwords into that field).
- **The Central Manager delegates through `task.create_child`** like any other agent, so its
  routing is permission-checked and audited too.
- **Memory scopes** (`backend/app/memory.py`). VILLAGE: read with "Read village memory", write with
  "Write village memory". UPAZILA: only the agent's OWN Upazila, with "Read / Write Upazila
  memory". AGENT: its own notes — always readable, writable with "Keep its own notes". An agent
  cannot name another owner: the tools have no such argument. The Chairman sees and edits all.
- **No customer data in VILLAGE memory.** A memory is marked as customer data by its writer or
  when the text holds an e-mail address or a phone number; the application refuses that in
  VILLAGE scope (for agents and for the Chairman) and a CHECK constraint refuses it again.
- **Task context is temporary**: it belongs to one task and is deleted when the task ends.
- **Schedules only create tasks.** APScheduler (3.x, in-process, job store in the same SQLite
  database, the village's timezone — Asia/Dhaka by default, coalesce on, one instance per job)
  never does work itself; the task runner does, with the same checks as for any task.
- **One scheduled run, at most one task**: the run is identified by its scheduled time and that
  key is UNIQUE. After downtime the missed runs of a schedule are ONE run, at the next start.
- **A scheduled task goes straight to its agent** (task kind `scheduled`); it is not routed by
  the Central Manager. The two built-in jobs are system tasks the runner does itself: the health
  check and the daily report (counted from the database, written by no model).
- **Never rebuild the `task` table in a migration.** SQLite's batch mode drops the old table, and
  with foreign keys on that cascades to messages and approvals.

## Dashboard and map (M5)

- **Every number is an SQL count taken when the page asks.** Nothing is cached, estimated or
  hard-coded. Task numbers count every task row except the scheduler's health checks.
- **The activity feed is derived, not stored**: it is built per request from the audit log and
  the tasks' timestamps. Its links are paths inside the app.
- **An agent's activity is derived, not stored**: offline (paused/disabled) → waiting (a task in
  WAITING_APPROVAL) → working (a task RUNNING) → idle. "Waiting" wins over "working".
- **One table maps the 15 agent templates to a robot** (`frontend/src/components/robots/roles.ts`);
  a backend test fails when a template is missing there. The wellness robot is always labelled
  "assistant only".
- **The map shows ONE level at a time** (Village → Upazila → Union → Ward), never all offices at
  once, and `GET /api/map` returns one level per request.
- **Map positions are computed from counts**, never from names (`components/map/layout.ts`).
- **Map and avatars are hand-made SVG.** No images, no CDN, no map, game or 3D library.
- **The level is in the address** (`/map?level=&id=`, `&view=list`), shared by the map and its
  list view, so Back, reload and links work.
- ~~Refresh is polling (10 s)~~ — replaced by **D-UI-01** below: pages are live over SSE.
- **Animations are CSS only**, so the global `prefers-reduced-motion` rule stops all of them.

## Live updates (DEV-M5-FIX-01)

**D-UI-01 — Pages are live: the server pushes "changed" hints over SSE, the page asks again.**
Decided by the owner on 2026-11-17 ("no delay"); it replaces the 10 s polling of M5.

- **`GET /api/events`** is a `text/event-stream`. Login is required like everywhere under `/api`.
  No WebSockets, no new dependency, no migration.
- **Hints only, never data.** An event is `{"topic": "tasks" | "approvals" | "agents" | "org" |
  "activity"}`. A page that shows that topic asks the normal API again, so every permission
  check stays in one place and nothing private is ever on the stream.
- **Publishing is automatic and happens after the commit** (`backend/app/live.py`): listeners on
  the SQLAlchemy `Session` note which tables a session wrote and publish the matching topics
  after `commit` — never for a rollback. That covers the API, the task worker and the
  APScheduler jobs without a publish call at every commit; threads hand over to the event loop
  with `loop.call_soon_threadsafe`. **A new table that a page shows needs one line in
  `live.TABLE_TOPICS`.**
- **Bursts are coalesced:** at most one hint per topic per 250 ms — the first at once, the rest
  as ONE trailing hint, so the last change is never lost. A slow browser never has a topic
  queued twice.
- **Heartbeat** comment every 15 s. At each heartbeat the session is checked again: a logged-out
  or expired session loses its stream. The queue is removed when the browser disconnects.
- **At most 20 open streams**; one more gets 503. A stream holds no database connection.
- **Stopping:** uvicorn waits for open requests, and a stream never ends by itself, so
  `./village stop` ends the streams first; a 5 s graceful-shutdown limit is the safety net.
- **Frontend: ONE `EventSource` for the whole app** (`frontend/src/live.ts`; pages use
  `useLive(topics, refetch)`).
  - Open only while the tab is visible and a page listens. A hidden tab closes it — a browser
    allows only about six connections per site — and asks again the moment it is visible.
  - If the stream drops: reconnect after 1, 2, 5, then every 10 s. Meanwhile every page asks
    every 30 s (the only polling left), and once more when the stream is back.
  - While the stream is open there is **no data timer at all**. The header's Online / Offline
    takes the open stream as proof and asks `/api/health` only while the stream is down.
  - A "live" indicator must be truthful: it says "live" only while the stream is open.
- **Who listens to what:** Overview — all five; Agent Management, Agent Profile — agents, tasks,
  org; Task Center — tasks, approvals; Approval Center and the badge — approvals; Map — org,
  agents, tasks; Schedules — tasks.
- **The task worker is woken by a commit** that touches tasks or approvals instead of waiting
  for its 0.5 s poll (the poll stays as the safety net).
- **The service worker never handles `/api`** (unchanged), so the stream is never cached.
- **Map names are never cut** if two lines or a smaller size can show them whole
  (`fitLabel` in `components/map/layout.ts`); the full name is always in the title. A Ward whose
  name is just its number is labelled "Ward 3", not "Ward 3: Ward 3" (`Ward.label`).

## Documents (M6)

**D-M6-01: Document upload uses FastAPI UploadFile (multipart). Allowed new deps: pypdf, python-docx, python-multipart (pinned). python-docx brings lxml (compiled wheel) + typing_extensions — accepted.**
Decided by the owner on 2026-11-26 (DEV-M6-A).

- Pinned in `backend/requirements.txt`: `pypdf==7.2.0`, `python-docx==1.2.0`,
  `python-multipart==0.0.34` (installed with them: lxml 6.1.3, typing_extensions 4.16.0).
- No OCR. Document text never leaves this PC: nothing sends it to any AI provider.
- Uploads are refused early when `Content-Length` is over `MAX_DOCUMENT_BYTES` (20 MB) + 64 KB of
  form framing (413), or missing (411) — in the app middleware, before the body is read. The
  exact size is checked again while the file is stored (413, nothing left behind).
- Storage: `<documents folder>/<yyyy>/<mm>/<uuid>.<ext>`, written as a mode-600 temp file in the
  same folder and renamed; folders are mode 700. The documents folder is `VILLAGE_DOCUMENTS_DIR`
  or, by default, a `documents` folder next to the database (so `data/documents`, and a scratch
  `VILLAGE_DB_PATH` never writes into the live folder). `data/documents/` is git-ignored.
- Same sha256 = same document: UNIQUE index; a second upload answers 409 with `existing_id`.
- Extraction is a step of the existing task worker (not a task row): one `pending` document per
  step, after approved actions and finished parents, before new tasks. No transaction is held
  while a file is read. Text is cut at 2 MB (UTF-8); a PDF without a text layer is `empty`.
- Deleting a document is the Chairman's own sensitive action: it creates a task
  (`kind = document_delete`, no agent) waiting for an approval with `tool_key = document.delete`
  and `agent_id = NULL` (migration 0010 makes `approval.agent_id` nullable — the `approval`
  table is rebuilt; `task` is not). Approve → the worker removes the row, then the file;
  reject or cancel → nothing is deleted. It is not an agent tool: agents still have only the
  `file.delete` placeholder.

## Chat-first v2 (DEV-DOCS-02)

- **D-V2-01 (2026-11-26):** Chat-first. Chat is the home page; existing pages move under "Control Room". docs/ASSISTANT.md extends docs/SPEC.md and wins where they differ. Milestones reordered: M6 Chat Home, M7 AI Brain, M8 Voice, M9 Suggestions, M10 Documents, M11 Commerce, M12 Operations, M13 Messenger.
- **D-V2-02 (2026-11-26):** Chat answers stream over a per-message SSE response (POST /api/chat/... returns text/event-stream). The global /api/events stream stays hints-only (D-UI-01 unchanged).
- **D-V2-03 (2026-11-26):** Voice speech-to-text is local (faster-whisper or whisper.cpp, small model). Browser Web Speech API recognition is not used by default (it sends audio to Google). Text-to-speech starts with browser speechSynthesis.
- **D-V2-04 (2026-11-26):** Suggestions never change anything by themselves; the owner accepts first. Max 3 proactive suggestions per day. Strict-mode agents never give suggestions.
- **D-AI-01 (revised 2026-11-30, DEV-M7-B):** Chat brain = **Ollama on this PC** (127.0.0.1:11434, fixed), opt-in, default model `qwen2.5:1.5b`. Demo stays the default. Badge shows "Ollama · <model> (local)" or "Demo". Nothing leaves the PC; no key. Claude API may come later through the same provider interface.
  - The first version of D-AI-01 (2026-11-29: an opt-in cloud free-tier API) was superseded by this revision and its code removed in DEV-M7-B; see `CHANGELOG.md` and git history (`b87e27a`). (It had replaced the earlier "D-AI-01 (PENDING)" placeholder.)

Note: "M6" in the "Documents (M6)" section above is the old numbering. That work (DEV-M6-A,
Part A) is built; under D-V2-01 the rest of Documents (search, notes, summaries, Document
Manager, PDF reports) is M10.

## Chat Home (M6 Chat, DEV-NIGHT-01)

Choices made while building (owner asleep; nothing here changes a fixed decision):

- **D-M6C-01 — Tables `conversation` and `chat_message` (migration 0011).** Not `messages`:
  `agent_message` (agent-to-agent, M3) already exists. `chat_message.agent_id` / `task_id` are
  SET NULL, so removing an agent or a task never removes chat history; deleting a conversation
  removes its messages (CASCADE) but never the tasks it created.
- **D-M6C-02 — Wire format of the per-message stream (D-V2-02):** `event: token` with
  `{"text"}`, then `event: done` with `{"message_id", "user_message_id", "provider", "task_id"}`,
  or `event: error` with `{"detail"}`. Data is JSON, UTF-8 (Bangla is not `\u`-escaped). The
  user's message is saved before the stream; the answer when its last piece was sent. A stream
  the browser stops keeps the part that was sent, marked "(Stopped before the end.)".
- **D-M6C-03 — Live hint topic `chat`** for both tables (hints only, D-UI-01 unchanged).
- **D-M6C-04 — The Demo responder knows only `help` and `status`** (and a greeting); every other
  question gets "Demo mode, I cannot answer open questions, I did not guess". It never calls
  itself an AI model. The status counts are SQL counts taken at that moment.
- **Search is plain `LIKE`** with `%`/`_` escaped; case-insensitive only for ASCII (SQLite
  `LIKE`). Full-text search (FTS5) is not used here.
- **D-M6C-05 — Work from chat (M6 Chat C).** A message is work when it STARTS with
  remind me / make / create / ask / do (after an optional "please" / "can you" / "could you"),
  or when it @mentions an agent anywhere. Questions ("how can I make…?") are not work.
  - No mention → a `request` task for the Central Manager, but only after the same routing rules
    the worker uses found an agent; otherwise **NOT DONE** with the reason and nothing is created.
  - "@Name …" → a new task kind **`direct`** (assigned to that agent, status ASSIGNED, not
    routed). The worker treats it like `scheduled`: the agent's tools, permissions and approvals
    apply unchanged. Names match case-insensitively, whole name, longest first; two agents with
    the same name → NOT DONE. "@<Central Manager>" is routed like any request. Unknown name →
    NOT DONE with up to three close names (difflib). Paused/disabled agent, or a mention without
    a job → NOT DONE. No schema change: `task.kind` has no CHECK constraint.
  - The task card approves/rejects through the existing `/api/approvals/{id}/approve|reject`
    endpoints — no new decision path.

## AI brain (M7-A, DEV-M7-A)

M7-A built the chat provider interface with a first, opt-in cloud brain. That brain was removed
on 2026-11-30 (D-AI-01 revised, DEV-M7-B); its storage, key-header and health decisions
(D-M7A-01, -02, -05) went with it and are kept only in git history (`b87e27a`). These still hold,
for the Ollama brain:

- **D-M7A-03 — What still uses rules when the AI brain is on:** work messages and @mentions
  (Tasks), `status` (counted from the database) and `help` (badge "Rules" since DEV-UI-01). The
  brain gets only open questions, with the persona prompt and the recent user/assistant messages
  (leading assistant messages dropped so the list starts with the user); since DEV-M7-C also the
  read-only village facts.
- **D-M7A-04 — Failures:** any brain failure before the first piece → the reply says why in plain
  words and the Demo answer follows (badge "Demo", `done.notice` set). A failure after some text
  keeps that text and adds a "stopped before the end" note. One failure does not switch the brain
  off.
- **D-M7A-06 — The chat provider interface is `app/ai/providers.py`** (async `stream()`), separate
  from `app/providers/` (the task-agent interface from M3). The Claude API provider there is a
  stub: not enabled, not tested, not selectable.

## AI brain, Ollama (M7-B, DEV-M7-B)

Choices made while switching D-AI-01 to Ollama (nothing here changes a fixed decision):

- **D-M7B-01 — Fixed address, no key:** Ollama is always `http://127.0.0.1:11434` (a constant in
  `app/ai/ollama.py`; httpx with `trust_env=False`, so no proxy). Nothing secret is stored. The
  Demo/Ollama choice is `app_meta.chat_provider`, the model `app_meta.ollama_model`.
- **D-M7B-02 — Light limits for 8 GB RAM, no GPU:** `num_ctx` 2048, `num_predict` 512, `keep_alive`
  5m, the last 6 messages as context, 60 s read timeout (3 s connect: a slow connect means Ollama is
  not running). Streaming over `/api/chat` (NDJSON).
- **D-M7B-03 — Migration 0012** adds `chat_message.model` (nullable, `op.add_column`) so each
  answer keeps the model that wrote it for its badge.
- **D-M7B-04 — Test connection** = one non-streaming `/api/chat` call with `num_predict` 8; it
  reports OK + seconds or the plain reason. The model list comes from `GET /api/tags`.
- **D-M7B-05 — Doctor:** `python -m app.aicheck` reads the choice read-only and asks `/api/tags`;
  a problem is a **WARN** (Demo answers meanwhile), never a FAIL. With Demo chosen it is INFO.

## Owner decisions (2026-11-30, DEV-M7-B-FINISH)

- **D-OWN-01 — Communication History is M9** (was an assumption since M4; now confirmed).
- **D-OWN-02 — Documents page text** says search, notes and summaries come in **M10**.
- **D-OWN-03 — Code-split the routes** with `React.lazy` (no new dependency) to stay under Vite's
  500 kB chunk warning. Chat, Login and the setup wizard stay in the main chunk.
- **D-OWN-04 — Bangla work verbs** (and more English verbs) for work detection: planned for **M9**,
  not built now.
- **D-OWN-05 — Agent modes Strict / Discuss** (ASSISTANT.md §5, mode badges): planned for **M9**,
  not built now.

## DEV-LONG-01 choices (2026-12-01, owner away)

- **D-WORK-01 — One switch for agent work:** when Settings → AI brain is **Ollama**, every agent
  writes its task results with that model (role prompt = name, role, place, the agent's own
  instructions); with **Demo** it is the Demo outline as before. The per-agent `provider` field is
  not used for this (reversible: switching the brain back to Demo restores the old behaviour).
  Limits: `num_ctx` 2048, `num_predict` 700, 120 s per task, non-streamed, on the worker thread.
  The model writes text only; tools are still asked for by the fixed Demo phrases and go through
  `call_tool` (a SENSITIVE send carries the model's draft and waits for approval). The DONE /
  PARTLY DONE / NOT DONE line is written by the system: the model's own "STATUS: NOT DONE" fails the
  task with its reason; a cut answer (`done_reason=length`) is PARTLY DONE; an Ollama error fails the
  task with "NOT DONE — <plain reason>".
- **D-WORK-03 — Recurring reminders are schedules:** a reminder schedule is a custom `schedule` row
  (`action='reminder'`) owned by the Central Manager; weekly = `trigger_type='daily'` + `weekday`
  (no CHECK change, no table rebuild). Each occurrence is one held reminder task (UNIQUE run key);
  the earlier occurrence, if it fired and is still open, is CANCELLED with the reason — never marked
  done. Shortest repeat: 5 minutes. A clear "every …" message without "remind me" is a reminder too.
- **D-WORK-04 — Retry = a new task:** the FAILED task is never reopened (the transition table stays
  as it is); the new attempt copies the input minus the old attempt's routing/result keys.
- **D-M9A-01 — Daily brief in its own chat "Daily brief"**, by rule from the database (no AI), at most
  one per day (`app_meta` "brief.last_day" claimed first), skipped when all counts are 0; 08:00 by
  default, changeable (and switchable off) in Settings. The "max 3 suggestions a day" rule of
  ASSISTANT.md §8 is not built yet: the brief is the only scheduler-made message.
- **D-M9B-01 — "remember that …" saves to VILLAGE memory** (the owner's personal memories = VILLAGE
  scope, written by the Chairman); the brain sees the 5 newest (≤120 chars each, inside the 600-token
  facts budget). "forget …" asks and deletes only after "yes" in the same chat within 10 minutes.
- **D-M9C-01 — Feedback table (0016):** one rating per answer/task, ideas without a target; no foreign
  keys (feedback outlives what it rates). Export = one Markdown file for Claude Code.
- **D-QA02-01 — Status lines from a small model:** every "STATUS:" line is removed wherever it is;
  the most cautious claim counts; "NOT DONE" with ≥ 200 characters of result is PARTLY DONE.
