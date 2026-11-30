# AI Agent Village

**A local-first control center for a personal team of AI agents, organized like a Bangladeshi village.**

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![SQLite WAL](https://img.shields.io/badge/SQLite-WAL-003B57?logo=sqlite&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow)

![Chat home in Demo mode: "remind me…" became reminder Task #1, and "status" is answered from the database](docs/screenshots/chat-home.png)

## What is it?

AI Agent Village is a personal, single-user platform for managing AI agents from one web
dashboard, running entirely on your own PC. Its structure is modelled on a Bangladeshi
administrative village: **Village → Central Administration → Upazila → Union → Ward → Office →
Agents**. The home page is a **chat with the Village Assistant**: ask a question, or give work
("remind me…", "make…", "@Mina …") and it becomes a Task that the village runs. The pages for the
organization, agents, tasks, approvals and the map sit one click away in the **Control Room**.

The chat's brain is either **Demo** (the default: fixed rules, no AI, no key, no network) or a
small **Ollama** model running on your own PC. Agents' tasks still use the rule-based Demo
provider (see [Status](#status)).

## Status

Built one milestone at a time. Each milestone is tested before the next one starts.

| Milestone | Scope | Status |
| --- | --- | --- |
| **M1** | Foundation: `./village` CLI, backend core, login, first-run wizard, app shell | ✅ Done, accepted |
| **M2** | Organization: Upazila / Union / Ward / Office, templates, standard structure, tree view | ✅ Done, tested (owner sign-off on the live install pending) |
| **M3** | Agents and tasks: agent registry and templates, Demo provider, Central Manager routing, task queue, delegation | ✅ Built, tested (owner sign-off on the live install pending) |
| **M4** | Control: tool registry, enforced permissions, approvals, audit log, memory scopes, scheduler | ✅ Built, tested (owner sign-off on the live install pending) |
| **M5** | Dashboard & map: real overview numbers, recent activity, robot avatars, interactive village map | ✅ Built, tested (owner sign-off on the live install pending) |
| **M6** | Chat Home: chat as the home page; the pages above move under "Control Room" | ✅ Built, tested (owner tested chat in Demo mode) |
| **M7** | AI Brain: one provider interface; Demo and local Ollama work, Claude API later | 🚧 Parts A–C built (Ollama tested on this PC; owner checks pending) |
| **M8** | Voice: push-to-talk, local speech-to-text | ⏳ Planned |
| **M9** | Suggestions: inbox, daily brief, feedback | ⏳ Planned |
| **M10** | Documents: upload, storage and text extraction are built (not yet accepted by the owner); search, notes and reports are planned | 🚧 Partly built |
| **M11** | Commerce | ⏳ Planned |
| **M12** | Operations | ⏳ Planned |
| **M13** | Messenger | ⏳ Planned |

✅ done · 🚧 in progress · ⏳ planned. The plan is chat-first since 2026-11-26 (see
[`docs/ASSISTANT.md`](docs/ASSISTANT.md)). [`PROGRESS.md`](PROGRESS.md) is the detailed, honest
log, including known issues; [`CHANGELOG.md`](CHANGELOG.md) has one line per piece of work.

## Features (working today)

**Chat home (M6)**

- **Chat is the home page**: conversation list on the left, the chat in the middle, streamed
  answers with Markdown and code blocks, a Stop button. Conversations are saved in SQLite and can
  be searched, renamed and deleted.
- **Give work in plain words**: a message that starts with *remind me / make / create / ask / do*
  becomes a **Task** through the Central Manager, shown as a card with its live status. Approve or
  reject a waiting action right on the card. `@Agent …` gives the job to that agent directly.
- **"remind me …"** always becomes an open reminder Task kept by the Central Manager. The village
  does **not** send a notification at a set time yet.
- **Work never fails just because no keyword matched**: with Ollama on, the model picks one of
  your active agents; otherwise (or if its answer is not a real agent name) the request is kept
  as an open general Task. The chat says which happened.
- **`status` and `help`** are answered from the database by fixed rules, never guessed.

**AI brain (M7)**

- **Demo works with no AI at all.** It is the default: rule answers only, and for an open question
  it says plainly that it is in Demo mode and did not guess.
- **Ollama, on this PC** (opt-in): the chat answers open questions with a small local model
  (`qwen2.5:1.5b` by default) at `http://127.0.0.1:11434`. No key; nothing leaves the PC. Choose
  it in **Control Room → Settings → AI brain**, with a **Test connection** button and the list of
  installed models.
- **The brain reads village facts, read-only**: your open tasks, pending approvals, agents and
  schedules, so "what tasks are open?" gets a real answer. It cannot change anything; it does not
  see memories or documents.
- **Every answer says who wrote it**: a badge **Ollama · ‹model› (local)** for AI answers,
  **Rules** for replies made by fixed rules (help, status, work → Task, @mentions) while Ollama is
  on, and **Demo** in Demo mode. The header pill shows which brain is active. If Ollama is not
  running, the reply says so and the Demo answer follows.

**Foundation (M1)**

- **One command to run it**: `./village setup` then `./village start`. No Docker, no database server.
- **First-run wizard** in the browser (6 steps) that creates the village and the admin account in
  one database transaction.
- **Login** with argon2id password hashing, server-side sessions and a login lockout.
- **Control-center UI**: a dark app shell; the sidebar has the Chat, the Control Room and a "More"
  group. Pages that are not built yet say "Coming in M‹n›" and show no data.
- **No fake numbers**: everything on screen comes from the backend.

**Organization (M2)**

- **Upazila, Union, Ward and Office management**: create, rename and delete at every level.
  Deleting needs the exact name typed and cascades down the hierarchy.
- **Six Upazila templates** (Study, Business, Career, Research, Project Development, Personal
  Management), editable in the UI without touching code.
- **Generate Standard Structure**: preview the counts, confirm, done. For the Study template that
  is 5 Unions, 45 Wards and 45 Offices, created in one transaction. Running it again creates nothing.
- **Tree view and breadcrumbs**: a collapsible tree of the whole organization, built from plain
  buttons and links as the accessible alternative to the future map.
- **Live counts** of Upazilas, Unions, Wards and Offices on the overview.

**Agents and tasks (M3)**

- **Agent registry**: 15 agent templates (Study Assistant, Tutor, Accountant, Repair Technician
  and more). A 5-step wizard creates an agent in a Ward's Office; it can be edited, paused,
  disabled, and deleted only while it has no task history.
- **Central Manager**: one protected agent that classifies a request by keywords, picks the
  matching Upazila and an active agent there, delegates a child task and writes the final report.
  It never does the work itself.
- **Task Center**: send a request, watch it move through QUEUED → RUNNING → SUCCEEDED/FAILED, see
  the routing result, the child tasks, the agent-to-agent messages and the output, or cancel it.
- **Task queue in SQLite**: one background worker inside the app; tasks survive a restart, and a
  task interrupted by a crash is queued again.
- **Demo provider**: every reply starts with "[Demo]" and is a fixed outline for the agent's role.
  It needs no API key and makes no network call.

**Control (M4)**

- **Tool registry and enforcement**: every tool is registered in one place with a risk level
  (READ / WRITE / SENSITIVE) and the permission it needs. An agent can use a tool only when it is
  active, the tool is assigned to it and it holds that permission. One check, on the server, for
  every call; nothing an agent writes to another agent can grant a tool. There is no shell, file
  or network tool.
- **Approval Center**: a sensitive action (send an external message, delete a file, spend money,
  publish) is never run by an agent. Its task waits, and you approve or reject the request with
  the requesting agent, action, reason, tool, expected changes and risk in front of you.
- **Audit Log**: an append-only record of every tool use and refusal, approval decision, agent
  change and login. The database itself refuses to change or delete an entry. No passwords,
  tokens or keys.
- **Memory**: Village, Upazila and Agent memory. An agent reaches only its own notes, its own
  Upazila and (with the permission) the village's; customer data cannot be stored in the shared
  Village memory. A task's working notes are deleted when the task ends.
- **Schedules**: APScheduler inside the same process. A schedule only creates a task — every N
  minutes or once a day — and the normal task queue runs it. One run creates at most one task,
  also across restarts. Built in: an agent health check and a daily report counted from the database.

**Dashboard and map (M5)**

- **Village Overview**: ten live numbers — Upazilas, Unions, Wards, Offices, agents, active agents,
  running, completed and failed tasks, pending approvals — each an SQL count, each a link, plus a
  Recent Activity feed built from the audit log and the tasks.
- **Live updates**: the Overview, the robots, the Task Center, the Approval Center and the map
  change the moment something happens — no reload, no waiting. The server pushes small "changed"
  hints over one Server-Sent-Events stream (`GET /api/events`, hints only, never data) and the
  page asks again. If the stream drops the page says "reconnecting…", checks every 30 seconds and
  reconnects by itself. A hidden tab holds no connection.
- **Robot avatars**: every agent is a small SVG robot dressed for its role (manager, helper,
  wellness assistant, technician, researcher, sales) with a ring and a dot for what it is doing —
  working, idle, waiting for your approval, offline — and the number of its current task. The
  activity is computed by the server from the agent's tasks, not stored.
- **Interactive Village Map**: the village as a small town, one level at a time. Central
  Administration on the plaza with one building per Upazila around it; click through Upazila →
  Union → Ward → the Office with its agents at their desks → an agent's profile. Buildings show
  their open tasks; the layout is computed from the counts, so it works for any village. A
  **List view** of the same data, at the same address, is the keyboard and screen-reader way in.
  Hand-drawn SVG only: no images, no map library.

> **Not there yet:** only the chat can use an AI model (Ollama); agents doing tasks still answer
> with Demo text, and routing is keyword matching first. A task cannot be marked done yet (only
> cancelled), and a reminder sends nothing at its time. The Claude API provider is a stub and has
> never been contacted. Voice, suggestions and Bangla work words are not built. The four sensitive
> tools are placeholders: an approved request is only recorded ("approved — no external connector
> yet") and nothing is sent, deleted, paid or published. Documents, calendar, product and
> inventory tools are registered but answer "not available yet".

## Screenshots

Real screenshots of the running app on a throwaway demo database. The chat screenshot above is
from 2026-12-01 (Demo mode); the ones below are from M2 and still show the older layout.

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/overview.png" alt="Village Overview with real counts of Upazilas, Unions, Wards and Offices"><br><sub>Village Overview (M2)</sub></td>
    <td width="50%"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/setup-wizard.png" alt="First-run setup wizard, step 1 of 6"><br><sub>First-run setup wizard</sub></td>
    <td width="50%"><img src="docs/screenshots/upazila-management.png" alt="Upazila Management with six Upazila cards and their counts"><br><sub>Upazila Management</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/generate-structure.png" alt="Generate Standard Structure dialog previewing 5 Unions, 45 Wards and 45 Offices"><br><sub>Generate Standard Structure: preview before anything is written</sub></td>
    <td width="50%"><img src="docs/screenshots/tree-view.png" alt="Collapsible organization tree expanded down to the wards of one Union"><br><sub>Organization tree view</sub></td>
  </tr>
</table>

## Architecture

```mermaid
flowchart LR
    Browser["Browser<br/>React + TypeScript SPA"]
    CLI["./village CLI<br/>setup, start, stop, status, logs, doctor"]

    subgraph Process["One process, 127.0.0.1:8000"]
        direction TB
        Guard["Local-only middleware<br/>Host allowlist, same-origin writes, security headers"]
        API["FastAPI /api (uvicorn, 1 worker)<br/>session required unless allowlisted"]
        Static["Built frontend<br/>frontend/dist + SPA fallback"]
        Worker["Task worker + APScheduler<br/>schedules only create tasks"]
    end

    DB[("SQLite, WAL mode<br/>data/village.db")]
    Env["data/.env<br/>secrets, chmod 600"]
    Ollama["Ollama (optional)<br/>127.0.0.1:11434"]

    Browser -->|"HTTP + session cookie, SSE"| Guard
    Guard --> API
    Guard --> Static
    API -->|"SQLAlchemy 2, Alembic migrations"| DB
    Env -.->|"settings"| API
    Worker --> DB
    API -.->|"chat brain, opt-in"| Ollama
    CLI -->|"controls"| Process

    classDef optional stroke-dasharray: 5 5
    class Ollama optional
```

Key design decisions:

- **Local-first.** The server binds to `127.0.0.1` only, and the configuration rejects any
  non-loopback host. Your data stays in one SQLite file on your disk.
- **One process.** A single uvicorn worker serves the API and the built frontend. Nothing else to
  install, start or keep alive.
- **Alembic from day one.** Every schema change is a hand-written migration; `create_all()` is
  never used. The M2 migration was verified on a copy of a real M1 database before release.
- **Default-deny API.** Every `/api` route needs a session unless it is on a four-entry public
  allowlist. A test enumerates all routes, so a new unprotected route fails the build.
- **Secrets only in `data/.env`.** API keys never go into the database, the logs or an API response.
- **Works with no AI.** The app is fully usable without Ollama or any API key; Demo answers the
  chat and agent tasks without a key or a network call. The optional AI brain runs on this PC.

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2 (typed), Alembic, uvicorn |
| Database | SQLite in WAL mode with foreign keys on |
| Auth | argon2id (`argon2-cffi`), server-side sessions |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4, React Router, Lucide icons |
| Tests | pytest, Vitest + React Testing Library |
| Tooling | Bash CLI (`./village`), GitHub Actions |

## Quick start

For Ubuntu. Prerequisites:

- **Python 3.12+** with venv: `sudo apt install python3 python3-venv`
- **Node.js 20.19+** with npm (Node 22 LTS recommended; running the frontend tests needs 22.12+)

```bash
git clone https://github.com/abs-rio09/ai-agent-village.git
cd ai-agent-village
./village setup
./village start
```

Open <http://127.0.0.1:8000> and follow the setup wizard. `./village` never uses `sudo`; if
something is missing, `./village doctor` says what and prints the exact command to install it.

| Command | What it does |
| --- | --- |
| `./village setup` | Creates the venv, installs dependencies, creates `data/.env` once, migrates the database, builds the frontend. Safe to re-run. |
| `./village start` | Starts the server in the background and waits until it is healthy. |
| `./village stop` | Stops it (SIGTERM, then SIGKILL after 10 s). |
| `./village restart` | Stop, then start. |
| `./village status` | Running or stopped, PID, uptime, health. |
| `./village logs` | Last 100 log lines; `logs -f` follows. |
| `./village doctor` | PASS / WARN / FAIL environment checks. |
| `./village backup` | ⏳ Planned |
| `./village restore` | ⏳ Planned |

Port already taken? `VILLAGE_PORT=8010 ./village start`.

### Optional: a local AI brain with Ollama

Without this the chat runs in Demo mode, which needs nothing.

1. Install Ollama from <https://ollama.com/download> (Linux: their install script; it asks for
   your password, the village never does).
2. Get the small default model: `ollama pull qwen2.5:1.5b` (about 1 GB; fits on an 8 GB PC next
   to Chrome).
3. In the village: **Control Room → Settings → AI brain** → **Test connection** → choose
   **Ollama (local)**.
4. Ask the chat an open question; the answer carries the badge **Ollama · qwen2.5:1.5b (local)**.

If Ollama is stopped later, the chat says so and answers in Demo mode; `./village doctor` shows a
WARN line. Choose **Demo** in the same place to go back.

## Install it as an app (desktop and Android)

The Village is an installable Progressive Web App: in Chrome on Ubuntu choose **⋮ → "Install AI
Agent Village…"**. On an Android phone it is reached through [Tailscale](https://tailscale.com)
(`tailscale serve`, HTTPS, your own devices only) and installed from Chrome the same way, while
the server keeps listening on `127.0.0.1`.

Step-by-step guide: **[docs/MOBILE.md](docs/MOBILE.md)**.

> The PWA passed Chrome's installability check in a headless browser. Installing on a real
> desktop Chrome, Android and the Tailscale route are **not tested by Claude Code**.

## Security & privacy

- **Localhost only**: binds to `127.0.0.1` (`./village doctor` checks the listening socket); a
  Host-header allowlist blocks DNS rebinding, and state-changing requests must come from the same
  origin. `VILLAGE_ALLOWED_HOSTS` can name one more host, such as the PC's Tailscale name;
  forwarded headers are believed only from a proxy on this PC and only for an allowed host.
- **Passwords** are hashed with argon2id. Validation errors never echo the rejected input.
- **Sessions**: `HttpOnly`, `SameSite=Strict` cookie (also `Secure` over HTTPS); only the SHA-256
  of the token is stored. **Devices & sessions** lists every logged-in device and can revoke one
  or all others; a revoked device gets 401 on its next request.
- **Login lockout**: 5 failed attempts per username lock it for 5 minutes. The count is kept in
  SQLite, so a restart does not reset it.
- **The service worker never caches `/api`**: only the built app shell is cached; no village data
  and no session is stored for offline use.
- **The AI brain is local**: Ollama is only ever called at `127.0.0.1:11434`, with no proxy; it
  gets read-only facts and cannot run tools or change anything.
- **Keys stay out of the database and logs**: an API key is written only to `data/.env`
  (mode 600) and is never returned by the API.
- **No agent shell access, by design**: the tool registry has no shell, terminal, free filesystem
  or network tool. Every tool call is checked against the agent's tools and permissions and
  written to the audit log; sensitive tools always wait for your approval.

This is a single-user tool for your own machine. It is served over plain HTTP on localhost and is
not meant to be exposed to a network. The only supported way to reach it from another device is
`tailscale serve` inside your own tailnet — never `tailscale funnel`, port forwarding or `0.0.0.0`.

## Testing

```bash
cd backend && ../.venv/bin/pytest    # backend
cd frontend && npm test              # frontend (Vitest, runs once)
cd frontend && npm run build         # type-check + production build
```

Current results (2026-12-01, after DEV-ROUTE-01): **pytest 569 passed, 1 skipped** (the skipped
test needs `shellcheck`) and **Vitest 264 passed**. Tests never touch the real database or
`data/.env`. The GitHub Actions workflow in [`ci.yml`](.github/workflows/ci.yml) runs both suites
and the build on every push and pull request.

## Project structure

```text
ai-agent-village/
├── village              # Bash CLI: setup, start, stop, restart, status, logs, doctor
├── backend/
│   ├── app/             # FastAPI app: main, config, db, models, security, api/ routers,
│   │                    #   tools/ (registry), approvals, audit, memory, scheduler, task_runner,
│   │                    #   central_manager, chat, ai/ (chat brain: Demo, Ollama, persona, facts)
│   ├── alembic/         # hand-written migrations (0001–0012)
│   └── tests/           # pytest; every test gets a temp DB and a temp .env
├── frontend/
│   └── src/             # React app: pages/, components/, typed API client, tests
├── docs/
│   ├── SPEC.md          # feature specification
│   ├── ASSISTANT.md     # Spec v2 (chat-first); wins over SPEC.md where they differ
│   ├── DECISIONS.md     # the fixed decisions and the choices made while building
│   ├── MOBILE.md        # install as an app on desktop and Android (Tailscale)
│   └── screenshots/
├── data/                # village.db and .env (git-ignored)
├── logs/  run/          # log file and PID file (git-ignored)
├── CLAUDE.md            # project rules for the AI coding assistant
├── CHANGELOG.md         # one line per piece of work, with its commit
└── PROGRESS.md          # honest status log, updated every session
```

## Roadmap

The village is **chat-first** ([`docs/ASSISTANT.md`](docs/ASSISTANT.md)). The order is M6 Chat
Home (built), M7 AI Brain (Ollama built; Claude API later), M8 Voice, M9 Suggestions, M10
Documents, M11 Commerce, M12 Operations and M13 Messenger. Of M10, only document upload, storage
and text extraction exist; M8, M9 and M11–M13 are not started. Next up: due dates, "mark done"
and a reminder notification for tasks.

## How it was built

I designed and directed this project; the code was implemented with
[Claude Code](https://claude.com/claude-code). I wrote the specification
([`docs/SPEC.md`](docs/SPEC.md)), fixed the technical decisions ([`CLAUDE.md`](CLAUDE.md)), wrote
a prompt for each milestone, and reviewed and tested the result after each one before moving on.
[`PROGRESS.md`](PROGRESS.md) records what was actually run and tested, and what was not.

## Author

**Abu Bakkar Siddik (Rio)**, CSE student, Green University of Bangladesh.
GitHub: [@abs-rio09](https://github.com/abs-rio09)

## License

[MIT](LICENSE) © 2026 Abu Bakkar Siddik
