# PROGRESS

## Morning report (DEV-LONG-01, 2026-12-01, owner away)
**All 9 tasks done**, one commit each, all pushed (details: "Long-run log (DEV-LONG-01)"): WORK-01 agents work with Ollama `273654c` ·
UX-02 hide unbuilt pages `a13a273` (CI 46572950561, also covers WORK-01) · WORK-02 Save as note / .md `fdd4ecd` (46573580691) ·
WORK-03 recurring reminders `3bf72b8` (46575457719) · WORK-04 reason + Retry `2889cdc` (46576446632) · M9-A daily brief `55f1220` ·
M9-B remember/forget `e6f8d5e` · M9-C 👍/👎 + export `e946435` (46578178183 covers M9-A/B/C; each commit also tested locally) ·
QA-02 10/10 after a fix `78ea8ce` (46579211287). Tests: pytest 706 passed + 1 skipped, Vitest 291, build OK. Migrations **0015, 0016**.
Live village: stopped once, DB backed up to `data/village-backup-20261201-pre0015.db`, setup → 0016, started; `./village doctor`
**no failures**. Today's brief was skipped (nothing open) → the first card comes at 08:00 when there is something to say.
**Please check in the browser** (none of it was clicked in a real browser — Vitest + API + real model only): (1) Settings: sidebar
has no "M…" pages; "Show upcoming features" brings them back; Daily brief time; Feedback & ideas → Export .md. (2) Chat "@Study Assistant
Mina make a week plan" → ~30 s → Result block: Save as note, Download .md, 👍/👎. (3) "remind me every 5 minutes to stretch" →
Schedules (reminder badge) → ⏰ in ~5 min → Pause / Delete. (4) "remember that …", ask about it, "forget …" → "yes". (5) Retry on a FAILED card.
**Decisions needed:** #5 one Ollama switch for all agents · #6 personal memories in VILLAGE scope · #7 brief in its own chat ·
#8 old reminder occurrences CANCELLED · plus #1–4 from before (Node 20/22, ward names, `report` keyword, open tasks by rule).

## Morning report (DEV-NIGHT-02, 2026-12-01/02) — previous run
**All 8 tasks done, each committed, pushed and CI-green** (details: "Night log (DEV-NIGHT-02)"):
OPS-01 per-instance PID file `8119959` (CI 46491945132) · TASK-01 due dates + Mark done `25e0d68` (46493444495) ·
TASK-02 reminders at due time `cc83f31` (46495131094) · CHAT-01 long-chat fitting `5cc7289` (46496548668) ·
UX-01 chips/thinking/card buttons `063c7ce` (46497346934) · PERF-01 warm-up, first word 5.4 s → 0.6 s `7856533`
(46499471017) · ROUTE-02 ties never by list order `856b358` (46500446056) · QA-01 15/15 + due-date fix `cb19560` (46502581233).
Tests now: pytest 642 passed + 1 skipped, Vitest 277, build OK. Migrations **0013, 0014** (task.due_at, reminded_at).
Live village: restarted once at the end (setup → 0014), `./village doctor` **no failures**.
**Please check in the browser:** (1) chat empty page: 4 chips, "thinking…" dots; (2) "remind me to stretch in 2
minutes" → wait: toast with Done / Snooze 10 min, chat card "⏰ Reminder", and click "Desktop alerts" once for the
browser notification — toast/notification were **never seen in a real browser** (Vitest only); (3) Task Center:
Due row + Mark done; (4) "what is due today?".
**Owner tested live on 2026-12-01:** reminders fire at the due time, and Done works. The owner did not report on
the rest (chips, "thinking…" dots, Snooze, "Desktop alerts", Task Center Due row, "what is due today?"), so those
are still unconfirmed. An assistant browser check on a scratch server was abandoned because the Chrome extension
kept losing its tab.
**Decisions needed:** "What tasks are open?" by rule? (new #4); `report` keyword (#3, reworded); Node 20/22; ward names.

## Status (corrected 2026-11-29 from the owner's tracker)
This header was stale; it now follows the owner's own tracker (given in the DEV-NIGHT-01 brief).

| Item | Status |
| --- | --- |
| **M1 — Foundation** | **Accepted by the owner.** |
| **M2 — Organization** | **Accepted by the owner on 2026-11-15.** |
| **M3 — Agents & Tasks** | **Accepted by the owner** (owner verified checks 1–5). |
| **M4 — Control** | **Accepted by the owner on 2026-11-16.** |
| **M5 — Dashboard & Map** | **Accepted by the owner on 2026-11-17.** |
| **DEV-M5-FIX-01** — live updates over SSE + map labels | Built and **pushed** (5ef5a1f, 5a24b20). **Owner live check still pending.** |
| **DEV-APP-01** — installable app (PWA) + Tailscale | Built. **Partly NOT owner-tested** (real Chrome install, Android, Tailscale). |
| **DEV-DOCS-01** — README, screenshots, license, CI | Done. |
| **7c525ab "M6 Part A: documents"** | Stays as is. Under v2 (D-V2-01) it counts as **M10 Part A**. Not reverted; Parts B/C not started. |
| **DEV-DOCS-02** — v2 chat-first spec (ec23c1e) | Done: `docs/ASSISTANT.md`, D-V2-01..04. D-AI-01 revised 2026-11-30: Ollama (local), opt-in. |
| **M6 Chat A** — conversations + Demo streaming API | Committed and pushed. Migration **0011**. Owner tested chat in Demo mode (2026-11-29). |
| **M6 Chat B** — chat home page + Control Room nav | Committed and pushed. Owner tested chat in Demo mode (2026-11-29). |
| **M6 Chat C** — tasks, approvals and @mentions from chat | Committed and pushed. Owner tested chat in Demo mode (2026-11-29). |
| **M7 — AI Brain** (DEV-M7-A → B → C) | The first cloud brain (M7-A) was **replaced** by the local **Ollama** brain (M7-B, migration **0012**; real Test connection OK, qwen2.5:1.5b, 5.3 s). M7-C: the brain reads read-only village facts (tasks, approvals, agents, schedules); live since the owner's `./village restart`. **Owner check pending** (see "How to test Ollama"). |
| **DEV-UI-01** — Claude-style chat home layout (frontend only) | Committed. Checked by the assistant in headless Chromium (1280 px, 390 px). **Owner look pending.** |
| **DEV-UI-02** — stale offline banner + header brain pill (frontend only) | Committed. Vitest + headless check by the assistant. **Owner look pending.** |
| **DEV-ROUTE-01** — work never fails for missing keywords | Committed. Reminders and unroutable work are kept open by the Central Manager; AI pick with Ollama. Real check on a scratch server. **Owner check pending.** |
| **DEV-WRAP-01** — docs match the code (README, CHANGELOG, PROGRESS, DECISIONS) | Docs only, 2026-12-01. See "DEV-WRAP-01". |
| **DEV-NIGHT-02** — due dates, reminders, chat UX, warm-up, routing ties, chat QA | Pushed, CI green. **Owner tested live on 2026-12-01: reminders fire at due time, Done works.** Other new screens not yet owner-confirmed (see morning report). |
| **DEV-LONG-01** — agents work with Ollama, hide unbuilt pages, keep results, recurring reminders, Retry, daily brief, remember/forget, 👍/👎 + export, real-work QA | Pushed, CI green, live at **0016** (doctor no failures). **Not checked in a browser; owner check pending** (see morning report). |

`origin/main` follows `main`: every session's work is pushed (the latest commit and CI run are
under "Last session"). GitHub CI runs on every push.

The details of each milestone are below under "Done". Older lines further down that say "not yet
accepted" or "not pushed" are history from the session that wrote them.

## Roadmap (v2, D-V2-01)
The old plan (M6 Documents, M7 Commerce, M8 Reports/Settings/Backup, M9 AI providers + chat) is
replaced by this order. Nothing below is built unless it says so.

| Milestone | Scope | Status |
| --- | --- | --- |
| M1–M5 | Foundation, Organization, Agents & Tasks, Control, Dashboard & Map | **Accepted by the owner** (see "Done") |
| **M6** | Chat Home: chat as the home page, existing pages under "Control Room" | Parts A, B, C pushed; owner tested chat in Demo mode (open questions need M7) |
| **M7** | AI Brain: provider interface (Demo / Ollama local; Claude API later) — D-AI-01 revised | Part A (interface), Part B (Ollama brain) and C (read-only village facts: tasks, approvals, agents, schedules) built. Memories / documents not given to the brain |
| **M8** | Voice: push-to-talk, local speech-to-text, browser text-to-speech | Not started |
| **M9** | Suggestions: inbox, daily brief, feedback, "remember this" | Not started |
| **M10** | Documents (**moved from the old M6**) | Part A (upload, storage, text extraction) built as DEV-M6-A; search, notes, summaries, Document Manager, PDF reports not started |
| **M11** | Commerce | Not started |
| **M12** | Operations | Not started |
| **M13** | Messenger | Not started |

## Done
### M1 Part A — scaffold, backend core, `./village` CLI
- Project layout, `.gitignore`, `backend/requirements.txt` (installs on Python 3.14.4;
  argon2-cffi 25.1.0 has a 3.14 wheel, so no bcrypt fallback was needed).
- `config.py`: pydantic-settings, prefix `VILLAGE_`, reads `data/.env`; loopback-only host
  validation; `secret_key` required; `demo_mode` = no Anthropic key.
- `db.py`: SQLite engine with `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000` on every
  connection; `Base`, session factory, `get_session` dependency.
- Alembic from day one; migration `0001` creates and seeds `app_meta`.
- `GET /api/health` (returns 503 + `db_ok:false` if the database is not migrated).
- `./village` CLI: setup, start, stop, restart, status, logs, doctor; backup/restore placeholders.
  Verified by hand on a scratch DB and port 8011: setup twice, start, refuse second start,
  status, restart, logs, stop, stale-PID cleanup.
- Tests: 24 passed, 1 skipped (shellcheck is not installed on this PC).

### M1 Part B — admin auth + first-run wizard API
- Migration `0002`: `village`, `admin_user`, `session` (also bumps `app_meta.schema_version` to 2).
- `security.py`: argon2id password hashing; session token = `secrets.token_urlsafe(32)`, only its
  sha256 is stored; cookie `village_session` (HttpOnly, SameSite=Strict, Path=/, 7 days, not
  Secure); in-memory login lockout (5 failures / 5 min per username → 429 with Retry-After).
- Endpoints: `GET /api/setup/status`, `POST /api/setup` (one transaction; 409 on a second run),
  `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET /api/village`.
- `/api` is default-deny: a router-level guard requires a session for everything except
  health, setup/status, setup and auth/login. A test enumerates all routes to enforce this.
- The Anthropic key from the wizard goes to `data/.env` only (atomic write, mode 600), is reported
  as "saved, not tested", and is never tested, stored in the DB, logged, or returned.
- Extra hardening (not in the brief, small): validation errors no longer echo the rejected input
  (FastAPI's default would have returned a bad password/API key in the 422 body); Host-header
  allowlist (DNS rebinding) and a same-origin check on state-changing `/api` calls (other local
  apps on other ports are "same-site", so SameSite=Strict alone does not stop them).
- Tests: 65 passed, 1 skipped (shellcheck). Also smoke-tested against a real server on a scratch
  DB/.env/port: setup → 409 on repeat → logout → restart → login; grep confirmed that neither the
  API key nor the password appears in the log or the database files.

### M1 Part C — React shell + wizard UI, served by FastAPI
- `frontend/`: Vite 8 + React 19 + TypeScript 7 + Tailwind 4 + Lucide + React Router 8;
  `package-lock.json` committed; dev server proxies `/api` to 127.0.0.1:8000; build → `frontend/dist`.
- FastAPI serves `frontend/dist`: static files, SPA fallback for non-`/api` paths, JSON 404 for
  unknown `/api` paths, and a "run ./village setup" page (503) when the build is missing.
- Routing: setup not done → `/setup`; not logged in → `/login`; otherwise the app shell.
- `/setup` wizard, 6 steps with Back/Next, client-side validation, password strength hint, server
  errors mapped back to the right step. `/login` page.
- App shell: dark "village control center" look, sidebar with the 22 pages of SPEC §13 in 8 groups;
  21 unbuilt pages show "Coming in M<n>" and no data. Top bar: village name, AI mode badge
  (Demo / Ollama: not tested / Anthropic: not tested), logout.
- Overview shows only real backend data (`/api/village`, `/api/health`) plus a clock in the
  village timezone. No statistics.
- Typed API client (`src/api.ts`): `credentials: 'include'`, 401 → `/login`.
- Tests: Vitest + RTL 28 passed; pytest 82 passed, 1 skipped (shellcheck). `npm run build` succeeds.
- Verified in a real (headless) browser against a scratch DB/.env on port 8011: empty-form and
  password-mismatch blocking, full wizard with an Anthropic key (fake), dashboard, a "Coming in M4"
  page, logout, wrong-password error, login, and still logged in with data intact after
  `./village restart`. Afterwards the key and password were in neither the log nor the DB files.
- Final check: `setup` ×2, `doctor`, `start`, `status`, health, `/` → 200, `restart`, `stop`,
  `status` all passed with `VILLAGE_DB_PATH=/tmp/village-m1.db` on port 8010
  (`VILLAGE_PORT=8010`).
- Acceptance on port 8000: done by the owner (wizard, dashboard, restart persistence,
  logout/login) after the `api-gateway` Docker container that held the port was stopped and its
  auto-restart disabled.

### M2 Part A — organization backend
- Migration `0003`: `upazila_template`, `union_template`, `ward_template`, `upazila`,
  `union_unit` ("union" is an SQL keyword), `ward`, `office`. Every foreign key down the
  hierarchy is `ON DELETE CASCADE`; all tables have `created_at`/`updated_at`. `office` has a
  CHECK (`ward` needs a ward, `central` must not have one) and a partial unique index that allows
  only one central office. `app_meta.schema_version` = 3.
- Seeded in the migration: the 6 Upazila templates (SPEC §5) with 5 Union names each (SPEC §11),
  a ward set per template, and the one Central Administration office. Study uses the 9 ward
  responsibilities from SPEC §11 (as both ward name and responsibility). No Upazila, Union or Ward
  is seeded: structure is generated on demand only, never at setup.
- **[owner to supply ward names for Business/Career/Research/Project/Personal]** — the SPEC has
  no ward list for these five templates, so they are seeded as "Ward 1".."Ward 9" with an empty
  responsibility. They can be filled in from the Templates editor (Part B) without code.
- Templates are editable without code: `GET /api/templates`, `PATCH /api/templates/{key}`,
  `PATCH /api/templates/unions/{id}`, `PATCH /api/templates/wards/{id}`. Edits affect future
  generation only (existing units are copies).
- CRUD: `/api/upazilas`, `/api/upazilas/{id}`, `/api/upazilas/{id}/unions`, `/api/unions/{id}`,
  `/api/unions/{id}/wards` (POST adds the next ward number and its office), `/api/wards/{id}`,
  `/api/offices/{id}`, `GET /api/offices/central`. Names are trimmed, 1–80 characters; duplicate
  name → 409; missing parent → 404. Edits use `PATCH`.
- Deletes cascade and need the body `{"confirm_name": "<exact name>"}` (otherwise 400). A
  `TODO(M3)` comment marks where deleting units that still have agents must be blocked.
- `POST /api/upazilas/standard` (one Upazila per template, skips existing names),
  `POST /api/upazilas/{id}/generate-standard` (missing template Unions + their wards + one office
  per ward, in one transaction; second run creates 0) and `GET .../generate-standard/preview`
  (same counts, no writes). 400 when the Upazila has no template. Counts come from the template
  rows; nothing is hardcoded.
- `GET /api/org/tree` (nested tree with counts, 5 queries whatever the size) and
  `GET /api/stats/overview` (real counts: upazilas, unions, wards, offices, ward_offices — no
  agent or task numbers).
- Choices made that the brief left open:
  - A ward added by hand also gets its office (there is no "create office" endpoint, and the
    Ward & Office page needs every ward to have one). Office name = "<ward name> Office".
  - Renaming a ward also renames its office while the office still has that automatic name; an
    office renamed by hand is left alone.
  - `offices` in the stats counts every office row, so it includes Central Administration
    (Study generated → 46); `ward_offices` is the number without it (45).
  - Template descriptions are seeded empty (the SPEC gives none).
- Tests: pytest 121 passed, 1 skipped (shellcheck). New in `tests/test_m2_org.py` (39 tests): seed
  names vs SPEC, CRUD, 409/404/422, delete confirmation and cascades, generation (5/45/45, wards
  1..9, idempotent, one transaction — a forced failure midway leaves nothing), edited templates used
  by the next generation only, stats vs DB, tree counts, no query-per-node, 401 on every new route,
  upgrade 0002→0003 keeps data, models match migrations, parallel requests do not duplicate.

### M2 Part B — organization frontend
- The three "Coming in M2" pages are real now (`frontend/src/pages/Upazilas.tsx`, `Unions.tsx`,
  `Wards.tsx`, `TemplatesPanel.tsx`; shared pieces in `components/org.tsx`, `Dialog.tsx`,
  `OrgTreeView.tsx`). All data comes from `/api/org/tree`, `/api/templates` and the CRUD endpoints.
- **Upazila Management**: cards (name, icon, template, union/ward/office counts), create/edit/delete,
  "Create the N standard Upazilas" (shown only while none exist; N = number of templates, not a
  hardcoded 6), and "Generate Standard Structure" on every Upazila that has a template. Generate
  opens a dialog with the preview counts → Confirm → the counts the server really created.
  Three tabs: Upazilas, Tree view, Templates.
- **Union Management**: pick an Upazila → its Unions with ward/office counts; create/edit/delete.
- **Ward & Office Management**: pick an Upazila and Union → grid of wards (number, name,
  responsibility, office name); inline edit of ward name, responsibility and office name;
  "Add ward" (next number, opens in edit mode); delete; plus a panel to rename the Central
  Administration office.
- **Templates** tab: edit a template's name, its Union names and its ward names/responsibilities.
  Only changed fields are sent. A note says the change applies to future generation only.
- Breadcrumbs (Village › Upazila › Union › Ward) on all three pages, and a collapsible tree view
  (nested lists, buttons with `aria-expanded`, Expand all / Collapse all) whose nodes link to the
  page that manages them. It lives in the "Tree view" tab of Upazila Management until the map (M5).
- Every delete uses a dialog where the exact name must be typed; the dialog says what goes with it
  ("5 Unions, 45 Wards and 45 Offices"). Server errors (409 duplicate name, etc.) are shown in the
  dialog or page.
- Overview: four real counts from `/api/stats/overview` (Upazilas, Unions, Wards, Offices). No
  numbers at all for agents or tasks; the text says they arrive in M3/M4.
- Sidebar: the three Administration pages no longer carry an "M2" badge (`BUILT_MILESTONE = 2` in
  `nav.ts`).
- Bug found and fixed during the browser check: dialogs were rendered inside the animated page
  wrapper, whose CSS transform confined the "fixed" backdrop to the page area and left the panel
  see-through. Dialogs are now rendered in a portal on `<body>` with an opaque panel (regression
  test added).
- Tests: Vitest + RTL 51 passed (20 new in `src/test/org.test.tsx`, 3 new in `app.test.tsx`):
  create-Upazila validation, 409 shown, standard-Upazilas button, generate preview → result,
  delete blocked until the typed name matches, tree expand/collapse, breadcrumbs, union and ward
  CRUD, inline edit sends only what changed, template save, overview counts. pytest 121 passed,
  1 skipped (shellcheck). `tsc --noEmit` and `vite build` succeed.

### M2 final check (run by the assistant, 2026-11-12)
- Never touched `data/village.db`, `data/.env`, `frontend/dist` or port 8000 (the owner's live
  village kept running the whole time; its PID and the DB file's modification time are unchanged).
- Upgrade on real data: a read-only copy of `data/village.db` was upgraded 0002 → 0003. The
  `village`, `admin_user` and `session` rows are byte-identical before and after (same content
  hash); 6 templates, 30 union templates, 54 ward templates and 1 central office were added;
  `integrity_check` and `foreign_key_check` are ok.
- Real server on `VILLAGE_DB_PATH=/tmp/village-m2.db VILLAGE_PORT=8012` with a scratch `.env` and a
  scratch frontend build. With curl: every new route 401 without a session; setup creates no
  structure; `/upazilas/standard` creates 6 then 0; generate on Study previews and creates
  5/45/45, then 0 (skipped 5); wards 1..9 with the SPEC names; duplicate name 409; delete without
  or with a wrong name 400, with the exact name 200 and cascading; cross-origin write 403.
- Real (headless) browser on that server: login → empty state → "Create the 6 standard
  Upazilas" → generate Study (preview 5/45/45 → result 5/45/45 → second run "Nothing to create")
  → tree expand → breadcrumbs → create/rename/delete an Upazila, Unions and Wards → inline ward
  and office edit → central office rename → template edit used by the next generation (and Study,
  generated earlier, unchanged) → cascade delete of Study → Overview counts equal to the API.
  Data survived a server restart. No tracebacks in the server log.
- Deviations from the brief's wording, on purpose:
  - The temp server was started with `python -m app.main`, not `./village start`: the CLI has one
    PID file (`run/village.pid`) and it belongs to the live village.
  - `npm run build` itself was not run, because it would have replaced `frontend/dist` under the
    running live server. Its two steps were run instead (`tsc --noEmit`, then `vite build` into
    a scratch folder). `./village setup` does the real build.

### DEV-DOCS-01 — README, screenshots, license, CI (2026-11-12, no app changes)
- `README.md` (GitHub-flavoured, 246 lines): tagline, badges (no CI badge), hero screenshot, status
  table M1–M9, working features (M1 + M2 only), screenshot grid, Mermaid architecture diagram,
  tech stack, quick start, `./village` command table, security, testing, structure, roadmap,
  how it was built, author, license. Every image and link target exists; the Mermaid block was
  parsed and rendered with Mermaid 11.4.1 in a headless browser (GitHub's own renderer was not
  tested).
- `LICENSE`: MIT, copyright 2026 Abu Bakkar Siddik.
- `docs/screenshots/` — five real 1440×900 screenshots (175–260 KB each): `overview.png`,
  `setup-wizard.png`, `upazila-management.png`, `generate-structure.png`, `tree-view.png`. Taken
  in a headless browser against a server on port 8013 with `VILLAGE_DB_PATH=/tmp/village-shots.db`,
  a scratch `.env` and a scratch frontend build. The village was created through the real wizard
  ("Demo Village", "Demo Chairman", user "demo"), then the standard Upazilas and the Study
  structure were generated through the UI. The temp database was deleted afterwards.
- `.github/workflows/ci.yml` — on push and pull request, `ubuntu-latest`, no secrets:
  backend (Python 3.12: `pip install -r backend/requirements.txt`, `pytest`), frontend (Node 22:
  `npm ci`, `npm test`, `npm run build`) and a build-only job on Node 20.
- Local dry run of exactly those commands in a clean export of the commit, with interpreters
  downloaded into a scratch folder (nothing installed system-wide):
  - Python 3.12.16: pytest **121 passed, 1 skipped** without shellcheck; **122 passed** with
    shellcheck 0.11.0 on the PATH (GitHub's runner has shellcheck, so the test will run there).
  - Node 22.23.5: `npm ci`, Vitest **51 passed**, `npm run build` ok.
  - Node 20.20.2: `npm ci` (engine warnings) and `npm run build` ok; **`npm test` fails**
    (see "Broken & known issues").
- `.gitignore`: added `.env`, `.env.*`, `data/.env*` (the temp files written while a key is being
  saved were not covered), `*.log`, `*.pid`, `coverage/`, `.coverage`, `.playwright-mcp/`,
  `.DS_Store`. `git ls-files | grep -E '\.env|\.db|\.log|\.pid'` prints nothing.
- Secret scan of tracked files: no real keys, no email addresses, no `/home/...` paths, no phone
  numbers. Hits that are intentional: fake `sk-ant-...TESTKEY...` strings and test passwords in the
  test files; the PC's CPU model in `CLAUDE.md` and `docs/SPEC.md`. Commits are authored with a
  GitHub no-reply address.
- Milestone plan used in the README: M1–M8 as already recorded here, plus **M9 = background
  automation (scheduler, persistent queue, restart recovery) and release hardening**. M9 is the
  assistant's assumption — the brief asked for M1–M9 but nothing in the repo defined M9. It is
  the part of the SPEC (§9) that M3–M8 did not cover.

### M2 fix: max 9 wards (DEV-M2-FIX-01, 2026-11-15)
- One constant, `MAX_WARDS_PER_UNION = 9`, in the new `backend/app/limits.py`. Every other place
  reads it; the frontend gets it from the API (`max_wards_per_union` in `GET /api/org/tree`,
  `max_wards` on every template in `GET /api/templates`) and never hard-codes 9.
- `POST /api/unions/{id}/wards` on a Union that already has 9 wards → **409** "A Union can have at
  most 9 wards. Delete a ward before adding another." The count (not the highest number) is
  limited, so after a delete the next ward is allowed again (it still gets the next number, e.g. 10).
  The check runs after the existing write lock on the Union, so parallel adds cannot pass it twice.
- Generation reads at most 9 ward rows per template (`LIMIT`), so a generated Union never gets more
  than 9 — tested with a 10th template row inserted directly into the database.
- New endpoint `PUT /api/templates/{key}/wards` `{"wards": [{name, responsibility}, …]}`: saves a
  template's whole default ward set (1–9 names; 10 or more, or none → **422**). Rows keep their id
  where the number stays; extra rows are added, missing ones removed. Only the template changes.
  It is session-protected (added to the route list in `test_every_m2_route_needs_a_session`).
  This endpoint is new: before, templates could only rename their 9 seeded wards, so "reject a
  template with more than 9 names on save" needed a way to save a ward set.
- Ward & Office Management: at 9 wards the "Add ward" button is replaced by the note "Maximum 9
  wards per Union"; with 8 or fewer the button is shown.
- Templates tab: each default ward row has a remove button (disabled for the last one), and an
  "Add ward name" button that is replaced by the same note at 9 rows. Plain renames still use the
  old per-ward `PATCH`; adding/removing rows saves the whole set with the new `PUT`.
- No migration, no change to existing data. A Union that already had more than 9 wards keeps them;
  it just cannot get more (the button is hidden and the API answers 409).
- Tests: pytest **128 passed, 1 skipped** (shellcheck not installed); 7 new tests in
  `backend/tests/test_m2_fix_max_wards.py`. Vitest **56 passed** (5 new; the existing "adds the
  next ward" test now starts from a Union with 8 wards, because 9 hides the button). `npm run
  build` ok, `bash -n village` ok. The Vitest run used Node 24.21.0.
- Checked on a real server (scratch DB + `.env`, port 8011, now stopped and the files only in the
  scratchpad): generate Study → 10th ward 409, tree reports 9, `PUT` with 10 names 422; the Ward
  page showed the note instead of the button (screenshot checked, then deleted). The Templates tab
  was **not** checked in a browser, only in Vitest.
- **The live village on port 8000 still runs the old code** — it was not restarted or rebuilt by
  the assistant. Run `./village stop && ./village setup && ./village start` to use the fix.

### M3 Part A — agent registry, templates, Demo provider (backend, 2026-11-15)
- Migration `0004_agents.py` (schema_version 4): `agent_template` and `agent`. An agent stores only
  `office_id`; its Upazila/Union/Ward are derived from the office in the API (`location`, `path`).
  One column beyond the brief's list: `agent.is_central_manager` with a partial unique index, so the
  database itself allows at most one Central Manager (same idea as the single central office).
- Seed (`backend/app/seed.py`, data in `backend/app/agent_catalog.py`): the 15 templates of SPEC §6
  and ONE "Central Manager" (Village Manager template) in Central Administration. It runs in
  migration 0004 and again at every app start (only if the `agent` table exists); it only inserts
  what is missing, never changes existing rows. The Doctor template says general information and
  wellness only, no diagnosis, no prescription; the Repair Technician template says approved tools
  only, no terminal access — and the tool catalogue has no shell/terminal/filesystem tool at all.
- Tools (10 keys, SPEC §8E) and permissions (9 keys, 4 marked sensitive) are a fixed catalogue in
  `agent_catalog.py`, served by `GET /api/agent-options` (an extra endpoint, needed for form
  labels). **They are stored on the agent but NOT enforced, and no tool is executable** — that is
  M4. `memory_config` and `working_schedule` are stored as `{}` and are read-only for now.
- API (session required): `GET /api/agent-templates`, `GET /api/agent-options`, `GET /api/agents`
  (`office_id`, `upazila_id`, `lifecycle` filters; one query), `POST /api/agents` (`template_id`,
  `display_name`, `office_id`; template defaults copied, optional overrides, `activate` default
  true), `GET/PATCH /api/agents/{id}`, `POST /api/agents/{id}/activate|pause|disable`,
  `DELETE /api/agents/{id}` (needs `{"confirm_name"}` like the org deletes).
- Central Manager: pause, disable, delete and moving it to another office → 409. It can be renamed.
- Deleting a Ward/Union/Upazila: the agents of the deleted offices are kept, get `office_id` NULL
  and are disabled (`agents_disabled` in the delete response). This replaces the `TODO(M3)` notes
  in `org.py` that planned a 409 instead. An agent without an office cannot be activated (409)
  until it is given a new office.
- Delete rule: in Part A no agent could have history yet; Part B made the "has history → 409,
  disable instead" rule real and tested it.
- Providers: `backend/app/providers/base.py` (`Provider`: `name`, `is_configured()`,
  `reply(agent, task) -> str`), `providers/demo.py` (fixed three-step outline per template, every
  reply starts with "[Demo]" and says no AI model was used; no network) and a registry that returns
  Demo for any unknown or unconfigured provider. **Only Demo exists**: an agent's `provider` can
  only be "demo"; Ollama and Anthropic are not implemented and were not contacted.
- `GET /api/stats/overview` now also returns `agents` and `active_agents`.
- Three M2 tests were adjusted because they pinned M2-only facts: "head is 0003" (now upgrades to
  0003 explicitly), "stats have no agent numbers" and "no routes other than M1/M2".
- Tests: pytest **165 passed, 1 skipped** (shellcheck); 37 new in `tests/test_m3_agents.py`
  (0003→0004→0003→0004 on a database with real M2 rows, seeding three times, CRUD, filters,
  lifecycle, Central Manager protection, office deletion at ward/union/upazila level, Demo
  provider with sockets blocked, 401 on all 10 routes). No frontend change in this part.

### M3 Part B — tasks, Central Manager routing, delegation (backend, 2026-11-15)
- Migration `0005_tasks.py` (schema_version 5): `task` (every SPEC §8B field, plus `depth` and
  `updated_at`) and `agent_message` (SPEC §8C). Nothing is seeded. CHECK constraints on status,
  priority (`low|normal|high`) and message type (`delegation|result`).
- Status rules: `backend/app/task_status.py` holds the 7 statuses and the one transition table.
  Every status change in the app goes through `task_runner.move_task`, which checks that table
  and only changes a task that still has the status the caller saw (so a cancel and the worker
  cannot overwrite each other). `WAITING_APPROVAL` exists in the table but nothing uses it (M4).
- Task runner (`backend/app/task_runner.py`): ONE daemon thread, started and stopped by the
  FastAPI lifespan, polling SQLite every 0.5 s, one step at a time (route a request / let an agent
  answer / collect the children into a report). `VILLAGE_TASK_WORKER=0` switches it off (the
  tests do that and run the queue themselves). On start, tasks left RUNNING go back to QUEUED with
  "Interrupted by a restart of the village; queued again." in `error`, and a re-queued request
  that already has child tasks is not delegated a second time. Runtime state: an agent is
  `working` while its task runs and `idle` after; the Central Manager is `waiting` while it waits
  for child tasks.
- Central Manager (`backend/app/central_manager.py`, keyword table in
  `backend/app/routing_keywords.py`): the request text is matched against the keywords of each
  Upazila's template plus the words of the Upazila's own name (Upazilas without a template: their
  name and Union names). Most hits wins. Then the ACTIVE agent of that Upazila whose role,
  description, Ward and Union share the most words with the request gets a child task (else the
  first active one). When the children are done the parent gets a report that starts with
  "[Demo] Central Manager report". No Upazila matched / no active agent → the parent is FAILED
  with a readable reason. The Central Manager never calls a provider for itself. Delegation depth
  is limited to 3; M3's own flow only ever uses depth 1 (the deeper levels are tested by calling
  `delegate` directly). **This is keyword matching, not understanding** — a request with no
  keyword fails, and a request with misleading words goes to the wrong Upazila.
- API (session required): `POST /api/tasks` (`title`, optional `description`, `priority`),
  `GET /api/tasks` (`status`, `agent_id`, `top_level`, `limit`), `GET /api/tasks/{id}` (children
  + messages of the whole tree), `POST /api/tasks/{id}/cancel` (cancels unfinished children too;
  409 when already finished).
- Agents: an agent with any task or message has `has_history: true` and its delete answers 409
  "…Disable it instead — its history is kept."
- Tests: pytest **259 passed, 1 skipped** (shellcheck); 94 new in `tests/test_m3_tasks.py`
  (49 of them are the transition table): 0003→0004→0005→0004→0003→head on a database with real
  rows, routing per Upazila (pure and through the API), failure reasons, paused/disabled agents,
  provider failure, depth limit, cancel (also while the agent is working), crash recovery, the
  real worker thread inside the app, priority, history, 401 on all 4 routes.
- Checked on a real server (scratch DB + `.env`, port 8013, started with `python -m app.main`,
  now stopped): Study structure generated, Study Assistant "Mina" created in Ward 1, "help me
  prepare for my exam" → child SUCCEEDED with a "[Demo]" reply → parent SUCCEEDED with the report,
  two messages; "hello there" → FAILED with the reason. No error in the server log.
- Not done / limits: one agent per request (no multi-agent coordination); no retry of failed
  tasks; no task deletion or clean-up of old tasks; providers other than Demo do not exist.

### M3 Part C — Agents & Tasks pages (frontend, 2026-11-15)
- `frontend/src/pages/Agents.tsx` (cards: SVG robot avatar by `avatar_key`, name, role, office
  path, lifecycle + runtime badges; Upazila filter through `GET /api/agents?upazila_id=`),
  `AgentWizard.tsx` at `/agents/new` (template → name → Office via Upazila → Union → Ward selects
  → responsibilities/instructions → tools & permissions with the note "not enforced yet … enforced
  in M4" → Save & activate), `AgentProfile.tsx` at `/agents/profile?id=` (edit, only changed
  fields are sent; Activate/Pause/Disable; Delete with typed name, the server's 409 reason is
  shown in the dialog, Delete is disabled when the agent has history; task history list),
  `Tasks.tsx` (Send to Central Manager box, request list with status badges, detail with routing
  result, child tasks, agent messages, final output, error, timestamps, Cancel).
  Shared pieces in `frontend/src/components/agents.tsx`. No image files are loaded.
- Polling: the Task Center asks again every 1.5 s only while a task is QUEUED/ASSIGNED/RUNNING and
  removes the timer when nothing is active. A new request can look QUEUED for up to 1.5 s.
- Sidebar: `BUILT_MILESTONE = 3`; Agent Management, Agent Profile and Task Center are live.
  **Assumption:** Agent Chat and AI Model Settings were not in the M3 brief, so `nav.ts` now shows
  them as "M4" — change it there if the plan differs. Overview has an Agents tile.
- Tests: Vitest **74 passed** (18 new in `agents.test.tsx` and `tasks.test.tsx`; 4 shell tests
  adjusted for the new sidebar and the Agents tile), run on Node 24.21.0. pytest unchanged:
  **259 passed, 1 skipped**. `tsc --noEmit` and `vite build` pass — **built into a scratch folder,
  not `frontend/dist`**, because the live village serves `frontend/dist`.
- End-to-end in a real browser (scratch DB/.env/build, port 8013, server stopped afterwards):
  logged in, created "Mina" (Study Assistant) with the wizard in Study Upazila › Academic
  Management › Ward 1, sent "help me prepare for my exam" → SUCCEEDED, routed to Study Upazila,
  child task SUCCEEDED with a "[Demo]" reply, parent report, two messages, "up to date".
- No `docs/02-DECISIONS` file exists in the repo; D-M3-02 and the routing rules were taken from
  the task brief.

### M3 follow-up — remaining browser checks, two fixes, README (2026-11-16)
- Second browser pass on the scratch server (same scratch DB, restarted first — agents, tasks and
  the login session were still there): Agent Management list; Upazila filter ("1 agent in Business
  Upazila"); profile Pause → paused/offline → a request then FAILED with "…has no active agent.
  (1 agent there is paused or disabled.)" shown under Error → Activate; edit role + Ward and save;
  Delete disabled for an agent with history; an agent without history deleted with its typed name.
  No browser console errors, no errors in the server log. Server stopped afterwards.
- Fixed, both found in that pass:
  - the profile's "Saved." confirmation never appeared (the settings form was recreated when the
    agent reloaded after a save); the form is now kept, and a Vitest assertion covers it;
  - at 420 px the agent cards overflowed sideways; the card grid now shrinks. Agent Profile,
    New agent and Task Center had no horizontal overflow at 420 px.
- README updated for M3 (status table, features, test counts, roadmap). Its Mermaid diagram and
  the screenshots were **not** changed: there is no M3 screenshot and the task worker is not in
  the diagram.
- Still not checked in a browser: the Cancel button (the Demo flow finishes in under a second,
  so there was nothing to cancel by hand; it is covered by pytest, including a cancel in the
  middle of the work, and by Vitest), and the drawer/other pages on small screens.
- Tests after the fixes: Vitest **74 passed**, pytest **259 passed, 1 skipped**, type-check and
  scratch build ok.

### APP-01 Part A — installable PWA and mobile layout (2026-11-16)
- One Progressive Web App, no Electron/Tauri/Capacitor/APK and no new dependency.
- `frontend/public/manifest.webmanifest` (name "AI Agent Village", short_name "Village",
  standalone, scope and start_url "/", dark theme/background `#060b0a`), icons 192, 512, a 512
  maskable and a 180 px apple-touch-icon. The icon is original: a village house that is also a
  robot face under a signal arc. Sources are `frontend/icon-src/*.svg`; the PNGs were rendered
  from them in Chrome (no SVG rasteriser is installed on this PC).
- `frontend/public/sw.js`, hand-written: precaches only the built shell (10 files: index.html, the
  hashed JS/CSS, icons, manifest, favicon, offline page), fetched without cookies. It returns
  without handling anything under `/api`, never writes to a cache at run time, and deletes caches
  of older versions on activate. A new version waits; the app shows "Update available — reload".
  `frontend/scripts/build-sw.mjs` (plain Node, runs at the end of `npm run build`) writes the
  precache list and a content-hash version into `dist/sw.js`.
  **Deviation to know:** `index.html` is in the precache as asked, but page navigations always go
  to the server first; the cached copy is not used to open the app. That is deliberate — the app
  is useless without the server, and it is what makes "offline → unreachable page" true.
  A navigation that fails, or gets 502/504 from a proxy, shows `offline.html` ("Village is
  unreachable — check that the PC is on and Tailscale is connected", no script, no data).
- FastAPI serves `/sw.js` as `text/javascript` and `/manifest.webmanifest` as
  `application/manifest+json`, both `Cache-Control: no-cache`; the CSP names `worker-src` and
  `manifest-src`. The service worker is registered in production builds only (not in `npm run dev`).
- Mobile layout (≤ 768 px, decided in JS with `matchMedia`, CSS variant `mobile:`): the sidebar
  and hamburger are replaced by a bottom bar — Overview, Tasks, Agents, More — and More opens the
  full 22-page menu as a sheet. Safe-area insets on the bar, header and sheet. Buttons, tabs and
  inputs inside pages are at least 44 px on a phone. Task Center: send form first, then the list;
  an opened task takes the whole screen with "Back to requests". Agent Profile: "Back to agents"
  and full-width lifecycle buttons. Above 768 px nothing changed (769–1023 px keeps the drawer).
- Header: connection indicator Online/Offline. Online = `/api/health` answered. It checks at once
  and every 30 s only while the page is visible, stops when hidden, and reacts to the browser's
  online/offline events. On a phone the AI-mode badge moved into the More sheet to make room.
- Login page: an "Install app" hint only when the browser fires `beforeinstallprompt`; "Not now"
  or dismissing the browser's prompt hides it for good (remembered in localStorage). The footer
  says "Local only · 127.0.0.1" on loopback and "Private access · <host>" otherwise.
- Also fixed while checking at 390 px: the Upazila cards overflowed sideways (pre-existing).
- Tests: Vitest **111 passed** (37 new in `pwa.test.tsx`: bottom bar, More sheet, 768/769 px,
  phone task view, connection states and polling start/stop, install hint, update toast, manifest,
  offline page, and the service worker run against fake `caches`/`fetch` — 8 `/api` requests are
  left alone, precache, old-cache removal, offline fallback). pytest **265 passed, 1 skipped**
  (6 new: content types, no-cache, icons really served at their stated sizes, a read of `sw.js`).
- Checked in a real (headless) Chrome against the scratch server on port 8013, 390 × 844:
  - Chrome's own `Page.getInstallabilityErrors` returned **no errors**, the manifest parsed with
    no errors, and Chrome fired `beforeinstallprompt` (its console said the banner was suppressed
    by the app). **The "Install app" menu entry itself and an installed window were not seen** —
    a headless browser has no such menu.
  - Service worker active and controlling; cache = exactly the 10 shell files; after visiting 11
    pages there was still nothing under `/api` in any cache.
  - A rebuild produced a new version: the toast appeared, "Reload" switched to the new cache and
    the old cache was deleted.
  - 11 pages at 390 px: no horizontal scroll, no button/input under 44 px.
  - Server stopped: indicator → Offline, a navigation showed the unreachable page, and
    `fetch('/api/health')` failed with a network error (not answered from a cache).
- `npm run build` itself was **not** run into `frontend/dist` (the live village serves that
  folder); the same three steps were run into a scratch folder. `./village setup` does the real one.
- **Not tested:** installing on Ubuntu Chrome by hand, anything on Android or iOS, the safe-area
  insets on a real notched phone, the login page and setup wizard at phone width in a browser.

### APP-01 Part B — Tailscale-ready remote access, devices & sessions, MOBILE.md (2026-11-16)
- `VILLAGE_ALLOWED_HOSTS` (comma list, default `127.0.0.1,localhost`). Loopback names are always
  accepted, so a wrong value cannot lock the owner out of the PC. Entries are normalised (a pasted
  `https://…/`, a port, a trailing dot or example brackets are removed); wildcards and invalid
  names are a configuration error. The Host allowlist uses it; every other Host still gets 400.
- Forwarded headers: `X-Forwarded-Host` and `X-Forwarded-Proto` are believed only when the TCP peer
  is 127.0.0.1/::1 AND the forwarded host is on the allowlist (a forwarded host that is not → 400).
  From any other peer they are ignored. The same-origin check compares `Origin` with that
  effective host. `uvicorn.run(proxy_headers=False)` — uvicorn would otherwise replace the client
  address with `X-Forwarded-For` and the peer check would be meaningless.
  **Assumption, not verified:** whether `tailscale serve` keeps the browser's Host header or
  sends `X-Forwarded-Host`. Both ways are handled and tested with imitated requests.
- Session cookie: `Secure` when the request arrived over HTTPS (trusted forwarded proto), always
  `HttpOnly` + `SameSite=Strict`; logout clears it with the same flags.
- Migration `0006_login_lockout_devices.py` (schema_version 6): table `login_failure`, columns
  `session.device_label` and `session.last_seen_at`. Existing sessions are kept (empty label,
  shown as "Unknown device").
- Login lockout now lives in SQLite: same limits (5 per 5 min per username → 429 + Retry-After).
  One behaviour detail changed: an attempt is counted BEFORE the password is checked and given
  back by a successful login, so parallel guesses cannot pass the limit together (tested: 12
  parallel wrong logins → exactly 5 × 401, 7 × 429). Old rows are pruned on every attempt.
- Sessions store a device label ("Chrome on Android", parsed from the User-Agent, which itself is
  not stored) and last-seen (written at most once a minute per session).
- API: `GET /api/auth/sessions`, `POST /api/auth/sessions/{id}/revoke`,
  `POST /api/auth/sessions/revoke-others`. A revoked session gets 401 on its next request. There
  is no audit log yet, so revokes and lockouts are written to the app log (logger `village.*`,
  now wired into `logs/village.log`) — never a token or its hash.
- UI: "Devices & sessions" on **Application Settings** (`/settings`, reachable from More on a
  phone): device, logged in, last seen, "This device", Revoke, "Log out all other devices".
  The rest of that page is still M8 and says so; the sidebar no longer shows "M8" for it
  (`builtEarly` in `nav.ts`).
- `./village doctor`: `bind:` (reads `/proc/net/tcp*` through `app/bindcheck.py`: PASS only when
  the port listens on loopback addresses, FAIL on anything else), `hosts:` (the effective
  `VILLAGE_ALLOWED_HOSTS`, naming a remote host if there is one) and `tailscale:` (INFO; only
  `command -v`, tailscale is never run).
- **Added beyond the brief:** `./village start` now refuses to start when the database is behind
  the code ("…is at revision 0005 but this version … needs 0006. Run: ./village setup"). Without
  it, `./village restart` after this update would start a server whose login fails. A
  `VILLAGE_PID_FILE` override was added so this can be tested without the live PID file.
- `docs/MOBILE.md` (desktop install, Tailscale on the PC, Android, limits, security) and a README
  section linking it. The Tailscale commands (`curl -fsSL https://tailscale.com/install.sh | sh`,
  `sudo tailscale up`, `tailscale serve --bg 8000`, `tailscale serve status`,
  `tailscale serve reset`, enabling HTTPS on the admin console's DNS page) were read from
  tailscale.com on 2026-11-16; **none of them was run** (Tailscale is not installed here).
  The guide warns that enabling HTTPS publishes the PC's Tailscale name in a public certificate
  log, and that the installed app does not start the server (the old
  `~/.local/share/applications/agent-village.desktop` launcher does; it was not touched).
- Tests: pytest **324 passed, 1 skipped** (59 new in `tests/test_app01_remote.py`; the in-memory
  limiter test was rewritten for the database version; the autouse limiter-reset fixture was
  removed because every test has its own database). Vitest **116 passed** (5 new in
  `settings.test.tsx`). Type-check and scratch build ok.
- Checked on a real server (scratch DB/.env/build, port 8013, stopped afterwards):
  - the scratch database was at 0005 with three live sessions → migrated to 0006, sessions kept;
  - default allowlist: `Host: my-pc.tail1234.ts.net` → 400, `X-Forwarded-Host: attacker.example`
    → 400; with the name allowlisted → 200, another `.ts.net` name → 400;
  - a login sent like the proxy would (Host = the name, `X-Forwarded-Proto: https`,
    `X-Forwarded-For: 100.x`, a phone User-Agent) → cookie `HttpOnly; SameSite=strict; Secure`,
    listed as "Chrome on Android"; a foreign `Origin` → 403; a plain local login → no `Secure`;
  - revoking that session from another one → its next request 401; the log line has no token;
  - five wrong passwords, server stopped and started → the right password still got 429 with
    `Retry-After: 298`;
  - `doctor` against that server: bind PASS (127.0.0.1 only), hosts with the remote name, tailscale
    INFO "not installed", migration at head (0006);
  - in headless Chrome at 390 px: Devices & sessions listed, Revoke → the other browser got 401,
    "Log out all other devices" → only "This device" left; login page 390 px wide, 44 px controls.
    A phone layout flaw of the device rows (name squeezed) was found there and fixed.
- **Not tested:** Tailscale itself, the real HTTPS address, a real phone, the `Secure` cookie in a
  real browser over HTTPS, "Private access · <host>" on the login page, the install hint on
  screen (it did not fire in the fresh browser context; covered by Vitest), `shellcheck` on the
  changed `village` script (not installed here; `bash -n` passes).

### M4 Part A — tool registry, permission checks, audit log (2026-11-16)
- **Tool registry** `backend/app/tools/` (`base.py` types + registry, `builtin.py` the tools,
  `calls.py` enforcement). 17 tools. Each has key, name, description, risk (READ / WRITE /
  SENSITIVE), required permission and a `run()` that receives only a `ToolContext` (agent, task,
  database session) — no path, no shell, no network.
  - Real, database-only: `task.create_child` (WRITE, needs "Delegate tasks"), `agent.request_info`
    (READ; records an `info_request` agent message — **agents do not answer such requests on their
    own yet**, the tool result says so), `org.read` (READ).
  - `memory.read` / `memory.write`: registered, answer "not available yet" until Part C.
  - SENSITIVE placeholders `message.send_external`, `file.delete`, `money.spend`,
    `marketing.publish`: **never executed in Part A** — the call is refused with "needs the
    Chairman's approval, and approvals are not available yet". Part B adds the approval flow.
  - The eight other M3 tools (documents, knowledge search, PDF, calendar, products, inventory,
    health check) are registered so they can stay assigned, but answer "not available yet"
    (planned M6–M8). Nothing is simulated.
- **Tool keys were renamed** to `area.verb` (`create_task` → `task.create_child`, `ask_agent` →
  `agent.request_info`, `read_documents` → `document.read`, …). The registry is now the only list
  of tools; `agent_catalog.py` keeps permissions and templates.
- **Enforcement**: `check_tool_use(agent, tool)` — denied when the agent is not ACTIVE, the tool is
  not assigned, or the permission is missing. `call_tool` is the only caller of a tool's `run()`
  and writes the audit entry. A provider reply may now ask for tools (`AgentReply.tool_calls`);
  the task runner runs them in order. **A refused or failed tool call fails the task** with the
  reason (the output so far is kept). The Central Manager's delegation goes through
  `task.create_child` too, so removing that tool or the "Delegate tasks" permission from the
  Central Manager makes every request fail with a readable reason.
- An agent that creates a child task stays RUNNING ("waiting") until the child is done, then its
  own reply plus the child's result becomes its output.
- **Audit log**: table `audit_log` + `backend/app/audit.py`. Written for tool allowed / denied /
  unavailable / error, a paused agent refusing work (`agent.work_denied`), agent created / updated
  (with the tools and permissions added or removed) / activated / paused / disabled / deleted
  (also when an Office is deleted), login, failed login, lockout, logout, session revoked, and the
  first-run setup. Append-only: no update/delete function or API, and two database triggers
  refuse UPDATE and DELETE. Details are cleaned (credential-like names dropped, key-like strings
  masked, long texts cut). A failed login never stores the typed username unless it is a real
  admin name; the same actor gets at most one failed-login entry a minute.
  "Settings changes": the only settings API that exists is the first-run setup and the session
  revokes — both are audited. There is no other settings API yet (M8).
- Migration `0007_tools_audit.py` (schema_version 7): `audit_log` + triggers, `agent_message.type`
  also allows `info_request`, tool keys renamed on agents and templates, templates get
  `memory.read`/`memory.write` (and `org.read` for the two manager templates). **Existing agents
  only get the rename — no agent is given a new tool by the migration.**
- API: `GET /api/tools`, `GET /api/audit` (`agent_id`, `task_id`, `action` = exact action or a
  group such as `tool`; `limit` ≤ 200, `offset`; returns `items`, `total`, `actions`).
  `GET /api/agent-options` now lists the registry and says `enforced: true`.
- Also done: `docs/DECISIONS.md` added; `nav.ts` marks AI Model Settings as M9; the agent forms
  say tools and permissions are enforced and tag unbuilt tools "not built yet".
- Fixed on the way: a circular import (`app.task_runner` ↔ `app.api`) that only showed when
  `app.task_runner` was imported first.
- Tests: pytest **349 passed, 1 skipped** (shellcheck); 25 new in `tests/test_m4_tools.py`
  (0006→0007→0006→head on M3-shaped data, registry, each denial rule, denied + audited, paused
  agent, messages and delegated tasks cannot grant tools, the real tools, unbuilt and sensitive
  tools never run, audit content, no secrets, append-only, API filters/paging, 401 without a
  session). Four older tests that pinned "head is 0006" / M3 tool keys were adjusted. Vitest
  **116 passed**; `tsc --noEmit` ok.
- Checked on a real server (scratch DB/.env, port 8013, stopped afterwards): setup, Study
  structure, a Study Assistant, the exam request SUCCEEDED, pause → next request FAILED, 401 on
  both new routes without a session, `/api/audit` listed setup, agent created, the Central
  Manager's `tool.allowed` and the pause. No error in the server log.
- **Not tested / not done in Part A:** nothing of this was looked at in a browser (there is no
  Audit Log page yet — Part B); `agent.request_info`, `org.read` and an agent's own
  `task.create_child` have no Demo phrase, so in the browser only the Central Manager's
  delegation produces tool events (they are covered by pytest with a scripted test provider).

### M4 Part B — approvals, Approval Center, Audit Log page (2026-11-16)
- Migration `0008_approvals.py` (schema_version 8): table `approval` — requesting agent, task,
  tool, arguments, requested action, reason, expected changes, risk information, status
  (`PENDING` / `APPROVED` / `REJECTED` / `CANCELLED`), `decided_at`, `decided_by`, a note, what the
  task still has to do afterwards (`continuation`), `executed_at` and `result`. The downgrade fails
  tasks that are still WAITING_APPROVAL (they could never be decided).
  **`CANCELLED` is a fourth status the brief did not list**: a request whose task was cancelled
  before a decision. Calling that "rejected" would put a decision in the record that nobody made.
- Flow (`backend/app/approvals.py`, `tools/calls.py`, `task_runner.py`): a SENSITIVE tool call is
  permission-checked as before, then only an approval request is written and the task moves to
  WAITING_APPROVAL (through `move_task`). **Approve** → task RUNNING → the worker carries out the
  approved call and then whatever the reply asked for after it. **Reject** → task FAILED with
  "'<tool>' was rejected by Chairman." (plus the note), and work it had handed on is cancelled.
  The agent is checked again when the approved call runs: paused or stripped of the tool in the
  meantime → not carried out, task FAILED. An approval is used exactly once (`executed_at`).
  A decision is one conditional UPDATE, so a second one answers **409**; six parallel decisions
  give exactly one 200 (tested).
- **What an approved SENSITIVE tool does: nothing outside the database.** The result is
  "approved — no external connector yet. Nothing was sent." (… "No file was deleted." / "No money
  was spent." / "Nothing was published."). The Approval Center says this on the page and in the
  confirm dialog.
- Restart: a WAITING_APPROVAL task just keeps waiting; a task approved right before a restart
  stays RUNNING and is resumed, so the Chairman is not asked twice.
- **Demo phrase to try it without an API key: `send message to customer`** (any "send (a|the)
  message|email|reply to <someone>" works). The Demo agent then asks for `message.send_external`.
  The agent needs the tool "Send external message" AND the permission "Send external messages";
  neither is a template default (sensitive things are never a default), so tick both on the
  agent's profile first. Without them the same request FAILS with the reason and a `tool.denied`
  audit entry — that is the enforcement of Part A, visible in the browser.
- API (session required): `GET /api/approvals?status=`, `GET /api/approvals/pending-count`,
  `GET /api/approvals/{id}`, `POST /api/approvals/{id}/approve`, `…/reject` (optional
  `{"note": "…"}`). Tasks carry `pending_approval_id` (their own open request or one of a task
  below them).
- Frontend: **Approval Center** (`pages/Approvals.tsx`): tabs Pending / Approved / Rejected /
  Withdrawn / All, one card per request with all §8F fields (requesting agent, requested action,
  reason, tool, expected changes, risk information) plus task, time, decision and result;
  Approve / Reject open a confirm dialog with an optional note; `/approvals?id=` shows one request.
  **Audit Log** (`pages/AuditLog.tsx`, new page `/audit`): table with Time / Who / Action / Agent /
  Task / Tool / Decision / Summary, filters (action or action group, agent #, task #, also from
  the address), 50 per page; on a phone a list of cards instead of the wide table.
  Sidebar: a count badge on "Approval Center" (on a phone on "More"), asked every 20 s while the
  app is visible and right after a decision. Task Center: "needs your approval" on the request,
  a notice with "Open approval request #n" in the task, and a link on the waiting child task.
- `nav.ts`: `BUILT_MILESTONE = 4`; the sidebar has 23 pages now (the SPEC's 22 + Audit Log).
  **Assumption:** Agent Chat and Communication History were on "M4" but are not in the M4 brief;
  they now say "M9" like AI Model Settings. Change it in `nav.ts` if the plan differs.
- Tests: pytest **366 passed, 1 skipped** (17 new in `tests/test_m4_approvals.py`: 0008 up/down,
  Demo phrase → WAITING_APPROVAL with every §8F field, approve → continues, reject → FAILED,
  double decision 409 in all four orders, parallel decisions, 401 / foreign Origin 403, no tool or
  no permission → no approval at all, agent paused after asking, cancel withdraws the request,
  several tools in one reply, bad arguments, restart). Vitest **133 passed** (17 new in
  `approvals.test.tsx`: the card's fields, confirm → POST with the note, reject, 409 shown, tabs,
  `?id=`, the badge on desktop and phone, the Task Center link, the audit table, its filters,
  paging and phone layout). `tsc --noEmit` and a scratch `vite build` + `build-sw` pass.
- Checked on a real server with curl (scratch DB migrated 0007 → 0008, port 8013, stopped
  afterwards): without the tool → FAILED "…is not assigned to 'Sumi'"; with tool + permission →
  request RUNNING with `pending_approval_id`, count 1; approve without a session 401; approve →
  "approved — no external connector yet. Nothing was sent." and the task SUCCEEDED; second
  decision 409; reject → FAILED "…was rejected by Chairman."; the four approval events in
  `/api/audit`. No traceback in the server log.
- **Not tested in Part B:** the two pages in a real browser (done in the M4 final check — see
  there), and a phone.

### M4 Part C — memory scopes and scheduler (2026-11-16)
- Migration `0009_memory_schedules.py` (schema_version 9): `memory`, `task_context`, `schedule`,
  `schedule_run`, APScheduler's own `apscheduler_jobs` (created by the migration with the columns
  APScheduler 3.x uses, so the schema still only changes through Alembic) and a new column
  `task.kind` (`request` / `delegated` / `scheduled` / `daily_report` / `health_check`).
  `task.kind` is added and removed with plain `ALTER TABLE`, **never with a table rebuild**: a
  rebuild drops the old `task` table and, with foreign keys on, that deletes its messages and
  approvals (tested: they survive the downgrade).
- **Memory** (`backend/app/memory.py`), three scopes:

  | scope | an agent may read | an agent may write |
  |---|---|---|
  | VILLAGE | with "Read village memory" | with "Write village memory" |
  | UPAZILA | its OWN Upazila, with "Read Upazila memory" | its OWN Upazila, with "Write Upazila memory" |
  | AGENT | its OWN notes, always | its OWN notes, with "Keep its own notes" |

  "Write Upazila memory" and "Write village memory" are two new permissions (no template has
  them by default). An agent in Central Administration has no Upazila memory. The tools have no
  argument to name another agent or Upazila. **Deviation from the brief's wording:** the brief
  lets an agent read its own Upazila without condition; the permission "Read Upazila memory"
  already existed since M3 and is on every template except the Village Manager, so it is
  enforced rather than left as a tick box that does nothing.
- `memory.read` / `memory.write` are real tools now. A refusal by a scope rule is audited as
  `tool.denied`, like any other refusal.
- **Customer data never goes into VILLAGE memory.** A memory is flagged when its writer says so or
  when the text holds an e-mail address or a phone number (9 or more digits). Flagged + VILLAGE
  is refused for agents AND for the Chairman (create and edit), and a CHECK constraint refuses it
  in the database too. **The detection is a simple pattern, not understanding**: a customer's
  name or address alone is not recognised unless the writer ticks the flag.
- **Task context**: `memory.write` / `memory.read` with scope `task` keep working notes of one
  task (at most 20). They are deleted when the task reaches SUCCEEDED, FAILED or CANCELLED (in
  `move_task`), and are kept while it waits for an approval.
- Demo phrases (no API key): **`remember that my exam is on Friday`** → the agent saves it to
  its own notes; **`what do you remember about my exam`** → the agent lists what it may read.
  (Both need a routing word such as "exam" so the Central Manager finds an Upazila.)
- Memory API (session required): `GET /api/memory?scope=&upazila_id=&agent_id=&q=`, `POST`,
  `GET/PATCH/DELETE /api/memory/{id}`. Scope and owner of a memory cannot be changed. Create,
  edit and delete are audited — without the text.
- **Scheduler** (`backend/app/scheduler.py`): APScheduler 3.11 (`apscheduler>=3.10,<4.0`, the only
  new backend dependency; it brings `tzlocal`). `BackgroundScheduler` started and stopped by the
  FastAPI lifespan, `SQLAlchemyJobStore` on the same SQLite engine, coalesce on, max 1 instance,
  2 worker threads. Timezone: the village's (wizard default Asia/Dhaka; Asia/Dhaka if unknown).
  `VILLAGE_SCHEDULER=0` switches it off (the tests do).
  - **A job only creates a task.** `scheduled` tasks go straight to their agent (not through the
    Central Manager); the task runner does the work with the usual checks.
  - **Idempotency:** a run is identified by `<schedule id>:<the time it was scheduled for>`,
    computed from the schedule itself, and that key is UNIQUE in `schedule_run`. A second firing
    of the same run — a second thread, or a restart before APScheduler saved its state — creates
    nothing (tested with 8 parallel firings). After downtime the missed runs of a schedule are
    ONE run at the next start, not one task per missed run.
  - Built-in: **Agent health check** every 10 minutes → a `health_check` task; the runner then
    fails tasks that were RUNNING for more than 30 minutes (`VILLAGE_STUCK_TASK_MINUTES`) without
    progress — not tasks that wait for child tasks or for an approval — and resets agents shown
    as busy without a task. **Daily report** at 21:00 → a `daily_report` task whose output is
    counted from the database (requests by status, approvals, refused tool calls, agents); it
    says "No AI model wrote this report".
  - Health-check tasks are hidden from the Task Center list (`GET /api/tasks?system=true` shows
    them) and deleted after 7 days; run keys after 30 days.
- Schedules API: `GET /api/schedules` (with `scheduler_running`, `timezone`), `POST` (agent +
  request text + `interval_minutes` 1–10080 or `daily_time` HH:MM; not the Central Manager; at
  most 50), `POST …/{id}/pause`, `…/resume`, `DELETE` (built-in ones: 409, pause instead).
  Create, pause, resume and delete are audited. `GET /api/health` reports `scheduler` and
  `scheduler_jobs`.
- `./village doctor` has a `scheduler:` line (`backend/app/schedcheck.py`): APScheduler
  installed, schedule tables present, and — when the Village runs — whether the scheduler thread
  is alive. The `deps:` check now also imports `apscheduler`.
- Frontend: **Memory & Knowledge Center** (`pages/Memory.tsx`: tabs Village / Upazila / Agent,
  owner filter, add, view/edit, delete with confirm, "customer data" tag) and **Schedules**
  (`pages/Schedules.tsx`, new page `/schedules`: list with last run + task link + next run,
  create form, Pause/Resume, Delete with confirm, a warning when the scheduler is not running).
  The Task Center says "Created by a schedule and given directly to …" for a scheduled task.
  The sidebar has 24 pages (SPEC's 22 + Audit Log + Schedules); Memory is `builtEarly` (its
  document/knowledge half is still M6).
- Tests: pytest **391 passed, 1 skipped** (shellcheck); 25 new in
  `tests/test_m4_memory_schedules.py`: 0009 up/down, read and write rules for every scope
  (allowed and denied), central agent, customer-data guard (tool, API, edit, database), Demo
  phrases, task context removed at SUCCEEDED / FAILED / CANCELLED, memory API, schedule
  validation, one task per run, parallel firings, pause/resume/delete, paused agent, daily
  schedule in Asia/Dhaka, health check, stuck limit, daily report, the doctor line, and **one
  test with the real APScheduler and the real worker thread**: job fires → task → SUCCEEDED,
  pause removes the next run, restart keeps the same 3 jobs and the same next run and creates no
  second task. Two older tests were adjusted (exact `/api/health` body; "memory tools are not
  built"). Vitest **142 passed** (9 new in `memory.test.tsx`). `tsc --noEmit` ok.

### M4 final check (run by the assistant, 2026-11-16)
- Never started, migrated or rebuilt the live village; `data/village.db` has the same size and
  modification time as before. `frontend/dist` was not rebuilt: `tsc --noEmit`, `vite build` and
  `build-sw` ran into a scratch folder (`npm run build` itself would replace `frontend/dist`).
  **One side effect:** `./village status`, run once at the start of the session to see whether
  the village was up, removed a stale `run/village.pid` (the village was not running).
- **Migrations on copies:** the scratch database with M4 data 0009 → 0008 → 0007 → 0006 → head,
  and a read-only copy of the live `data/village.db` 0006 → 0009 → 0005 → 0009: row counts of
  village, admin, sessions, org, agents, tasks and messages unchanged at every step,
  `integrity_check` ok, `foreign_key_check` empty. On the live copy the two existing agents got
  the renamed tool keys and nothing else. The copy was deleted afterwards.
  (A downgrade below 0007 drops the audit log, and below 0009 the memories and schedules.)
- **Real server** (scratch DB/.env/build, port 8013, `python -m app.main`, stopped afterwards),
  with curl: see Parts A and B; plus scheduler `running`, the Demo memory phrases, a Village
  memory with a phone number refused (422).
- **Real 1-minute schedule:** created for "Mina" → after ~80 s one `scheduled` task, SUCCEEDED;
  paused for 70 s → no new task; server stopped for 65 s (one run missed) and started → exactly
  one catch-up task (2 tasks, 2 distinct run keys, 3 jobs in `apscheduler_jobs`, no duplicate).
  The built-in health check was also seen firing at its own time (task SUCCEEDED, "Checked 0
  running task(s)"). **The daily report was not seen firing at 21:00** — it is covered by
  pytest only.
- `./village doctor` against that server: `bind` PASS, `migration: at head (0009)`,
  `scheduler: running inside the Village — 3 job(s), 3 schedule(s), 1 paused, timezone
  Asia/Dhaka`, "doctor: no failures".
- **Headless Chrome on that server, 1280 px:** Task Center "send message to customer" → notice
  "This task is waiting for your approval" + "needs your approval" in the list + badge "1" on
  Approval Center → the request card with all six §8F fields → Approve → confirm dialog → status
  approved, result "approved — no external connector yet. Nothing was sent.", badge gone. A second
  request → Reject with a note → the task shows "'Send external message' was rejected by
  Chairman. Note: not today". Approval Center "All" tab. Audit Log: tool.allowed, tool.denied,
  approval.created/approved/rejected, agent.created/paused/activated, auth.login,
  schedule.created and settings.setup_completed all in the table; the "Approvals" filter; the
  password is nowhere on the page. Memory: a Village memory with a phone number refused with the
  server's message; add, edit, delete (confirm) of a Village memory; the agent's own Demo note on
  the Agent tab; an Upazila memory with a phone number saved and tagged "customer data".
  Schedules: the two built-in ones listed; a 1-minute schedule created → after 70 s "Last run …
  task #22 SUCCEEDED" and a next run; Pause → "paused"; Delete (confirm); the task says "Created
  by a schedule and given directly to Mina". No browser console error except the expected 422.
- **390 px wide:** Approval Center, Audit Log (cards, no table), Memory, Schedules and Task Center
  have no horizontal scroll and no button, select or input lower than 44 px.
- **Not tested:** anything on a real phone or over Tailscale; the pending-count badge on the
  phone's "More" button with a request waiting (Vitest only); `agent.request_info`, `org.read`,
  an agent's own `task.create_child`, the `file.delete` / `money.spend` / `marketing.publish`
  placeholders and Upazila/Village memory written BY AN AGENT in a browser (no Demo phrase leads
  to them — pytest with a scripted test provider only); the daily report at its real time; a
  timezone other than Asia/Dhaka; the scheduler over days; `shellcheck` on the changed `village`
  script (not installed; `bash -n` passes); Ollama and Anthropic (do not exist).

### M5 Part A — real overview numbers and recent activity (2026-11-16)
- `GET /api/stats/overview` now also returns `running_tasks`, `completed_tasks`, `failed_tasks`
  and `pending_approvals` — together with the seven older numbers that is every count of SPEC
  §13. All eleven values are SQL counts in ONE statement.
  **What "task" means here:** every task row — requests of the Chairman, delegated and scheduled
  tasks — so one request that is delegated and answered adds 2 to "Completed tasks". The
  scheduler's health checks (one every 10 minutes) are left out; they are housekeeping.
  "Running" is status RUNNING only (a request that waits for an approval counts as running, its
  waiting child task does not).
- `GET /api/activity/recent?limit=20` (1–100): built at request time from the audit log and from
  the tasks' own timestamps (created, succeeded, failed, cancelled). Nothing is stored for it and
  nothing is invented. Each event has time, actor, text, tone and a link INSIDE the app
  (`/tasks?id=`, `/approvals?id=`, `/agents/profile?id=`, …). Left out on purpose: health-check
  tasks, and the Central Manager's `task.create_child` tool line (the delegated task itself is
  shown instead). Task titles pass through the audit log's cleaning, so a key-like string typed
  into a request is masked. Session required.
- **Village Overview** rebuilt: ten stat tiles in three groups (Structure / Agents / Work), each
  a link to its page, coloured only when above zero; a Recent Activity feed with links; System
  health (now with the scheduler's state) and a Village card; a "Your village is still empty"
  panel with the three first steps while there is no Upazila; an empty-feed text. It asks again
  every 10 s through a new `usePolling` hook that stops while the tab is hidden and asks at once
  when it is shown again. The "What exists today" paragraph is gone.
- Fixed on the way: the feed showed "Chairman ()" for a task whose creator is named "chairman"
  (a task stores the bare username).
- Tests: pytest **398 passed, 1 skipped**; 7 new in `tests/test_m5_dashboard.py` (zeros on an
  empty village, counts against the rows and plain SQL, pending approvals up and down, health
  checks not counted, one statement, the feed's events/links/order/limit, no secrets, 401).
  Vitest **147 passed** (6 new in `overview.test.tsx`: the ten cards and their links, empty
  village, feed, feed error, polling + hidden tab, relative times; one M3 test that pinned "no
  task numbers" was removed). `tsc --noEmit` and a scratch build pass.
- Checked on the scratch server (port 8013) with curl and in headless Chrome at 1280 px and
  390 px: the ten numbers equal the API's, 20 feed lines, no sideways scroll, no console error.
  On that start the overdue **daily report fired once as a catch-up run** and its task succeeded
  — the first time it was seen firing by the real scheduler (still not at 21:00 sharp).
- **Not tested:** the 10-second refresh in a real browser (Vitest only, with a 30 ms interval).

### M5 Part B — robot avatars and agent activity (2026-11-16)
- `frontend/src/components/robots/`: `<RobotAvatar role status size name title taskId />`, one
  small humanoid robot in inline SVG (no image file, no library). The body is shared; the outfit
  depends on the role: **manager** (jacket, tie, ID badge on a lanyard), **pion** (helper vest and
  cap), **doctor** (white coat, cross, stethoscope — with "assistant only" written on the avatar
  from 56 px up and always in its label), **technician** (overall and tool belt), **researcher**
  (glasses and an open book), **sales** (business suit and briefcase) and a plain **default**.
- `roles.ts` is the ONE table from the 15 agent templates to these robots (4 manager, 1 pion,
  1 doctor, 2 technician, 4 researcher, 3 sales). A pytest reads that file and fails when a
  template of the catalogue is missing in it.
- Status: a ring in the activity's colour, a dot (pulsing for working and waiting — CSS
  animations only, so the existing `prefers-reduced-motion` rule switches them off) and a "#n"
  badge with the current task. Accessible label: "Mina, Study Assistant, working on task #5";
  without a name the avatar is decoration (`aria-hidden`).
- Backend (`app/agent_activity.py`): every agent response has **`activity`** and
  **`current_task_id`**, computed per request and stored nowhere: `offline` (paused or disabled)
  → `waiting` (a task of the agent is WAITING_APPROVAL) → `working` (a task is RUNNING) → `idle`.
  "waiting" wins over "working". Health-check tasks never make anyone busy. One extra query per
  agent list. The stored `runtime_state` of M3 is still there and unchanged; the pages now show
  the computed `activity` instead.
- Agent references in task, approval and schedule responses carry `template_key`, so the same
  robot is drawn everywhere.
- Used on: Agent Management cards, Agent Profile (with a "works on task #n" link), the New-agent
  wizard's template list, the Task Center's child tasks (working / waiting from the task's own
  status) and the Approval Center's cards. The old avatar (15 near-identical variants in
  `components/agents.tsx`) was removed.
- Tests: pytest **411 passed, 1 skipped** — 13 new in `tests/test_m5_agent_activity.py` (the rule
  for each case, activity following real tasks, waiting for approval, offline, health checks,
  `template_key` on references, the robot table against the catalogue). Vitest **165 passed** —
  18 new in `robots.test.tsx` (all 15 templates mapped, each role and each status rendered with
  its label, doctor "assistant only", decoration mode, the three pages).
- Seen in headless Chrome on the scratch server: the 15 templates in the wizard as six different
  robots, and on Agent Management "Central Manager … working on task #27", "Mina … idle",
  "Sumi … waiting for your approval (task #28)" from real tasks.
- **Not tested:** "working" for an ordinary agent in a browser — a Demo task finishes in under a
  second, so only the Central Manager (whose request stays open) was seen working; a screen
  reader; the robots with reduced motion switched on in the browser (the rule is global CSS).
- Known: a Demo agent is almost never seen "working". That is honest — it is not working.

### M5 Part C — interactive village map and list navigation (2026-11-17)
- `GET /api/map?level=village|upazila|union|ward&id=` (`backend/app/api/village_map.py`), one
  level per request: the buildings of that level (id, type, name, child count, how many agents
  work in or below it, their open tasks, the first four agents to draw, and where a click leads),
  the breadcrumb, the parent, and at ward level the Office with EVERY agent in it. 404 for a
  place that does not exist, 422 for a level without its id. A constant number of queries (at
  most 8–9), whatever the size of the village. "Active tasks" = tasks of those agents that are
  not finished (QUEUED, ASSIGNED, RUNNING, WAITING_APPROVAL), without health checks; a request
  nobody has been given yet belongs to no building.
- **Interactive Village Map** (`/map`, `pages/VillageMap.tsx`, `components/map/`): an SVG town.
  Village level: Central Administration on a plaza, one building per Upazila around it, roads to
  each, gardens in the gaps, a sign under every building. Click an Upazila → its Unions along
  streets; a Union → its Wards (houses); a Ward → its Office with one desk per agent; a robot →
  the agent's profile. Robots stand in front of their building (three at most, then "+n") with
  their activity dot; a building with open tasks has lit windows and a number badge.
  Breadcrumb + Back. The level is in the address (`/map?level=union&id=11`).
- **Layout is computed from counts** (`components/map/layout.ts`), never from names: a ring for
  the village (an inner ring from 9 Upazilas on; on a phone two columns under the plaza), rows
  for Unions, Wards and desks (nine Wards are a 3 × 3 block, two columns on a phone). The colour
  of an Upazila building comes from its position in the village's order.
- **List view** on the same page (`&view=list`): the same buildings, numbers and agents as plain
  buttons and links; drilling down keeps the list, switching back shows the map of the same place.
  In the map itself every building and robot is also focusable and opens with Enter or Space.
- Polls every 10 s through `usePolling` (no request while the tab is hidden; a new level asks at
  once). A deleted place shows "This place is not on the map" with a way back.
- `nav.ts`: `BUILT_MILESTONE = 5`; the map page is no longer "Coming in M5".
- Tests: pytest **418 passed, 1 skipped** — 7 new in `tests/test_m5_map.py` (empty village, one
  building per Upazila, a full Study Upazila down to a Ward with six agents, active tasks and
  activity per building, 404/422 and empty levels, query count, 401). Vitest **180 passed** — 15
  new in `map.test.tsx` (layout for 0–12 buildings and 0–20 grid items on both shapes, village
  scene, click path Village → Upazila → Union → Ward → agent, breadcrumb and Back, keyboard,
  list view with the same items and address, empty village, phone-shaped map, 404, polling and
  hidden tab).

### M5 final check (run by the assistant, 2026-11-17)
- The live village was running on port 8000 throughout and was not touched; `frontend/dist` was
  not rebuilt (`tsc --noEmit`, `vite build`, `build-sw` into a scratch folder). **M5 has no
  migration** — nothing to run up or down; head is still 0009.
- Bundle: 483 kB JavaScript (140 kB gzip), 49 kB more than after M4; no new dependency.
- Scratch server (port 8013, the M4 scratch database with real tasks) in headless Chrome:
  - **Overview**: the ten numbers equal `/api/stats/overview`; 20 feed lines with links.
  - **Robots**: six different robots among the 15 templates; "Central Manager … working on task
    #27", "Mina … idle", "Sumi … waiting for your approval (task #28)" from real tasks.
  - **Map**: Village (7 buildings, task badges on Central Administration and Business Upazila) →
    Business Upazila (5 Unions) → Customer & Sales (9 Wards) → Ward 1 (its Office, Sumi at her
    desk, "waiting · task #28") → Enter on the robot → her profile. Back and the breadcrumb led
    up again. List view with the keyboard only: 7 places, Enter on Study Upazila → its Unions.
  - Every building, sign and robot lies inside the drawing at 1280 px and at 390 px; no sideways
    scroll at 390 px (village, a 9-Ward Union).
  - With `prefers-reduced-motion: reduce` emulated: **0** running animations (2 without it).
  - In 12 s the map asked `/api/map` twice (once on load, once after 10 s).
  - No request left 127.0.0.1, no `<img>` or `<image>` on the page, no console error.
  - The pending-approval count on the phone's "More" button was seen with one request waiting.
- `./village doctor` against that server: no failures.
- **Not tested:** a real phone or touch screen; a screen reader (labels and roles are checked in
  Vitest only); a village with more than 6 Upazilas, or an Office with many agents, in a browser
  (layout tests only); an ordinary agent "working" on the map (Demo tasks finish in under a
  second); the hidden-tab pause in a real browser (Vitest only); the live village.
- Known limits: the map draws at most three robots per building (the count says the rest, and
  the Ward level shows everyone); ~~long names are cut on the signs~~ (fixed in DEV-M5-FIX-01);
  a queued request without an agent is on no building; Central Administration has no
  level of its own — its agents stand in front of it.

### DEV-M5-FIX-01 — live updates over SSE + map label fixes (2026-11-17)
Decision **D-UI-01** (in `docs/DECISIONS.md`): server push over SSE, hints only, pages ask again;
30 s polling only while the stream is down. No WebSockets, no new dependency, no migration.

**Backend**
- `app/live.py` — the broadcaster: one asyncio queue per open stream; topics `tasks`,
  `approvals`, `agents`, `org`, `activity`. Publishing is automatic: listeners on the SQLAlchemy
  `Session` note the tables a session wrote and publish after the commit (never for a rollback),
  so the API, the task worker thread and the APScheduler jobs are all covered;
  `loop.call_soon_threadsafe` crosses from those threads. At most one hint per topic per 250 ms
  (the first at once, the rest as one trailing hint).
- `app/api/events.py` — `GET /api/events` (`text/event-stream`, login required, hints only):
  `: connected`, then `data: {"topic": "…"}`; a `: ping` comment every 15 s, at which the session
  is checked again (a logged-out session loses its stream); the queue is removed on disconnect;
  20 streams at most, one more gets 503 with `Retry-After`. The stream gives the login check's
  database connection back before it starts.
- `app/main.py` — `./village stop` ends open streams first (uvicorn waits for open requests);
  a 5 s graceful-shutdown limit is the safety net.
- `app/task_runner.py` — the worker is woken by a commit that touches tasks or approvals instead
  of waiting for its 0.5 s poll (the poll stays).
- `Ward.label` — "Ward 3: Revision", but "Ward 3" when the name is just the number. Used by the
  map and by an agent's office path.
- **A bug of M5 Part A, found by this work and fixed:** `GET /api/activity/recent` answered 500
  (`KeyError: 'RUNNING'`) when a task finished between its two queries. It could not be seen with
  10 s polling; the live Overview asks at exactly that moment and hit it twice in the first
  browser run. Regression test added.

**Frontend**
- `src/live.ts` — ONE `EventSource` for the whole app and `useLive(topics, refetch)`. Open only
  while the tab is visible and a page listens; closed when hidden; asks at once when visible
  again. If it drops: reconnect after 1, 2, 5, then every 10 s; meanwhile every page asks every
  30 s, and once more when the stream is back. Hints that arrive during a request cause exactly
  one more request.
- Overview, Agent Management, Agent Profile, Task Center, Approval Center, the approval badge,
  the Map and Schedules use it. **Every data timer is gone**: the Overview's and the map's 10 s,
  the Task Center's 1.5 s, the Approval Center's 5 s, the badge's 20 s, Schedules' 10 s.
  `usePolling` was deleted. Agent Management and Agent Profile had no refresh at all before.
- The Overview's indicator says `live` only while the stream is open; otherwise `connecting…`,
  `reconnecting… checking every 30 s` or `paused`. The Task Center's line does the same.
- The header's Online / Offline takes the open stream as proof and asks `/api/health` only while
  the stream is down (at once, after every failed reconnect, and every 30 s).
- Map labels: a long name stands on two lines, or smaller (down to 72 %), instead of being cut;
  a sign in a row of buildings may also grow inside its cell; the full name is in the title.
  Only a name too long for two small lines is still cut with "…". On a phone the map's summary
  line has its own row (it ran into the breadcrumb).
- The service worker was not changed: it never handled `/api`, so `/api/events` is never cached
  (now also tested by name).

**Tests** — pytest **437 passed, 1 skipped** (shellcheck); Vitest **205 passed**; `tsc --noEmit`
and a scratch `vite build` + `build-sw` pass (JS 486 kB, 142 kB gzip: 3 kB more).
- `backend/tests/test_m5_fix01_events.py` (19): `/api/events` needs a session; a task create,
  its run, a cancel, an approval request, approve and reject, agents, the structure and a
  schedule firing on another thread publish the right topics; reads, refused requests and logins
  publish nothing; coalescing (a burst of 200 → 2 hints; never more than one per interval;
  topics do not hold each other back; a slow browser never has a topic queued twice); the stream
  as a real ASGI request: headers, hints only, cleanup on disconnect, 401 without a session, the
  21st stream gets 503 until one closes (and the API still answers with 20 open), heartbeat and
  logout, server stop; the worker wake-up; the Ward label; the feed race.
- `frontend/src/test/live.test.tsx` (16) plus changed tests in overview, map and tasks: one
  shared stream; hints per topic; no timer while live; fallback every 30 s and reconnect delays;
  hidden tab; a browser without EventSource; pages refetch on a hint (Overview, robots, profile
  keeps typed text, approvals, badge, map, tasks); truthful indicators; label wrapping; the Ward
  label; the service worker and `/api/events`.

**Checked on the scratch server (port 8013), headless Chrome, final build**
- **Speed** — four tabs: Overview (never reloaded), Agent Management, Map, and a fourth tab that
  typed `send message to customer` and later approved. Time from the click to the change on the
  other tabs, three rounds:

  | | round 1 | round 2 | round 3 |
  |---|---|---|---|
  | send → "Pending approvals 1" on the Overview | 149 ms | 98 ms | 95 ms |
  | send → Sumi's amber ring (Agent Management) | 110 ms | 95 ms | 79 ms |
  | send → Sumi "waiting" on the map | 113 ms | 80 ms | 95 ms |
  | approve → "Pending approvals 0" | 55 ms | 43 ms | 44 ms |
  | approve → ring no longer amber | 68 ms | 47 ms | 50 ms |
  | approve → map no longer "waiting" | 69 ms | 66 ms | 51 ms |

  These are Demo Mode times on this PC, browser and server on the same machine.
- **Idle** — Overview open for 60 s, nothing happening: the tab's main thread was busy **0.75 s
  of 60 s = 1.2 % of one core** (JavaScript 0.03 s; the rest is the clock that ticks every second
  and one CSS animation), heap 6.4 MB. Measured with Chrome's `Performance.getMetrics`, before the
  header check was changed (it then asked `/api/health` twice in the minute). After that change:
  **0 requests in 40 s** with the stream open.
- **Stream down** — server stopped with the Overview open: `reconnecting… checking every 30 s`
  at once, header "Offline" 1 s later, new attempts after 1, 2, 5, 10, 10 s, the fallback check
  after 30 s. Server started again: live 2 s later, with one catch-up request; then silence.
- `curl`: 401 without a cookie; `: connected` and hints with a cookie; 20 streams open → the 21st
  gets 503 while 30 parallel API calls all answer 200; after closing them a new stream gets 200;
  `kill -TERM` with 3 streams open → clean shutdown in 0.22 s.
- **Map labels**, at 1280 px and 390 px, five levels: "Personal / Management Upazila" and
  "Career & Job / Preparation Upazila" stand whole on two lines; 0 names cut, 0 signs outside the
  drawing, 0 signs overlapping, no sideways scroll; default wards read "Ward 1", "Ward 2"; a
  52-character Ward name is whole on a wider sign (smaller letters on the phone).
- `./village doctor` against that server: no failures.

**Not tested**
- A real phone, Tailscale, or any proxy in front of the stream (`X-Accel-Buffering: no` is sent,
  but `tailscale serve` passing events on at once was not tried).
- A hidden tab in a real browser: headless Chrome reports every tab as visible, so "close the
  stream when hidden" is covered by Vitest only.
- Firefox and Safari. A real AI provider (slower tasks). More than a handful of open tabs in a
  real browser. The live village.
- Idle CPU was measured in headless Chrome; a visible window also paints, which is not counted.

**Known limits**
- A stream that is refused (the 21st) keeps trying every 10 s and uses the 30 s checks meanwhile.
- After a village restart a page is live again within about 10 s (the reconnect delay), not at once.
- Org pages (Upazila / Union / Ward management), Memory and the Audit Log are not live; they
  load when opened, as before.
- `pwa.test.tsx` "install hint … appears on the login page" failed once in six full Vitest runs
  and passes alone; it does not use the stream. Not investigated.

### DEV-M6-A — documents: upload, storage, text extraction (2026-11-26)
**Backend**
- Migration `0010`: table `document` (id, title, original_filename, mime, ext, size_bytes, sha256
  UNIQUE, storage_path, upazila_id / office_id SET NULL, extracted_text, extract_status
  pending|ok|empty|failed, extract_error, page_count, uploaded_by, created_at). `approval.agent_id`
  is now nullable (the `approval` table is rebuilt with its CHECK and indexes; `task` untouched),
  because a document delete is asked for by the Chairman, not an agent. Downgrade removes the
  document-delete tasks/approvals and the table; files stay on disk.
- `app/documents.py`: extension AND magic-byte checks (PDF `%PDF-`; DOCX = zip with
  `word/document.xml`; TXT/MD = no NUL byte, no known binary header), atomic mode-600 storage at
  `data/documents/<yyyy>/<mm>/<uuid>.<ext>`, extraction (pypdf / python-docx / UTF-8 with
  replacement), 2 MB text cap, DOCX unpack limit 64 MB, delete request + carry-out.
- `app/api/documents.py`: `POST /api/documents` (multipart: file, title?, upazila_id?, office_id?)
  → 201 / 415 / 413 / 409 (`existing_id`) / 422 (unknown or mismatched Upazila/Office; an Office
  alone fills in its Upazila; empty file); `GET /api/documents` (filters upazila_id, office_id;
  no text), `GET /api/documents/limits`, `GET /api/documents/{id}` (with text),
  `GET /api/documents/{id}/download` (attachment, original name), `DELETE /api/documents/{id}`
  → 202 with an approval id; 409 while one is open.
- Middleware: `POST /api/documents` with Content-Length over 20 MB + 64 KB → 413, without one →
  411, before the body is read. The existing same-origin check covers POST/DELETE (403).
- Task runner: new step "extract" (one pending document per step; a crash in it marks the
  document failed); `_resume` carries out an approved document delete; the worker also wakes on
  the new live topic `documents` (`live.TABLE_TOPICS["document"]`).
- Audit: `document.uploaded`, `document.downloaded`, `document.delete_requested`,
  `document.deleted` (plus the usual `approval.*`).
- Approvals API: `requested_by` ("agent" | "chairman"); tool name "Delete a document".

**Frontend**
- Nav item **Documents** (Knowledge group; was "Document Manager — Coming in M6", now built
  early). Page `pages/Documents.tsx`: upload form (file, optional title, Upazila, Office) with a
  status line, client-side type/size check, list (title, type, size, status + reason,
  Upazila/Office, uploaded), Download, Delete → dialog → "Delete waits for approval #n". Live via
  `useLive(["documents", "approvals"])`.
- Approval Center: a Chairman's own request shows "Requested by: You (the Chairman)", and the
  approve/reject dialogs say what really happens to the file.

**Tests** — pytest **478 passed, 1 skipped** (shellcheck); Vitest **218 passed** (16 files);
`npm run build` OK; `bash -n village` OK.
- `backend/tests/test_m6_documents.py` (41): each type uploads, extracts, downloads, is stored
  mode 600 under a uuid name; title/audit; 10 refused uploads (wrong extension, fake magic bytes,
  zip without Word part, binary/NUL text, empty → 415/422); oversize both ways → 413 with nothing
  left; no Content-Length → 411; duplicate → 409 + existing id; path-traversal names; control
  characters; cross-origin → 403; Upazila/Office checks, filters, Upazila delete keeps files;
  broken PDF → failed, scanned-like PDF → empty, queue goes on; cut and bad-XML DOCX; an
  unexpected extraction crash; the real worker thread; 2 MB cap; invalid UTF-8; restart keeps
  pending documents; 401 on every route; live topic; delete → pending approval, file stays,
  approve → gone, reject / cancel → kept, approved delete survives a restart, file already
  missing; migration 0010 round trip.
- `frontend/src/test/documents.test.tsx` (7): nav item; upload status + refresh on the
  "documents" hint without a timer; failed/empty reasons; 409 and 413 messages; client-side
  refusal; delete asks for approval.

**Checked by the assistant on scratch servers (not the owner)**
- Port 8013, scratch DB/.env, real worker thread, real HTTP: PDF, DOCX, TXT (Bengali text), MD →
  `ok`; scanned-like PDF → `empty`; broken PDF → `failed` ("Could not read the PDF
  (PdfStreamError)."); every download byte-identical with `Content-Disposition: attachment`;
  duplicate 409, 20 MB + 1 byte → 413, fake PDF → 415, cross-origin 403, no session 401; delete →
  202, file kept until approve, then gone (6 → 5 files), audit entries present. After a server
  restart all documents and statuses were still there.
- Headless Chrome (1280 px) on the same server: uploads through the file input showed "Uploaded
  …" and all four rows turned "text ok" without reloading (live hint); duplicate and oversize
  messages shown; delete → "Delete waits for approval #2" → Approval Center ("Requested by: You
  (the Chairman)") → "Yes, approve" → file removed from disk (9 → 8) and from the list.
- `./village setup` on a fresh scratch DB (port 8014) migrated to **0010**; `start`, `doctor`
  (**no failures**, "migration: at head (0010)"), `stop`.

**NOT owner-tested** (the "Done when" list of the brief):
- [ ] Upload a PDF, DOCX, TXT and MD in the browser → each shows status ok and can be downloaded.
- [ ] Duplicate and oversize uploads show a clear message.
- [ ] Delete asks for approval; after Approve the file is gone from disk and the list.
- [ ] Restart → documents and statuses persist.
- [ ] `./village setup` migrates the LIVE database to 0010; `doctor` no failures.

**Known limits**
- No OCR (by decision). A PDF whose text layer is images only is `empty`.
- Extraction runs in the one task worker thread: a very slow PDF holds up tasks for that time;
  pypdf has no timeout. A crafted PDF could take long; it cannot crash the worker (all errors →
  `failed`).
- The body of an upload is read (max 20 MB + 64 KB) before the session is checked (FastAPI parses
  the form before dependencies); without a session it is answered 401 and discarded.
- TXT/MD must not contain NUL bytes, so UTF-16 text files are refused (415).
- A document's Upazila is filled in from its Office only at upload; moving an office later does
  not change it. Upazila/Office cannot be changed after upload yet (Part C).
- A delete can be withdrawn by cancelling its task in the Task Center (or rejecting it).
- `docs/SPEC.md`'s "Preserve source document references", search, notes, summaries and PDF
  reports are Parts B and C.

### M6 Chat A — conversations + Demo streaming API (DEV-NIGHT-01 Part 3)
- Migration **0011** (`backend/alembic/versions/0011_chat.py`): `conversation` (id, title,
  created_at, updated_at) and `chat_message` (id, conversation_id → CASCADE, role
  user|assistant|system, content, provider, agent_id / task_id → SET NULL, created_at), index
  `(conversation_id, created_at)`. `app_meta.schema_version` = 11. No existing table touched.
- `app/chat.py` (Demo responder, title, chunks, LIKE escaping) and `app/api/chat.py`:
  `GET/POST /api/chat/conversations`, `PATCH` (rename) / `DELETE /api/chat/conversations/{id}`,
  `GET /api/chat/conversations/{id}/messages`, `POST …/messages` → `text/event-stream`
  (`token` … `done`, or `error`; D-M6C-02), `GET /api/chat/search?q=`. All need a session
  (default-deny guard; tested route by route).
- Demo responder: `help`, `status` (SQL counts of open tasks and pending approvals), a greeting;
  everything else: "Demo mode … cannot answer open questions … did not guess". `সাহায্য` /
  `অবস্থা` work too. Never says it is an AI model. Provider is always `demo`.
- First message names a "New chat" (first line, ≤ 60 chars, cut at a word); a renamed chat keeps
  its name. Live hint `chat` for both tables (`live.TABLE_TOPICS`).
- Tests: `tests/test_m6_chat.py` (17): migration up/down/up on a temp DB, one head, 401 on every
  chat route, CRUD, 404/422, SSE wire format and order, both messages saved with
  provider "demo", honesty of Demo answers, status counts with a real waiting approval, Bangla
  round trip, auto-title, error event, stopped stream, LIKE search (`%`/`_` literal, Bangla),
  chat hints. Two older tests were adjusted for the new head/routes only:
  `test_m2_org.py` (adds `/api/chat` to the "later routes" list) and `test_m6_documents.py`
  (its round trip now upgrades to `0010`, its own revision, instead of "head").
- Also checked by hand against a scratch server (`python -m app.main`, scratch DB/.env, port
  8019 — not `./village`): tokens arrive one by one (first after 3 ms, done after 0.39 s for the
  help text), both messages saved; a client cut after 0.12 s saved the sent part with the
  "(Stopped before the end.)" note.
- **NOT owner-tested.** Nothing in the browser yet (that is Part B).

### M6 Chat B — chat home page + Control Room nav (DEV-NIGHT-01 Part 4)
- **`/` is the Chat** (`frontend/src/pages/Chat.tsx`): conversation list left (New chat, rename
  in place, delete with a confirm dialog that says tasks stay, search with 250 ms debounce over
  `/api/chat/search`), chat in the middle, status strip on top (running tasks and pending
  approvals from `/api/stats/overview`, live on the `tasks` / `approvals` hints, "live" text from
  the real stream state). The open conversation is in the address (`/?c=<id>`).
- Answers stream through `fetch` + a `ReadableStream` reader (`api.streamChat`, parses the
  `token` / `done` / `error` events); **Stop** aborts the request (the server keeps the part sent
  — Part A). Enter sends, Shift+Enter new line. A "Demo" provider badge on every assistant
  message (Demo / Local model / Claude API labels ready, only Demo exists).
- **In-house Markdown** (`components/Markdown.tsx`, no dependency): React elements only, never
  `innerHTML`, so HTML stays text; links only for http(s)/mailto/in-app paths; paragraphs with
  line breaks, `#`–`###`, bold, italic (no snake_case false hits), inline code, fenced code with
  a Copy button ("Copied" / "Copy failed"), bullet and numbered lists. Bangla uses the existing
  font stack (`Noto Sans Bengali`).
- **Sidebar** (`nav.ts`): "Assistant" (Chat), "Control Room" (Overview `/overview`, Map,
  Organization `/upazilas`, Agents, Tasks, Approvals, Memory, Schedules, Settings) and "More"
  (Union/Ward management, Agent Profile, Audit Log, Documents, and the unbuilt pages). Unbuilt
  pages are renumbered to the v2 order: AI Model Settings M7, Commerce ×3 M11, Reports / Backup /
  System Health M12, Integrations M13; Communication History stays M9 (see "Needs owner
  decision"). `BUILT_MILESTONE` = 6. The old "Agent Chat" placeholder is gone; `/chat`
  redirects to `/`. Every old URL still works (`/upazilas`, `/unions`, `/wards`, `/audit`,
  `/documents`, `/agents/profile`, …). Phone bottom bar: Chat, Overview, Tasks, More.
  Overview moved from `/` to `/overview`.
- Visible text fixed for the new numbering: Settings "coming in M12", Memory "arrive in M10".
  **Not changed:** `pages/Documents.tsx` still says "Search, notes and summaries come in the next
  parts of M6" (the brief says not to touch the documents code) — under v2 that is M10.
- Tests: new `test/chat.test.tsx` (9: home + live strip, `/chat` redirect, open + Demo badge,
  rename/delete/search, streaming render piece by piece, Stop, error event, script tag as text,
  phone width) and `test/markdown.test.tsx` (7: script/img stay text, unsafe links refused,
  formatting, Bangla, fenced code + Copy, copy failure, unclosed fence). Existing tests updated
  only for the moved Overview (`/overview`) and the new labels. `test/helpers.ts`: `raw`
  Response support, `sseResponse()`, and a 204 reply without a body.
- Checked in a real (headless) browser against the scratch server (port 8019, scratch DB):
  login → `/` Chat; `status` and a Bangla + `<script>` message streamed and were saved; the chat
  was auto-titled; the script showed as text; Demo badges; the strip said "live". At 390 px the
  list hides behind a button and the bottom bar shows Chat/Overview/Tasks/More. `/overview`,
  `/upazilas`, `/audit`, `/documents`, `/agents/profile` load; `/chat` → `/`. Stop was **not**
  clicked in the browser (a Demo answer streams in ~0.4 s); it is covered by the Vitest test and
  by the curl cut in Part A.
- `npm run build`: OK; the JS bundle is now 515 kB (149 kB gzip) and Vite prints its
  "chunk larger than 500 kB" warning. Harmless; code-splitting would remove it (not done).
- **NOT owner-tested.**

### M6 Chat C — tasks, approvals and @mentions from chat (DEV-NIGHT-01 Part 5)
- `app/chat.py` `give_work` (rules in **D-M6C-05**): a work message ("remind me / make / create
  / ask / do …" at the start) becomes a `request` task for the Central Manager **only if** its
  routing finds an active agent right now; otherwise the answer is **NOT DONE** + reason + what
  is needed, and no task exists. "@Name …" (case-insensitive, anywhere) creates a **`direct`**
  task for that agent (new kind; the worker runs it like `scheduled`, through the agent's own
  tools, permissions and approvals). Unknown name → NOT DONE with "Did you mean @…?"; paused or
  disabled agent, a mention without a job, or two agents with one name → NOT DONE.
  "@Central Manager …" is routed. The assistant message stores `task_id` and `agent_id`.
- `task_runner`: `direct` is worked, not routed; the daily report counts it as a request.
  Activity feed: "sent from the chat straight to <agent>". No migration (no CHECK on `kind`).
- Frontend `components/ChatTaskCard.tsx` under every answer with a task: title, agent (the
  delegated agent for a routed request), live status (`useLive(["tasks","approvals"])`),
  the error of a failed task, "Open in Task Center" (`/tasks?id=N`), and — while an approval is
  PENDING — the requested action, its risk and **Approve / Reject** buttons that call the
  existing approvals API. A server refusal (e.g. 409 already decided) is shown. A deleted task
  says "no longer in the village".
- Tests: pytest +8 in `tests/test_m6_chat.py` (routed task with the right agent and saved links;
  NOT DONE with no task when nobody fits; @mention direct, case-insensitive, longest name wins,
  mention mid-sentence; unknown / paused / empty mention; @Central Manager routes; approval from
  chat → approve → SUCCEEDED and reject → FAILED, nothing executed before the approval; an agent
  without the permission is refused with no approval; questions are not work). Vitest +6 in
  `test/chat.test.tsx` (card status follows a hint, delegated agent shown, Approve and Reject
  call the API with the refusal shown, deleted task, no card without a task).
- Checked end to end in a headless browser on the scratch server (port 8019, real task worker,
  scratch DB): "@sumi send message to customer …" → card "WAITING APPROVAL" with the action and
  risk, strip "Pending approvals 1" → Approve → card SUCCEEDED live; "@Sumy …" → NOT DONE "Did
  you mean @Sumi?"; "please make a sales report for the customer orders" → task #2 routed to
  Sumi → SUCCEEDED. (Sumi was given the send tool + permission on the scratch DB only.)
- **NOT owner-tested.**

## How to verify M6 Chat on the live village
**Before:** the live database is at 0010; these parts need **0011**. With the village stopped,
keep a copy, then set up (migrates and rebuilds the frontend) and start:
```bash
./village stop
cp -p data/village.db data/village.db.before-0011   # also data/village.db-wal if it exists
./village setup        # alembic upgrade head → 0011, npm ci + npm run build
./village start
```
Part A (API):
1. `./village doctor` passes; `./village status` says running.
2. Open http://127.0.0.1:8000 — you land on the Chat (not the Overview).
Part B (page):
3. Type `help` → the answer streams in, has a **DEMO** badge, and the chat gets a title.
4. Type `status` → the counts match the Overview (Control Room → Overview, now `/overview`).
5. Ask "What is the capital of France?" → it says Demo mode and does not answer.
6. Send a long message, press **Stop** while it streams (may be too fast in Demo) — if caught,
   the chat shows "Stopped…" and keeps the part shown.
7. Type `help` and check the inline code. Then send a fenced code block (a line with three
   backticks, some code, three backticks again) plus the text <b>hi</b>: the block gets a
   **Copy** button that copies it, and <b>hi</b> stays as plain text. Write some Bangla: it shows
   correctly.
8. Rename, search and delete a chat from the list; the sidebar shows Assistant / Control Room /
   More; old bookmarks (`/tasks`, `/audit`, `/documents`, …) still open; `/chat` → Chat.
9. On the phone (or a 390 px window): the chat list opens with the left-panel button; bottom
   bar is Chat / Overview / Tasks / More.
Part C (work):
10. "@<an agent's name> make a short plan for tomorrow" → task card appears, status changes by
    itself to SUCCEEDED; "Open in Task Center" opens that task.
11. "@Nobody do something" → NOT DONE with close names; no new task in the Task Center.
12. "make a revision plan for my exam" → routed to a Study agent if you have one, otherwise NOT
    DONE with the reason.
13. With an agent that may send external messages: "@<it> send message to customer …" → card
    shows **Approve / Reject**; Approve → SUCCEEDED; the Approval Center shows the same decision.

## How to verify DEV-M6-A on the live village
1. `./village setup` (installs the three new packages, migrates `data/village.db` to 0010,
   rebuilds the frontend), then `./village start` and `./village doctor`.
2. Open **Documents** (Knowledge group). Upload one .pdf, .docx, .txt and .md; each row should go
   from "reading text…" to "text ok" by itself. Download each.
3. Upload one of them again (→ "already stored as document #…"), and a file over 20 MB.
4. Delete one → "Delete waits for approval" → Approval Center → Approve → it disappears from
   the list and from `data/documents/`.
5. `./village restart` → the list and statuses are unchanged.

## How to verify DEV-M5-FIX-01 on the live village
`./village stop && ./village setup && ./village start` (no migration; setup rebuilds the
frontend). Log in. If the app says "Update available", press Reload once.

1. Overview: under the header it says **● live**. Open a second browser window on the Task
   Center and put the two side by side.
2. In the second window send `send message to customer` → on the Overview, without a reload,
   "Pending approvals" becomes 1 at once; on Agent Management that agent's ring turns amber.
3. Approve it in the Approval Center → "Pending approvals" goes back to 0 and the ring clears,
   again at once.
4. `./village stop` with the Overview open → it says **reconnecting… checking every 30 s** and
   the header says Offline. `./village start` → within about 10 s it says **live** again.
5. Map: "Personal Management Upazila" and "Career & Job Preparation Upazila" are whole, on two
   lines (hover: the full name); a Ward without a name of its own reads "Ward 1", not
   "Ward 1: Ward 1".

## How to verify M5 on the live village
`./village stop && ./village setup && ./village start` (no migration this time; setup rebuilds
the frontend). Log in.

1. **Overview** — ten numbers in three groups (Structure, Agents, Work) and a Recent Activity
   list. Note "Agents" and "Completed tasks".
2. Agent Management → create a new agent → back on the Overview (no reload needed):
   "Agents" is one higher and the feed's first line says who created it.
3. Task Center → send `help me prepare for my exam` → Overview: "Completed tasks" goes up by 2
   (your request and the delegated task), and the feed shows "Request #n … was sent", "… was
   delegated to …", "… succeeded". Click a feed line: it opens that task.
4. Send `send message to customer` (to an agent that may send messages, see M4 step 4) →
   Overview: "Pending approvals" 1 and "Running tasks" 1.
5. **Robots** — Agent Management: every agent is a robot dressed for its role. The agent from
   step 4 has an amber ring, the badge "waiting" and the task number; the Central Manager is
   "working". Pause any agent → its robot turns grey, "offline". Activate it again.
6. Agent Management → New agent: the 15 templates show six kinds of robot; the Doctor / General
   Wellness Assistant wears a coat and (hover it) says "assistant only".
7. **Map** — Interactive Village Map: Central Administration in the middle, one building per
   Upazila around it, a blue number on buildings with open tasks, robots in front.
8. Click an Upazila → its Unions. Click a Union → its Wards. Click a Ward → its Office with the
   agents at their desks. Click a robot → the agent's profile.
9. Go back to the map: **Back** goes one level up; the breadcrumb jumps to any level above.
10. **List view** (button top right) → the same places as a list. Use only Tab and Enter to go
    down to a Ward and open an agent. **Map view** shows the same place as a map.
11. Narrow the window to phone width (or use the phone): the map becomes tall, nothing scrolls
    sideways, and the list view still works.
12. Approve or reject the request from step 4 → the map's task number, the robot's ring and the
    Overview follow at once, without a reload (since DEV-M5-FIX-01).

## How to verify M4 on the live village
Update first (new dependency APScheduler, migrations 0007–0009, new frontend build):
`./village stop && ./village setup && ./village start`. Then log in.

1. `./village doctor` → `migration: at head (0009)`, a line
   `PASS  scheduler: running inside the Village — 2 job(s), …`, and "doctor: no failures".
2. **Enforcement.** Upazila Management: make sure Business Upazila exists and has its standard
   structure. Agent Management → New agent → **Customer Support Agent** → name "Sumi" → Business
   Upazila / Customer & Sales / any Ward → the tools step now says "Tools and permissions are
   enforced" → Save & activate.
3. Task Center → send **`send message to customer`** → the request FAILS; its error ends with
   "Tool call refused. The tool 'Send external message' is not assigned to 'Sumi'." (Sensitive
   tools are never a default.) Audit Log → a `tool.denied` entry for Sumi.
4. **Approval.** Sumi's profile → tick the tool **Send external message** and the permission
   **Send external messages** → Save. Task Center → send **`send message to customer`** again →
   "This task is waiting for your approval", the sidebar shows a **1** on Approval Center.
5. Approval Center → the card shows Requesting agent, Requested action, Reason, Tool, Expected
   changes, Risk information → **Approve** → **Yes, approve**. After a moment (Approved tab):
   Result "approved — no external connector yet. Nothing was sent." The task is SUCCEEDED.
   **Nothing was really sent — there is no connector.**
6. Send the phrase once more → Approval Center → **Reject** → the task is FAILED with
   "'Send external message' was rejected by Chairman."
7. Pause Sumi (her profile) → send the phrase → FAILED "…has no active agent" (if she is the only
   agent in Business Upazila) → Activate her.
8. **Audit Log** → entries for the tool calls, the approvals, the pause/activate and your login.
   Filter "Approvals (all)". No password or key anywhere.
9. **Memory.** Your agent from M3 (for example "Mina") keeps exactly the tools it had: on its
   profile tick **Read memory** and **Write memory** (a NEW agent has them already). Task Center →
   **`remember that my exam is on Friday`** → SUCCEEDED with "[Tool] Write memory: Saved …".
   Memory & Knowledge Center → tab **Agent** → the note is there. Then send
   **`what do you remember about my exam`** → the output lists it.
10. Memory → tab Village → Add memory → title "Rahim", text "call 01712-345678" → refused:
    "Customer data cannot be stored in Village memory…". Change the text to something harmless →
    saved. View / edit it, then Delete it.
11. **Schedules** → the two built-in schedules are listed. New schedule: your agent, "Every 1
    minutes", request "Summarise today's study progress" → Create. Within about a minute: "Last
    run … task #n SUCCEEDED" (the page refreshes itself every 10 s). **Pause** → wait two minutes
    → no new task. **Resume**, then `./village restart` → still one schedule, and no doubled
    task for the same minute. Delete the schedule when done (it creates a task every minute).
12. Leave the village running until after 21:00: the next day Task Center shows "Daily report
    <date>" with counts from the database. (This one was NOT watched by Claude Code.)

## How to verify APP-01 on desktop and Android
First update the live village (migration 0006 and a new frontend build):
`./village stop && ./village setup && ./village start`. Details for every step: `docs/MOBILE.md`.

Desktop
1. `./village doctor` → `PASS  bind: port 8000 is listening on 127.0.0.1 only`, a `hosts:` line,
   a `tailscale:` line, `migration: at head (0006)`.
2. Chrome → http://127.0.0.1:8000 → log in → **⋮ → "Install AI Agent Village…"** (or the install
   icon in the address bar). The app opens in its own window with the house-robot icon.
3. Header shows **Online**. `./village stop` → within 30 s (or after switching back to the
   window) it shows **Offline**; reloading shows "Village is unreachable". `./village start` →
   "Try again" opens the app.
4. Narrow the window below 768 px (or DevTools device mode, 390 px): bottom bar Overview / Tasks /
   Agents / More, no sideways scrolling; Task Center: form, list, an opened task full-screen with
   "Back to requests".
5. Application Settings → Devices & sessions: this browser is "This device". Log in from a
   second browser (or a private window), then **Revoke** it → that browser is back at the login
   page on its next click.
6. Type a wrong password 5 times → "Too many failed login attempts". `./village restart` → still
   locked for the rest of the 5 minutes.

Android (needs Tailscale — not tested by Claude Code)
7. PC: install Tailscale, `sudo tailscale up`, enable HTTPS in the admin console,
   `tailscale serve --bg 8000`, `tailscale serve status` → note the `https://….ts.net` address.
8. Open that address on the phone BEFORE step 9 → "Invalid Host header" (expected).
9. Add the name to `VILLAGE_ALLOWED_HOSTS` in `data/.env`, `./village restart`, `./village doctor`
   → `hosts: … (remote name: ….ts.net)` and still `bind: … 127.0.0.1 only`.
10. Phone: Tailscale app connected, Chrome → the https address → log in → **⋮ → Add to Home
    screen / Install**. Open it from the home screen: bottom bar, **Online**.
11. Send "help me prepare for my exam" from the phone → the task finishes with a "[Demo]" reply.
12. On the PC: Devices & sessions lists "Chrome on Android" → Revoke → the phone is logged out.
13. Turn the PC's Village off (`./village stop`) → the phone shows "Village is unreachable".
14. `tailscale serve reset` → the https address stops working. Never use `tailscale funnel`.

## How to verify M3 on the live village
`./village stop && ./village setup && ./village start` (setup migrates to 0005 and rebuilds the
frontend), log in, then:
1. Village Overview: the Agents tile shows 1 (the Central Manager).
2. Agent Management: one card, "Central Manager", active. Open it: no Pause/Disable/Delete.
3. Upazila Management: make sure Study Upazila exists and has its standard structure.
4. Agent Management → New agent → Study Assistant → name → Study Upazila / a Union / a Ward →
   Next → Next (note "enforced in M4") → Save & activate → the profile opens.
5. Task Center → "help me prepare for my exam" → Send. Within a few seconds: SUCCEEDED, routing
   result "Study Upazila … Mina", a child task with a "[Demo]" reply, two agent messages.
6. Send "hello there" → FAILED with a readable reason under "Error".
7. The agent's profile: Delete is disabled (it has history); Pause it, send the exam request again
   → FAILED "no active agent"; Activate it again.
8. `./village restart`: the tasks and agents are still there.

## How to verify M2 on the live village
`./village stop && ./village setup && ./village start`, log in, then:
1. Village Overview: Upazilas 0, Unions 0, Wards 0, Offices 1 (Central Administration).
2. Upazila Management → "Create the 6 standard Upazilas" → six cards.
3. Study Upazila card → "Generate Standard Structure" → preview 5 / 45 / 45 → Confirm → Created
   5 / 45 / 45 → Done. Click it again: "Nothing to create".
4. Tab "Tree view" → expand Study Upazila → expand a Union → 9 wards, Class Routine … Daily
   Academic Reporting.
5. Union Management (pick Study Upazila): New Union, edit it, delete it (type its name).
6. Ward & Office Management (pick a Union): edit a ward inline. With 9 wards there is no
   "Add ward" button, only "Maximum 9 wards per Union"; delete a ward → the button comes back.
7. Tab "Templates" → Business Upazila → fill in ward names → Save → generate Business.
8. Overview again: the four counts match.

## Health check 2026-11-29 (DEV-NIGHT-01 Part 1)
- pytest: **478 passed, 1 skipped** (shellcheck not installed), 94 s.
- Vitest: **218 passed** (16 files).
- `npm run build`: OK (`tsc --noEmit` clean; JS bundle 496.8 kB, 144.0 kB gzip; service worker
  precaches 10 files).
- Alembic: **one head, `0010`**. `bash -n village`: OK. `git status`: clean before this session.
- The live village was **not running** at the time of the check (no uvicorn process). It was not
  started, migrated or touched; `frontend/dist` was rebuilt by `npm run build` (same code).
- Odd, not fixed (harmless): Starlette's TestClient deprecation warning about `httpx2` (already
  listed under "Broken & known issues"). Nothing else.

## DEV-PREP-01 — health check, push, v2 docs link (2026-11-29, no app changes)
- Repo: `main`, clean, 4 commits ahead of `origin/main` before the push (`54dbed9`, `d114918`,
  `1ecd4de`, `3dcd4a3`). The stale copy `~/ai-agent-village` still exists (last commit `22dc5b7`);
  not touched.
- pytest **503 passed, 1 skipped** (shellcheck not installed). Vitest **240 passed** (18 files).
  `npm run build` OK (Vite's > 500 kB chunk warning). `bash -n village` OK.
- Live village: `./village start` first refused (database at 0010, code needs 0011) and doctor
  had 1 FAIL (migration). The live DB was copied with SQLite's backup API to the session
  scratchpad, then `./village setup` (alembic → 0011, which only adds `conversation` and
  `chat_message`) and `./village start`. Doctor: **no failures**. Left running.
- Smoke test on 127.0.0.1:8000 (curl): `GET /api/health` **200** (`status: ok`, `db_ok`, WAL,
  `demo_mode: true`); `GET /api/activity/recent` **401** without a session and **200** with one
  (20 items); `GET /api/events` **200** `text/event-stream`, first frame `: connected` at once,
  stream held open until the 5 s timeout. The session for the test was a temporary row made with
  `security.create_session` (the owner's password was not used) and deleted afterwards (1 row;
  the token answers 401 now).
- Pushed `main` (`ec23c1e..3dcd4a3`). GitHub CI run 46266483823: **failure** — backend job 3
  failed / 501 passed (the `.venv` problem in "Broken & known issues", same 3 tests as the
  earlier runs); frontend jobs (Node 22 Vitest + build, Node 20 build) passed.
- Docs: `docs/SPEC.md` links `docs/ASSISTANT.md` (one line under the title). `docs/DECISIONS.md`
  already had D-V2-01..04 with the owner's text, so nothing was added there.
- Not checked by the assistant (by eye, in a browser): the "Pending +1 in < 2 s" live update and
  the amber ring.

## DEV-M7-A — CI fix, D-AI-01, first chat brain (2026-11-29) — SUPERSEDED by DEV-M7-B
- Part 1 (`444abcc`, DEV-CI-01): the CI backend job makes the repo `.venv` like `./village setup`
  and runs `../.venv/bin/pytest`. Run **46268839582**: all 3 jobs green (backend 504 passed).
- Part 3 (`b87e27a`, M7-A): the chat provider interface `app/ai/providers.py` (async
  `stream(system, history)`, `DemoProvider`, Claude stub), `persona.py` (Village Assistant prompt),
  `brain.py`, `GET /api/ai/settings`, `PUT /api/ai/brain`, `POST /api/ai/test`, Control Room →
  Settings → AI brain, provider badges in the chat, plain-words failure + Demo fallback. These parts
  remain. The opt-in cloud brain it added (key in `data/.env`, never contacted with a real key) was
  removed in DEV-M7-B; its full record is in git history (`b87e27a`, and this file before
  DEV-WRAP-01). CI run **46271299068** green after a test fix (`b9320cb`).

## DEV-M7-B — cloud brain out, Ollama in (D-AI-01 revised, 2026-11-30)
Started in an earlier session (left uncommitted); finished and committed in DEV-M7-B-FINISH.
- Removed: the M7-A cloud provider module, its key routes and settings, and the key field in
  Settings. No source file in `backend/` or `frontend/src` mentions it any more (one stale,
  git-ignored `__pycache__` file of the old module is left on disk; harmless).
- `app/ai/ollama.py`: `OllamaProvider` on `http://127.0.0.1:11434` (fixed, no proxy), default
  `qwen2.5:1.5b`, streaming `/api/chat` (NDJSON), `num_ctx` 2048, `num_predict` 512, `keep_alive`
  5m, last 6 messages, 60 s read timeout (3 s connect). `list_models()` = `GET /api/tags`;
  `test_connection()` = one tiny non-streaming call, returns the seconds taken.
- API (`app/api/ai.py`, all need a session): `GET /api/ai/settings`, `PUT /api/ai/brain`
  (`demo`|`ollama`), `PUT /api/ai/ollama-model`, `GET /api/ai/ollama-models`, `POST /api/ai/test`.
  Audit: `ai.brain_changed`, `ai.model_changed`.
- Migration **0012**: `chat_message.model` (nullable, `op.add_column`) — the badge per answer.
- Chat: badge "Ollama · <model> (local)" or "Demo". Any Ollama failure → "**Ollama could not
  answer:** <plain reason>" + the Demo reply; half-way stop keeps the text and says why.
- Settings → AI brain: Demo / Ollama switch, model dropdown from `/api/tags`, Test connection
  (OK + seconds, or the plain error). Wizard: Demo / Ollama only (Ollama also switches the brain).
  Doctor: `ai:` line (`python -m app.aicheck`) — WARN if Ollama is chosen but not reachable or the
  model is not pulled, INFO when Demo is chosen; never FAIL.
- `docs/DECISIONS.md`: D-AI-01 revised; D-M7A-01/02/05 marked superseded; D-M7B-01..05 added.
- **Real checks (assistant, this PC, 2026-11-30):**
  - Live village (after `./village setup` → 0012, `./village start`), with a temporary session
    row (deleted afterwards): `GET /api/ai/ollama-models` → `["qwen2.5:1.5b"]`;
    **`POST /api/ai/test` → OK: "Ollama answered with qwen2.5:1.5b in 5.3 s (it said "OK")."**
    The live brain choice was left on **Demo** (the owner switches it).
  - Scratch server (own DB/.env, port 8041, `python -m app.main`): wizard with Ollama → brain
    `ollama`, health `demo_mode: false`; "Explain photosynthesis in two short sentences." →
    streamed real answer in 2.3 s (15 pieces, `provider: ollama`, `model: qwen2.5:1.5b`; it gave
    one sentence, not two). Model set to `notpulled:1b` → Test connection says "not pulled …
    `ollama pull notpulled:1b`" and chat answers with that reason + the Demo reply.
- Tests: `test_m7_ai.py` rewritten for Ollama (20 tests, mocked transport); `ai.test.tsx` 9 tests.
- **NOT tested:** Ollama stopped / timeout for real (mocked only — Ollama was left running);
  Bangla answers; answer quality of a 1.5B model; RAM use next to Chrome (1.6 GB was free before
  the test). The browser UI of Settings → AI brain was not clicked through by the assistant
  (Vitest only).

## Owner decisions applied (DEV-M7-B-FINISH, 2026-11-30)
- Communication History → **M9** (D-OWN-01). Already on M9 in `nav.ts`; the "ASSUMPTION" note
  there is replaced.
- Documents page intro now says "Search, notes and summaries come in M10." (D-OWN-02).
- Routes are code-split (D-OWN-03): `App.tsx` loads every page except Chat, Login and the wizard
  with `React.lazy`; the `<Suspense>` ("Loading…") is in `AppShell` around the `<Outlet>`, so the
  sidebar stays. Build: main chunk **310.5 kB** (96.0 kB gzip), was 519 kB; **no > 500 kB
  warning**. The service worker precaches 33 files (the page chunks too), so offline still works.
  Tests: three tests that read a heading right after navigating now use `findByRole`, and
  Testing Library's wait limit is 3 s (`src/test/setup.ts`) because the first import of a lazy
  page is slow on a loaded runner. No assertion removed.
- Live agent 2 renamed "Study AssistantMina" → **"Study Assistant Mina"** through
  `PATCH /api/agents/2` on the live village (audit `agent.updated`), with a temporary session row
  that was deleted afterwards. No SQL write.
- Bangla work verbs (D-OWN-04) and Strict / Discuss modes (D-OWN-05): recorded as **planned for
  M9**; not built.
- Not checked in a real browser by the assistant: the "Loading…" moment when a page chunk loads.

## DEV-UI-01 — Claude-style chat home layout (2026-11-30, frontend only)
- Empty chat: "Good morning / afternoon / evening, <chairman name>" (this PC's clock; the name
  is the village's `chairman_name`, not hard-coded) and the input centered in the page. After
  the first message (or when a chat with messages is opened) the messages fill the page and the
  input sits at the bottom. The `<form>` keeps its place in the React tree, so the textarea is
  not re-created when it moves (tested: same element before and after sending).
- Input: big rounded box, grows with the text up to 208 px (~8 lines) then scrolls; icon-only
  Send (arrow) / Stop button inside the box, bottom-right; Enter sends, Shift+Enter = new line.
- Chip under the input: "Demo" or "Ollama · <model>"; links to `/settings#ai-brain` (the AI brain
  section now has `id="ai-brain"` and scrolls into view).
- The "Demo mode: fixed rules…" line is gone from the empty state (the chip says it).
- "Sidebar collapsible" was read as the chat page's **conversation list** (the Claude-like left
  panel), desktop only: a toggle in the chat header, remembered in `localStorage`
  (`village.chat.sidebar`, every access in try/catch). On phones the list stays a drawer
  ("Show chats"). The Control Room navigation sidebar was not changed.
- Tests: Vitest **254 passed** (19 files; 6 new in `chat.test.tsx`: greeting/chip text, centered →
  bottom, opened chat at the bottom, Enter / Shift+Enter, fold + remember, blocked
  localStorage; 2 old assertions about the removed line now check the chip). The phone-width
  test now stubs `matchMedia` with `vi.stubGlobal` — before, it replaced it for the rest of the
  file. `npm run build` OK, no size warning. pytest not re-run (no backend change).
- Looked at for real (headless Chromium from the playwright-skill, scratch server on port 8041
  with its own DB — not the live village): desktop 1280×800 and phone 390×844. Empty: greeting
  and box in the middle; after "help": box at the bottom; 10 lines → box 208 px; page width =
  viewport (no sideways scroll); folded list stays folded after reload; chip → Settings with
  the AI brain section in view.
- The live village serves the new frontend from `frontend/dist` (rebuilt); no restart needed. An
  installed PWA may show the old page until its update toast is accepted.
- Not checked: Firefox/Safari, a real phone, the look in the owner's own browser.

## DEV-UI-01 badge fix — "Rules" for fixed-rule replies (2026-11-30)
- Items 1–6 and 8 of the second DEV-UI-01 brief were already done in `ca4ede0` (see "DEV-UI-01"
  above); this adds item 7.
- Backend (`app/api/chat.py` `answer_for`, `app/chat.py` `RULES_PROVIDER`): when the Ollama brain
  is on, replies made by fixed rules — `help`, `status`, work → Task and @mentions — are sent and
  saved with `provider: "rules"`. AI answers keep `ollama` + the model; in Demo mode every reply
  keeps `demo`; a failed Ollama answer that Demo replaced keeps `demo`. No migration (the column
  is a free `String(32)`). Rule replies saved before this change keep their old "Demo" badge.
- Frontend: `PROVIDER_LABEL.rules = "Rules"`.
- Tests: pytest **534 passed, 1 skipped** (shellcheck not installed): the Ollama rules test now
  expects `rules` for all four (sent and saved) + 2 new (Demo mode keeps `demo`; AI answer keeps
  `ollama` next to a rule reply). Vitest **256 passed** (19 files; 2 new: streamed `help` with
  Ollama on → "Rules"; saved Rules / Ollama / Demo badges side by side). Build OK, no size warning.
- Real check (scratch server, real Ollama): `help`, `status`, "remind me to water the plants" →
  `rules`; "What is 2+2? One word." → `ollama` / `qwen2.5:1.5b`.
- **⚠ Live village outage (assistant's fault), about 1–2 minutes around 20:46–20:48.** The scratch
  check `export`ed `VILLAGE_ENV_FILE` / `VILLAGE_DB_PATH` / `VILLAGE_PORT`, and the
  `./village restart` meant for the live village ran in the same shell: it stopped the live
  village (shared PID file) and started a copy on the scratch config (port 8041, scratch DB). The
  live database was not touched. Fixed at once: the stray copy was stopped and the live village
  started with those variables unset; doctor **no failures**, port 8000, scheduler running (2
  jobs), migration 0012. The live chat brain is **Ollama** (chosen by the owner) and doctor's
  `ai:` line PASSes. The live village now runs the Rules-badge code.
- Not checked in a browser: the Rules badge on the live page (Vitest + API only).

## DEV-UI-02 — two chat UI fixes (2026-11-30, frontend only)
1. **Stale "Cannot reach the Village server…" banner** (chat page). Cause: the chat list load set
   the error but a later successful load never cleared it. Fix: `api.ts` remembers a network
   failure and, on the first response after it, calls `onServerReached` listeners (`request`,
   document upload and the chat stream all report). The chat page marks connection errors
   (`isConnectionError`) and clears them on that signal, when the live stream is back to "live",
   or when the chat list loads again. Other errors (e.g. a 500) stay until dealt with.
   Only the chat page uses this; other pages keep their own error handling (not changed).
2. **Header pill said "DEMO" while Ollama was the brain.** Cause: it showed `village.ai_mode` (the
   wizard's setting), not the chat brain. Fix: new `src/brain.ts` store (loaded once from
   `GET /api/ai/settings`); the pill (`BrainPill`, desktop header and phone "More" sheet) and the
   chip under the chat input both read it; Settings → AI brain publishes every change, so the pill
   follows at once. Shows nothing until the brain is known (no wrong "Demo" flash). The Overview
   page's "AI mode" row and the wizard still show the wizard's `ai_mode` (not changed).
   Limit: the brain choice is not on the live stream (app_meta has no topic; adding one is a
   backend change), so **another tab or device** sees a change only after a reload.
- Tests: Vitest **260 passed** (19 files). New: banner clears on the next successful call; on a
  stream reconnect; a 500 error is not cleared; pill = Demo / Ollama from the chat brain even when
  the wizard's `ai_mode` says the opposite (and the chip agrees); pill follows a change in
  Settings. The two recovery tests were checked to FAIL with the fix switched off. Old tests that
  expected "Ollama: not tested" in the pill now test the new pill. `npm run build` OK, no size
  warning. pytest not run (no backend change).
- Headless Chromium on the scratch server (port 8041, own DB; scratch variables set inline on the
  one command, no `./village` command used): pill OLLAMA with the chip "Ollama · qwen2.5:1.5b";
  choosing Ollama / Demo in Settings flipped the pill without a reload. The banner was not
  checked in a browser (Vitest only). The live village was not touched; it serves the rebuilt
  frontend (no restart needed).
- Seen, not fixed (out of scope): `/settings#ai-brain` scrolls the AI brain section's top edge
  under the sticky header (`scroll-mt-4` is smaller than the 64 px header).

## DEV-M7-C — the chat brain reads village facts (read-only, 2026-11-30)
- `app/ai/context.py` `village_facts(db)`: before each Ollama answer a "Village facts" block is
  added to the system prompt (`answer_for` → `system_prompt(name, facts=…)`). Contents: open tasks
  (max 10, newest first: #id, title, status, agent, priority; built-in health checks left out),
  the pending approval count, agents that are not disabled (max 15: name, role, "paused"), the
  next 5 runs of schedules that are not paused (village timezone). SELECTs only; it reads no
  task input/output/description, approval arguments, agent instructions, memories, sessions or
  `.env` values. Demo mode and rule replies (`help`, `status`, work) do not use it.
- **Due dates: tasks have no due-date field** in this schema, so the block cannot list one; it
  shows the priority instead and says "Tasks have no due dates in this village." (no data
  invented; adding due dates would be a schema change).
- Size: kept under 600 tokens by a cautious estimate (ASCII ≈ 4 chars/token, every other
  character = 1 token, e.g. Bangla); names cut to 40–60 characters; if still too big, items are
  dropped from the longest list and "… and N more" is shown. Real measurement: Ollama counted
  **507 prompt tokens** for persona + facts + one question (the estimate said 517).
- Persona: answer questions about tasks / agents / approvals / schedules ONLY from the facts; if
  not there, say "I don't see that in the village." The old "you have NO access" rule is gone.
- Help text (Ollama on): "The model can read your open tasks, agents and schedules (read-only)."
- Scroll fix: the AI brain section's scroll margin is `5rem + safe-area inset` (the sticky header
  is `min-h-16` + the same inset). Headless Chromium via the chat chip: desktop section top 196 px
  vs header bottom 64 px; phone (390 px) 92 vs 64 — visible below the header at both sizes.
- Tests: pytest **543 passed, 1 skipped** (shellcheck not installed): 9 new in
  `tests/test_m7c_context.py` (empty village, contents and order, closed / health-check / disabled
  left out, size cap with 40 Bangla tasks and 40 agents and with a tiny budget, the estimator,
  no secrets — `.env` values, password, task input/output/description, agent instructions,
  approval args — reading writes nothing, Ollama gets the facts and the rule, persona, help
  text). Vitest **261 passed** (1 new: `#ai-brain` scrolls into view with the margin class).
  `npm run build` OK, no size warning.
- **Real check** (scratch server on port 8041, own DB; scratch variables set inline on the one
  command, never exported; no `./village` command used; live village PID 257694 the same before
  and after, health 200). Real `qwen2.5:1.5b`; the facts held 2 queued, unassigned tasks and 1
  agent:
  - "What tasks are open?" (9.7 s) → "There are two open tasks in the village: 1. #2 write the
    monthly shop report — This task is queued and requires no specific agent 2. #1 help me
    prepare for my physics exam — This task is also queued and also requires no specific agent.
    Tasks have no due dates in this village." — correct facts; "requires no specific agent" is the
    model's wording for "not assigned yet".
  - "Which agents do I have?" (1.0 s) → "Central Manager (Village Manager)" — correct.
  - "When is my dentist appointment?" (0.7 s) → "I don't know when your dentist appointment is."
    — no invented fact, but **not the exact sentence** "I don't see that in the village." (a
    1.5B model does not follow the wording reliably).
- Not tested / limits: a village with many schedules on the real model; Bangla questions; long
  chats — with 6 history messages of up to 512 tokens each, persona + facts + history can pass
  num_ctx 2048, and how Ollama trims then (whether the system prompt is kept) was **not
  checked**. The live village was **not restarted**: it serves the scroll fix (frontend rebuilt)
  but its chat uses the facts only after `./village restart`.

## DEV-ROUTE-01 — work requests never fail on missing keywords (2026-11-30)
- **"remind me …"** (also "please/can you remind me …") → a task of the new kind **`reminder`**,
  ASSIGNED to the **Central Manager**, no Upazila or keyword needed. The reply says plainly that
  the village does **not** send a message at a set time yet: the reminder is the open task.
- **No keyword match** for other work: with Ollama as the brain, `central_manager.ai_route` asks
  the model to pick ONE agent from the real list of active agents (short prompt, `num_predict` 16,
  temperature 0, 30 s timeout). The answer must be exactly one listed name (case, quotes, `@`,
  `**` and a full stop are forgiven; a name two agents share never counts). Invalid / no answer /
  Ollama down, or Demo mode → a task of the new kind **`general`**, kept by the Central Manager.
  The chat says which: "routed by keyword (…)", "picked by AI (Ollama · <model>), because no
  keyword matched", or "general task, kept by the Central Manager" (+ why the AI could not pick).
- **Held tasks** (`reminder`, `general`): ASSIGNED to the Central Manager, the worker never runs
  them (`_next_step` skips them), so they stay open — the village facts list them as "personal
  reminder, open" / "general task, open" — until the Chairman **cancels** them. No migration
  (`task.kind` has no CHECK constraint). The Task Center's routing panel says so.
- An **AI pick is stored** in `task.input["routing"]`; the worker delegates to that agent (if still
  active) instead of routing again. The worker's own path (requests from the Task Center): keywords
  → AI pick (Ollama) → held as `general` with the reason in its output. **Nothing is FAILED any more
  just because nothing matched.** The daily report counts held tasks as requests.
- Keywords (Study): added `lab`, `lab report`, `report`, `nlp`, `presentation` (`assignment`,
  `homework`, `class`, `course`, `quiz` were already there).
- Village facts: empty lists are explicit — "Open tasks: none." and "Pending approvals: 0." — and
  the persona says a "none" IS a fact ("There are no open tasks."). New persona line: when asked
  which tasks/agents/schedules there are, list each (#number and title), not only a count.
- **Found in the real check and fixed:** in one chat, after the rule reply to "remind me …", the
  model answered "what tasks are open?" by copying that rule reply word for word. Now exchanges
  answered by rules or the Demo fallback (and the question that got them) are not sent to the model
  as history; the facts carry what they changed.
- Tests: pytest **569 passed, 1 skipped** (shellcheck not installed) — 25 new in
  `tests/test_route01.py` (3 remind-me phrasings, 9 study words, keyword hit, AI pick valid and
  kept for the worker, 5 invalid answers, Ollama down, shared names, Demo fallback, Task Center path
  held / AI-picked, facts) + 1 in `test_m7_ai.py` (rule/demo exchanges stay out of the history).
  Changed old tests that expected FAILED for "no match" (now held, same reasons checked):
  `test_m3_tasks.py` (7), `test_m6_chat.py` (1), `test_m4` daily report, `test_m5` overview counts,
  `test_m6_documents` (queue goes on), `test_m7c_context` (empty wording), the history test
  (Ollama-made history). Vitest **264 passed** (3 new: AI-pick text, held reminder/general text in
  the Task Center). `npm run build` OK, no size warning.
- **Real check** (scratch server 8041, own DB, variables inline on the one command, never exported,
  no `./village` command there; live village PID 383628 unchanged, health 200). Real qwen2.5:1.5b:
  - "remind me to submit NLP lab report tomorrow" → Task #4, kind `reminder`, ASSIGNED, agent
    Central Manager, no error (0.4 s, badge Rules).
  - "what tasks are open?" in the same chat, three fresh chats (after the fixes): run 1 listed all
    6 open tasks by # and title incl. the new reminder; run 2 listed all 7 with details; run 3 said
    "8 open tasks" (right) but listed only 4 titles without numbers (it merged the repeated
    reminders). Before the history fix it once copied the rule reply instead of answering.
  - "make a packing list for my trip" (no keyword; one Study agent "Mina") → "picked by AI (Ollama ·
    qwen2.5:1.5b)" → Mina, stored for the worker (the scratch worker is off, so the delegation
    itself was not run there; it is covered by pytest).
- **Known limits:** held tasks can only be **cancelled** — there is no "mark done" yet (the status
  rules do not allow ASSIGNED → SUCCEEDED; a small API + button would be needed). Reminders send no
  notification at a time. Plain "report" ties with other areas: "write the monthly shop report" now
  goes to Study (report 1 = shop 1, Study comes first); before it went to Business. The AI pick
  blocks the single task worker for up to 30 s when Ollama is slow. A 1.5B model does not always
  list every task (see run 3).

## DEV-WRAP-01 — docs match the code (2026-12-01, docs only)
- `README.md`: chat-first intro; status table M6 built, M7 Parts A–C; new feature sections "Chat
  home (M6)" and "AI brain (M7)" (Demo with no AI, Ollama on this PC, read-only facts, "remind me"
  / work → Task, Rules / Ollama / Demo badges); Ollama setup steps (`ollama pull qwen2.5:1.5b`,
  Settings → AI brain); updated "Not there yet", architecture diagram (worker + scheduler built,
  optional Ollama), migrations 0001–0012, test counts, roadmap. New hero screenshot
  `docs/screenshots/chat-home.png` (1440×900, Demo mode: a "remind me" reminder Task #1 and
  `status`), taken headless against a scratch server (`python -m app.main`, own `.env`/DB/log dir,
  port 8051, variables inline, no `./village` command; killed afterwards). The older M2
  screenshots are kept and labelled as such.
- `CHANGELOG.md` (new): one line per piece of work of 2026-11-29/30 with its commit.
- `docs/DECISIONS.md`: D-AI-01 and the M7-A section reworded; the superseded cloud-brain decisions
  (D-M7A-01/02/05) dropped (git history `b87e27a`); D-M7A-03/04/06 kept, now for Ollama.
- This file: M7-A section condensed, "Last session", "Next", a third open decision ("report"
  keyword), two stale known-issue lines fixed (brain sees no data; M2 not confirmed).
- A case-insensitive grep for the old cloud brain's name over README, CLAUDE.md, PROGRESS.md and `docs/`: no hits; in `CHANGELOG.md`
  only the M7-B line. "M6 Documents" and "not pushed" remain only in two lines of this file that
  explain old numbering/history on purpose (Status and Roadmap notes).
- Tests (no code changed): pytest **569 passed, 1 skipped** (shellcheck); Vitest **264 passed**
  (19 files); `npm run build` OK (no size warning); `bash -n village` OK. The build rewrote
  `frontend/dist` from the same code. Live village (PID 504139, port 8000) not touched.
- Commit `aed2443`, pushed; CI run **46481912022**: all 3 jobs green (backend, Vitest + build on
  Node 22, build on Node 20).

## How to test Ollama (owner)
Ollama runs on this PC; nothing leaves it. The village only talks to `http://127.0.0.1:11434`.
1. Check Ollama is up and has the model: `ollama list` should show `qwen2.5:1.5b`. If not:
   `ollama pull qwen2.5:1.5b`. If nothing answers, start it (`ollama serve`, or
   `systemctl status ollama` if it was installed as a service).
2. Open the village → **Control Room → Settings → AI brain**. The model list should show
   `qwen2.5:1.5b`.
3. Click **Test connection**. Expected: "OK … Ollama answered with qwen2.5:1.5b in N s". The first
   test after a while loads the model into RAM (a few seconds); the assistant's test took 5.3 s.
4. Choose **Ollama (local)** under "Chat brain".
5. Go to **Chat**, start a new chat, ask an open question, e.g. "Explain photosynthesis in two
   short sentences". Expected: the answer streams in with the badge **Ollama · qwen2.5:1.5b
   (local)**. It is a small model: short, sometimes wrong.
6. Also check: "উত্তর বাংলায় দাও: আকাশ নীল কেন?" (Bangla — not tested yet), `status` (Demo badge,
   real numbers), "remind me to water the plants" (still a Task card).
7. Failure check: stop Ollama (`systemctl stop ollama` or quit `ollama serve`), ask again →
   "**Ollama could not answer:** Ollama is not running …" then the Demo reply. `./village doctor`
   shows a WARN `ai:` line. Start Ollama again afterwards.
8. To go back: choose **Demo** in Settings → AI brain.

## Night log (DEV-NIGHT-02)
Overnight run, 2026-12-01/02, one small task per commit (owner's list, in order).

- **DEV-OPS-01 — per-instance PID file.** `./village` derives the PID file from the database file
  + port (`run/village.pid` stays for `data/village.db` on 8000, the live village; others get
  `run/village-<port>-<hash>.pid`); `stop`/`status` refuse when the config is invalid instead of
  guessing; `status` prints the PID file. New `tests/test_ops01_pidfile.py` starts two real
  scratch instances on two ports and stops them independently. pytest 572 passed + 1 skipped,
  Vitest 264 passed, build OK. Commit `8119959`, CI run **46491945132**: all 3 jobs green.
- **DEV-TASK-01 — due dates + mark done.** Migration **0013** (`task.due_at`, nullable, indexed,
  `op.add_column`). `app/due.py` parses "tomorrow at 9am / at 10am / in 2 hours / on Friday at
  5pm / tonight at 8" in the village timezone (Asia/Dhaka); a day without a time, an hour without
  am/pm ("at 7"), "later"/"next week" or a past time → the reply asks, **no task is created, nothing
  guessed**. "next Friday" = the coming Friday. `POST /api/tasks/{id}/done` (reminder/general,
  ASSIGNED only; via RUNNING so the transition table is unchanged) + "Mark done" button in the
  Task Center; due time in the Task Center, the chat card and the brain's village facts.
  pytest 606 passed + 1 skipped, Vitest 266 passed (one unrelated Vitest failure seen once while
  pytest ran in parallel; 3 reruns green, not identified), build OK. Not checked in a browser.
  Commit `25e0d68`, CI run **46493444495**: all 3 jobs green.
- **DEV-TASK-02 — reminder at the due time.** Migration **0014** (`task.reminded_at`). New
  `app/reminders.py`: a system job ("system:reminders", in-memory job store, not counted as a
  schedule job) runs every minute **and once at start**; a due, open reminder is claimed with a
  conditional UPDATE (`reminded_at IS NULL`) → fires exactly once, posts "⏰ Reminder: …" with the
  task card to its chat. `GET /api/tasks/reminders`, `POST /api/tasks/{id}/snooze` (default 10 min).
  Frontend: `ReminderAlerts` toast on every page (Done / Snooze 10 min; "Desktop alerts" button asks
  for browser-notification permission once, on click), chat card Done / Snooze. **Real check** on a
  scratch server (port 8031, real APScheduler): a 1-minute reminder fired ~52 s after due (the
  check is once a minute); one that came due while the server was stopped fired at once on start;
  another restart → still no duplicate. Toast + browser notification **not checked in a real
  browser** (Vitest only). pytest 613 passed + 1 skipped, Vitest 274 passed, build OK.
  Commit `cc83f31`, CI run **46495131094**: all 3 jobs green.
- **DEV-CHAT-01 — long chat safety.** `fit_history` (`app/ai/context.py`): the system prompt
  (persona + facts) is never trimmed; the oldest of the last-6 messages are dropped until history +
  system + the 512-token answer fit in num_ctx 2048 (cautious token estimate + 64 margin); the
  newest question is always kept, cut in the middle (head + tail, with a mark) only if it alone is
  too long. Logged when it trims. **Real check against qwen2.5:1.5b**: a long chat sent unfitted
  was 1801 real prompt tokens (no room left for the answer); fitted, 1256 real tokens (estimate
  1435, so the estimate errs on the safe side). Side finding for DEV-QA-01: in that synthetic test
  the model answered "There are no open tasks." although the facts listed 10. pytest 620 passed +
  1 skipped, Vitest 274 passed, build OK. Commit `5cc7289`, CI run **46496548668**: all 3 jobs green.
- **DEV-UX-01 — easier start.** Empty chat: 4 suggestion chips ("What tasks are open?", "status",
  "help" send at once; "remind me to … tomorrow at 9am" fills the input with the cursor where the
  task goes). The assistant's bubble shows animated "thinking…" until the first word arrives. Chat
  task cards: **Cancel** for any open task, **Done** for held tasks (Snooze for fired reminders).
  `help` now mentions reminder times. Frontend + help text only; **not checked in a browser**.
  pytest 620 passed + 1 skipped, Vitest 277 passed, build OK. Commit `063c7ce`, CI run
  **46497346934**: all 3 jobs green.
- **DEV-PERF-01 — speed.** Warm-up in the background (never waited for) at village start (if
  Ollama is the brain), when the brain is switched on, and when the model changes: one `/api/chat`
  with the current system prompt (persona + facts), `num_predict 1`, the chat's own `num_ctx`
  2048, `keep_alive 5m` — so Ollama has the model loaded AND the prompt prefix cached. Every answer
  logs "first word after X s" and "answered in Y s" (village.log). Flag `VILLAGE_MODEL_WARMUP`
  (default on; tests off). **Real check, qwen2.5:1.5b, scratch server**: cold first word 5.4 s;
  load-only warm-up 4.3 s; prompt-priming warm-up after a cold start **0.57 s**, then 0.11 s. The
  client saw the first SSE token at the same moment the server logged it (5.46 vs 5.43 s): no
  buffering. Note: the facts header holds the current minute, so the cached prefix beyond the
  persona is reused only within the same minute. pytest 628 passed + 1 skipped, Vitest 277, build OK.
  Commit `7856533`, CI run **46499471017**: all 3 jobs green.
- **DEV-ROUTE-02 — keyword ties.** `classify` now also reports every Upazila sharing the top
  score (`tied`); `route()` never acts on a tie. Chat: with Ollama on, the AI picks among the
  **tied Upazilas' agents only** (an answer naming anyone else is refused); without Ollama, or if
  the AI cannot choose, the reply is NOT DONE and asks which one, with `@Agent` examples — **no
  task is created**. Task Center / worker: AI pick among the tied, else held as a general task
  whose output names the tie. `classify` itself still returns the first in order (kept for the
  existing test), but nothing routes by it on a tie. pytest 633 passed + 1 skipped, Vitest 277,
  build OK. Commit `856b358`, CI run **46500446056**: all 3 jobs green.
- **DEV-QA-01 — accuracy pass.** 15 fixed prompts on a scratch server with **real qwen2.5:1.5b**
  → `docs/QA-chat.md` (prompt, answer, correct, seconds). Final run: **15/15 correct** (9 by
  rules, 6 by the model; model answers 0.6–2.4 s). **Bug found + fixed:** "Which reminders are due
  tomorrow?" — the model listed a reminder due *today*, and stayed wrong even after the facts said
  "due today (…)"/"due tomorrow (…)". Now "what is due today/tomorrow / anything overdue?" is
  answered **by rule from the database** (Overdue/Today/Tomorrow/Later); the facts keep the day
  words. Not fixed (owner's call): "What tasks are open?" sometimes gets only a count from the
  model. pytest 642 passed + 1 skipped, Vitest 277, build OK. Commit `cb19560`, CI run
  **46502581233**: all 3 jobs green.
- **End of run:** live village stopped once, DB backed up (SQLite backup API, scratchpad),
  `./village setup` (→ **0014**), `./village start`, `./village doctor` → **no failures** (Ollama
  reachable, migration 0014, scheduler running). Live log: warm-up loaded qwen2.5:1.5b + prompt in 6.1 s.

## Long-run log (DEV-LONG-01)
Unattended run, 2026-12-01, owner away. One task per commit, in the owner's order.

- **DEV-WORK-01 — agents do real work with Ollama.** New `app/ai/work.py`: with the AI brain on
  Ollama, an agent's task (direct `@Agent`, routed request, scheduled) is one non-streamed
  `/api/chat` call from the agent's role prompt (num_ctx 2048, num_predict 700, 120 s). The system
  appends **DONE / PARTLY DONE** under the result, or fails the task with **"NOT DONE — reason"**
  (model said so, Ollama down/timeout/model missing). Demo work unchanged. The Demo tool phrases
  now live in `rule_tools()` and apply to Ollama work too (a send-message request carries the
  model's draft into the approval). Central Manager report names the model instead of "[Demo] …
  No AI model was used". Chat task card + Task Center show a **Result** block (Markdown, folded
  over 600 chars; for a routed request it is the agent's own result). **Real check, scratch server
  port 8041, qwen2.5:1.5b** (pytest running in parallel): "@Mina make a 5-day study plan …" →
  SUCCEEDED in 30.7 s, model reported PARTLY DONE ("exam format and time needed"); "make short
  revision notes on tokenization" → routed by keyword to Mina, SUCCEEDED in 38.9 s. Not checked in a
  browser. Known limit: the single task queue waits up to 120 s per task while the model writes.

- **DEV-UX-02 — hide what is not built.** New `GET/PUT /api/preferences` (`app_meta` row
  `pref.show_upcoming`, no migration; audited as `settings.preferences`). Sidebar (desktop, drawer
  and the phone's "More" sheet) lists only built pages unless Settings → **Interface → "Show upcoming
  features"** is on (off by default); the "Claude API — later" option in Settings → AI brain and the
  "coming in M12" sentence follow the same switch. The routes of unbuilt pages still exist (a typed
  URL shows the honest "Coming in M<n>" page). Four frontend tests that asserted "every page is
  listed" now cover both states. Not checked in a browser.

- **DEV-WORK-02 — keep results.** Every finished agent result (chat card Result block, and the
  Task Center's own output of a direct/scheduled task) has **Save as note** and **Download .md**.
  Save as note: pick the scope — the agent's notes (default), its Upazila's memory, or Village
  memory — through the existing `POST /api/memory`, so the scope rules and the customer-data
  refusal for Village memory apply; the note is the result without the system's "DONE" line plus
  "(From task #N, Agent: title)", cut to the 4000-char memory limit. It is listed on the Memory page
  like any memory. Download .md is made in the browser (`# title`, task/agent/time line, the whole
  result). Frontend only, no backend change. Vitest 284, build OK. Not checked in a browser.

- **DEV-WORK-03 — recurring reminders.** Migration **0015** (`schedule.action` 'task'|'reminder',
  `schedule.weekday`, `schedule.conversation_id`; `op.add_column`, downgrade removes reminder
  schedules). New `app/recurring.py` parses "remind me every day at 9pm to …", "… every Monday at
  8am …", "every 2 hours …" (also without "remind me" when the message starts with "every" and is
  clear); unclear repeats (no time, "at 7" without am/pm, under 5 minutes, "every weekend") get
  **NOT DONE** with a question and nothing is created. The chat creates a **reminder schedule**
  (custom, owned by the Central Manager, audited) — no task yet. Each occurrence creates **one**
  held reminder task due at the scheduled time (UNIQUE run key → never twice, also after a restart;
  after downtime missed runs fold into one), which the existing once-a-minute check fires once
  (chat card + toast). When the next occurrence comes, an earlier one that fired but was not marked
  done is closed as CANCELLED with the reason (never marked done for the owner). Weekly = a
  "daily" trigger with a weekday (CronTrigger day_of_week). Schedules page: "reminder" badge,
  "→ a ⏰ reminder for you in the chat", Pause / Delete as for any schedule; `schedule` writes now
  publish the "tasks" hint so the page updates. `help` lists it. **Real check, scratch
  server port 8041 (real APScheduler):** "remind me every 5 minutes to stretch my back" → schedule
  "every 5 minutes", first due 10:14:44 Dhaka; occurrence #6 created AND fired at 04:14:44 UTC (chat
  card); at 04:19:44 occurrence #8 was created and #6 (fired, not done) became CANCELLED "Not marked
  done before the next occurrence …". Downtime/restart check: see the DEV-WORK-04 entry. pytest
  685 passed + 1 skipped (with WORK-04 in the tree, its route list fixed after), Vitest 285, build OK.
  Not checked in a browser.

- **DEV-WORK-04 — failed tasks: reason + Retry.** `POST /api/tasks/{id}/retry` (FAILED top-level
  request / @agent / scheduled task only; once per task; refused while its agent is paused or gone):
  a **new** task with the same title, description and input (attempt n+1), linked both ways
  (`input.retry_of` on the new one, `input.retried_as` on the old one, which stays FAILED with its
  reason); a request is routed again (an old AI pick is not reused), a direct/scheduled task goes
  to the same agent; when the old task came from a chat, the new card is posted there
  ("🔁 Retry of task #N"); audited `task.retried`. Chat card + Task Center: a **one-line reason**
  (for a request whose delegated task failed: the agent's own reason, not "None of the delegated
  tasks succeeded …"), a **Retry** button, "Retried as #N" / "Retry of task #N" links.
  Vitest 287, build OK; pytest (WORK-04 tests 5/5; full suite in the DEV-WORK-03 run, route list
  fixed after). Not checked in a browser.
  **DEV-WORK-03 downtime check (scratch, real APScheduler):** the village was stopped 04:21–04:25:10 UTC across
  the 04:24:44 occurrence → after the start exactly ONE occurrence (#9, due 04:24:44) was created and
  fired at 04:26:14 (the card says "shown late"); #8 (fired, not done) → CANCELLED with the reason;
  a second restart at 04:26:35 created and fired nothing new. 3 reminder posts in the chat for 3
  occurrences.

- **DEV-M9-A — daily brief.** New `app/brief.py` + a scheduler system job "system:brief" (every
  minute and once at start, in-memory store like the reminder check). At the owner's time (default
  **08:00**, village timezone Asia/Dhaka) it posts ONE assistant card in the chat **"Daily brief"**
  (made on first use): due today, overdue, open tasks, failed since yesterday's brief time (with the
  one-line reason), pending approvals — counted by rule, no AI. The day is claimed first with a
  conditional UPDATE of `app_meta` "brief.last_day", so never twice a day (also after restarts); a
  village started after 08:00 still gets that day's brief once. All counts 0 → skipped (day used
  up). Settings → **Daily brief**: on/off + time (`pref.brief_on`, `pref.brief_time` via
  `/api/preferences`, HH:MM checked). **Real check (scratch, real APScheduler):** the
  village started at 10:18 Dhaka (after 08:00) posted the brief once in a new chat "Daily brief"
  (overdue 1, open tasks 2, failed 0, approvals 0); three later restarts that day posted nothing
  more. Tests: `test_m9a_brief.py` (skip, once a day, off, time, new day). Not checked in a browser.

- **DEV-M9-B — remember / forget.** New `app/remember.py`: "remember that …" / "remember: …" in
  the chat → a **VILLAGE** memory written by the Chairman (audited, on the Memory page); customer
  data (e-mail/phone) is refused with NOT DONE (the memory rules), nothing saved. The brain's
  village facts now end with **the owner's 5 newest personal memories** (VILLAGE scope, written by
  the Chairman; 120 chars each) inside the same 600-token budget; the persona says so and that it
  cannot save/delete itself. "forget …" finds ONE matching personal memory by words and **asks**
  ("Reply yes to delete it"); only "yes" in the same chat within 10 minutes deletes it (audited);
  any other message keeps it; several matches → list, nothing asked. `help` mentions both.
  Decision (reversible, see "Needs owner decision"): personal = VILLAGE scope, so every agent with
  village-memory read access can read these notes. **Real check (scratch, real qwen2.5:1.5b):** "remember
  that my NLP exam is on Friday 12 December at 10am" → memory #1; new chat "When is my NLP exam?" →
  "Your NLP exam is scheduled for Friday, 12 December at 10:00 AM." (1.98 s, from the facts);
  "forget my NLP exam" → asked; "yes" → deleted; "When is my NLP exam?" → "I don't see that in
  the village." Tests: `test_m9b_remember.py`.

- **DEV-M9-C — feedback.** Migration **0016** (`feedback` table: one rating per chat answer or task,
  partial UNIQUE index; ideas have no target). 👍/👎 under every assistant answer in the chat (the
  rating comes with `GET …/messages`) and on every agent result block; clicking again removes it.
  Feature ideas: "idea: …" in the chat, or Settings → **Feedback & feature ideas**. Settings →
  **"Export feedback + feature ideas (.md)"** downloads `GET /api/feedback/export.md`: counts, 👎
  first (with the owner's question and the answer / the task result), 👍, then the ideas — written
  for Claude Code. Feedback changes nothing else. **Real check (scratch, API only):** 👍 on a chat
  answer, 👎 on task #1, "idea: …" in the chat → the export listed 👎 (with the agent's result), 👍
  (with the owner's question) and the idea. The buttons were **not clicked in a browser** (Vitest
  only). Tests: `test_m9c_feedback.py`, `feedback.test.tsx`.

- **DEV-QA-02 — real-work QA.** 10 prompts (notes, e-mail draft, routed week plan, two recurring
  reminders, an unclear repeat, remember, a memory question, forget + yes, a real failure + Retry)
  run on the scratch server with **real qwen2.5:1.5b** → `docs/QA-chat.md` ("Chat QA 2"). **Bug
  found + fixed:** the model put its `STATUS:` line first or wrote two, so it stayed in the result
  and the report said DONE; now every STATUS line is removed wherever it is, the most cautious claim
  wins, and a "NOT DONE" with a real result (≥ 200 chars) is PARTLY DONE (not thrown away).
  **10/10 correct after the fix** (2 wrong before). Not fixed: the model sometimes invents details
  (school subjects in a week plan); agent work takes 10–40 s. pytest 706 passed + 1 skipped,
  Vitest 291, build OK.

## In progress
- Nothing half-done. DEV-LONG-01 is committed and pushed.

## Needs owner decision
1. **Node 20 vs 22** (see "Broken & known issues"): raise the minimum to Node 22, or pin
   Vitest/jsdom to versions that still support Node 20?
2. Ward names for the Business / Career / Research / Project / Personal templates (asked
   2026-11-17; not re-checked since).
3. **"report" keyword: Study or Business?** Since DEV-ROUTE-01 Study has `report` / `lab report`,
   so "write the monthly shop report" ties (report 1 = shop 1). Since DEV-ROUTE-02 a tie is no
   longer sent to Study by list order: the AI picks among the tied (Ollama on) or the owner is
   asked. Still open: should `report` stay a Study keyword at all?

4. **"What tasks are open?" by rule?** (DEV-QA-01) qwen2.5:1.5b sometimes answers only "There are 3
   open tasks" without the list. A rule answer would be exact and instant (like `status` and the new
   "what is due today?"), but the model would no longer phrase it. Kept as a model answer for now.

5. **Agent work: one switch?** (DEV-WORK-01, D-WORK-01) With Settings → AI brain on Ollama, EVERY agent
   writes its results with the local model; there is no per-agent choice (the `provider` field of an
   agent is not used for it). Keep one switch, or add a per-agent setting?
6. **Personal memories in VILLAGE scope** (DEV-M9-B, D-M9B-01): "remember that …" goes to village
   memory, which agents with village-memory read access can also read. Keep, or a separate
   "owner only" scope (needs a migration)?
7. **Daily brief in its own chat** "Daily brief" (DEV-M9-A, D-M9A-01) — or in the newest chat?
8. **Recurring reminder occurrences** (DEV-WORK-03): a fired occurrence that is not marked done is
   CANCELLED when the next one comes (so open tasks do not pile up). OK, or keep them all open?

Answered (kept as a record; details in `docs/DECISIONS.md`):
- D-AI-01 → revised 2026-11-30: **Ollama** local brain (the M7-A cloud brain removed).
- Communication History → **M9** (D-OWN-01). Documents text → **M10** (D-OWN-02, done).
- Bundle size → **code-split now** (D-OWN-03, done: no 500 kB warning).
- Live agent 2 name → renamed to **"Study Assistant Mina"** (done, via the API).
- Bangla work verbs (D-OWN-04) and Strict / Discuss agent modes (D-OWN-05) → **planned for M9**.

## Broken & known issues
- ~~**`./village` keeps ONE PID file (`run/village.pid`) whatever `VILLAGE_DB_PATH` /
  `VILLAGE_PORT` say.**~~ — fixed in DEV-OPS-01 (2026-12-01): one PID file per database file +
  port. Old text kept as history: With the live village running, `./village start` for a scratch database
  answers "already running" (with the live PID) and `./village stop` stops the LIVE village. This
  happened on 2026-11-26 (see "Last session"). Not fixed (outside DEV-M6-A); until then, start
  scratch servers with `python -m app.main` and their own `VILLAGE_ENV_FILE`, not `./village`.
- ~~**The live village is stopped** since 2026-11-27 00:01 (see "Last session"). Its database is
  still at 0009.~~ — resolved 2026-11-29 (DEV-PREP-01): `./village setup` migrated the live
  database to **0011** and `./village start` left it running on 127.0.0.1:8000.
- `VILLAGE_SECRET_KEY` is required and generated, but nothing uses it yet (session tokens are
  random and stored hashed). It is reserved for future signing needs.
- AI: since DEV-WORK-01 agents' TASKS use Ollama when it is the AI brain (else Demo). The chat can use Ollama
  (M7-B; the assistant ran a real Test connection and one real chat answer — **owner check
  pending**). The Anthropic key in the wizard API is only stored; **Anthropic was never
  contacted**; its chat provider is a stub.
- Ollama (M7-B) limits: since DEV-M7-C the brain sees read-only village facts (tasks, approvals,
  agents, schedules), but no memories or documents. The Settings page
  reads the AI settings once when it opens (not live). The Stop button keeps the shown part, but
  the open request to Ollama closes only when Python cleans up the generator. Real "Ollama
  stopped" and timeout behaviour is mocked only. RAM: ~1.6 GB was free before the test with
  Chrome open; the 1.5B model fits, a bigger one may not.
- `docs/ASSISTANT.md` §6 still says "D-AI-01 pending" (the owner's verbatim spec text, not
  edited); `docs/DECISIONS.md` has the revised D-AI-01.
- `GET /api/health` `demo_mode` is false when an Anthropic key is set or the Ollama brain is
  chosen — even if Ollama is not running at that moment.
- `village.ai_mode` (from the wizard) and the chat brain (`app_meta.chat_provider`) are two
  settings: choosing Ollama in the wizard sets both; Settings → AI brain changes only the chat
  brain.
- Login lockout is stored in SQLite since APP-01 (it survives a restart). Sessions are not
  cleaned up on a schedule (expired rows are deleted at the next login).
- **Node 20 cannot run the frontend tests.** Vitest 5.1 and jsdom 31 declare Node >= 22.12 /
  22.22 and their workers crash on Node 20.20 (`undici` fails to load). The build still works on
  Node 20, and react-router 8.5 also declares Node >= 22.22 (warning only). So CI tests on Node 22
  and only builds on Node 20 — a deviation from the brief ("Node 20"). `frontend/package.json`
  still says `engines.node >= 20.19` and CLAUDE.md says "Node >= 20"; neither was changed.
  **Owner decision needed:** raise the minimum to Node 22, or pin Vitest/jsdom to versions that
  support Node 20.
- ~~**GitHub CI is red (backend job).**~~ — fixed in DEV-M7-A Part 1: the backend job creates the
  repo `.venv` like `./village setup` and runs `../.venv/bin/pytest`. Run 46268839582: all 3 jobs
  green, backend **504 passed** (the runner has shellcheck, so the shellcheck test ran and passed
  there too). The README still has no CI badge.
- Study wards show the same text twice (name and responsibility), because the SPEC gives one
  label per ward and both fields were seeded with it. Edit either in the Templates tab.
- Templates: default wards can be added/removed (1–9, DEV-M2-FIX-01), but Unions still cannot
  be added to or removed from a template.
- Wards cannot be renumbered or reordered; deleting a ward leaves a gap in the numbers. Upazilas
  and Unions have a `sort_order` in the API but no reorder control in the UI.
- Deleting an Upazila/Union/Ward is not blocked by agents: the agents of the deleted offices
  are kept, lose their office and are disabled (M3 Part A).
- The org pages load the whole tree (`/api/org/tree`) and reload it after every change. Fine for
  the standard structure (6 Upazilas → 270 wards was measured at 5 queries); not paginated.
- Org names are compared exactly: "Garden" and "garden" count as two different names.
- A session model/migration mismatch from M1 was fixed in the model only (`session.user_id` now
  declares the index that migration 0002 already created); no schema change.
- The "Coming in M<n>" numbers in `frontend/src/nav.ts` (M5 map, M6 documents, M7 commerce +
  integrations, M8 reports, settings, backup, health, M9 AI Model Settings) are partly an
  assumption — only "backup = M8" and "AI Model Settings = M9" were given. Agent Chat is gone
  (the Chat home replaces it); **Communication History is M9 — confirmed by the owner on
  2026-11-30** (D-OWN-01).
- The small-screen layout was only spot-checked: the Ward page at 420 px wide has no horizontal
  overflow. The other pages and the drawer were checked at desktop width only.
- `./village setup` runs `npm ci` every time, as specified, so each run reinstalls
  `node_modules` (a few seconds here).
- shellcheck is not installed on this PC, so the everyday test run skips that test
  (`sudo apt install shellcheck` to enable it). It was run once with shellcheck 0.11.0 from a
  scratch install during DEV-DOCS-01 and `village` passed.
- M4 limits, on purpose or not yet built:
  - The four SENSITIVE tools are placeholders. Approving records the approval; nothing is sent,
    deleted, paid or published.
  - `agent.request_info` records a message; no agent answers it by itself.
  - Only three Demo phrases ask for a tool (send message, remember, what do you remember). The
    other real tools cannot be triggered from the browser until a real AI provider exists (M9).
  - The agent health check is a task in the same single-worker queue: if a provider call ever
    hangs, the worker is blocked and the health check cannot run either. The Demo provider cannot
    hang; real providers (M9) need their own timeouts.
  - A schedule for a paused or disabled agent still creates its task every run; each one FAILS
    with the reason. Pause the schedule too.
  - The daily report time (21:00) and the health check interval (10 min) can be paused but not
    changed in the UI. A changed village timezone reaches the scheduler at the next start.
  - Customer-data detection sees e-mail addresses and phone numbers only.
  - Existing agents were not given the new memory tools by the migration; tick them per agent.
  - ~~While open, the Approval Center asks the server every 5 s, Schedules every 10 s, the
    sidebar badge every 20 s, and the Task Center every 1.5 s~~ — gone since DEV-M5-FIX-01: these
    pages follow the live stream.
  - Downgrading a database below 0007 and upgrading again does not give agents back tools that
    did not exist before 0007 (memory.*, org.read, the sensitive ones).
- SQLite re-uses the id of a deleted agent for the next new agent (only an agent without history
  can be deleted, and only the newest id is re-used). Audit entries keep `agent_name`, so the two
  can be told apart, but a filter by `agent_id` shows both.
- A refused tool call fails the whole task. That is right for Demo Mode; a real AI provider
  (M9) should get the refusal back and may continue.
- **Flaky under load (DEV-LONG-01):** Vitest `pwa.test.tsx` › "install hint … installs on request"
  failed once while backend tests ran at the same time; 3 reruns alone passed. Not fixed (timing).
- The live village serves `frontend/dist`: every `npm run build` during a run changes the live UI
  before its backend is restarted (as in earlier night runs). Fixed by the restart at the end.
- Starlette prints a deprecation warning that its TestClient will prefer `httpx2` over `httpx`;
  harmless today.

## Last session
**DEV-LONG-01 (2026-12-01, owner away)** — 9 tasks (WORK-01..04, UX-02, M9-A/B/C, QA-02), see "Morning report"
(top) and "Long-run log (DEV-LONG-01)". Live village backed up, migrated to 0016 and restarted once at the end;
doctor no failures.

## Run before (DEV-NIGHT-02)
**DEV-NIGHT-02 (overnight 2026-12-01/02)** — 8 small tasks, see "Morning report" (top) and "Night log
(DEV-NIGHT-02)". Live village migrated to 0014 and restarted once at the end; doctor no failures.

## Session before (DEV-WRAP-01)
**DEV-WRAP-01 (2026-12-01), docs only** — README, new `CHANGELOG.md`, this file and
`docs/DECISIONS.md` brought in line with the code; mentions of the old cloud brain removed outside the CHANGELOG
history line (the superseded M7-A details stay in git history, `b87e27a`). No app code changed.
Commit `aed2443`, pushed; CI run **46481912022**: all 3 jobs green. Tests under "DEV-WRAP-01".

Summary of the work day it wraps up (2026-11-29/30, one line each in `CHANGELOG.md`):
- **DEV-PREP-01** health check + push; **DEV-CI-01** CI backend job fixed (green since).
- **M7-A** chat provider interface + Settings → AI brain; **M7-B** the brain is now **Ollama**
  on this PC (`qwen2.5:1.5b`, real Test connection OK); **DEV-M7-C** the brain reads read-only
  village facts.
- **DEV-UI-01** Claude-style chat home + "Rules" badge; **DEV-UI-02** stale offline banner fixed,
  header brain pill.
- **DEV-ROUTE-01** "remind me …" → reminder Task; unmatched work → AI pick or a held general
  Task, never FAILED.
- **⚠ Live outage (assistant's fault), ~1–2 min on 2026-11-30 20:46–20:48**: scratch variables
  were exported and a `./village restart` in the same shell stopped the live village through the
  shared PID file. Fixed at once; the cause is still in the CLI (Next item 2).
- Live village: running on 8000, migration 0012, chat brain **Ollama** (chosen by the owner).

## Next
1. **Owner browser check of DEV-LONG-01** (and the unconfirmed DEV-NIGHT-02 screens) — see "Morning report".
2. (unchanged) Then M8 Voice per the v2 order, when the owner says so.
3. **Pending owner checks** — M5: the Pending +1 / amber ring on the live village; Settings → AI
   brain click-through ("How to test Ollama (owner)"); Bangla answers from Ollama (never tested).
4. **Open decisions** — see "Needs owner decision" #1–8.
5. M9 leftovers not built: Strict/Discuss agent modes (D-OWN-05), "teach an agent a rule", the
   suggestions inbox and its 3-a-day limit, Bangla work verbs (D-OWN-04).

## Session before last (DEV-M7-B-FINISH, 2026-11-30)
DEV-M7-B-FINISH (2026-11-30). Commits on `main`:
`d95c588` test (tasks race), `ddbe0fa` (M7-B, Ollama local brain, D-AI-01 revised),
`chore: owner decisions applied (docs text, code-split, agent name)`, and this PROGRESS cleanup.
Pushed `ec362fd..842c6ae`. CI run **46433808940**: frontend jobs green, backend **1 failed /
532 passed** — `test_the_base_url_is_fixed_to_this_pc` called `get_settings()` without the test
env fixture, so it read the real `data/.env` locally (and passed) but found none on CI. Fixed:
it now checks `Settings.model_fields` (no `.env` read); shown failing before / passing after
with `VILLAGE_ENV_FILE=/nonexistent/.env`. CI run **46434479679** on that fix (`92d195d`): **all 3 jobs green** — backend 533 passed
(the runner has shellcheck), Vitest 248 passed, Node 20 build OK. The next run (46435041394, a
docs-only commit) failed 1 Vitest test: `org.test.tsx` breadcrumb test read the Unions page's
breadcrumb right after its heading, before the page's data came (a race that the lazy pages
make more likely; it had also failed once locally). Fixed with `waitFor` (same expected value).
CI run **46435874781** on that fix (`d5ebd64`): **all 3 jobs green**.
- Assistant slip, no harm done: one shell line renamed the real `data/.env` for a moment and the
  next line renamed it back (same file, mode 600, mtime unchanged; the village kept running).
- Tests (final run): pytest **532 passed, 1 skipped** (shellcheck not installed); Vitest **248
  passed** (19 files); `npm run build` OK, **no > 500 kB warning**; `bash -n village` OK.
- Live village: was stopped (stale PID file) at the start. DB backed up (SQLite backup API) to the
  session scratchpad, `./village setup` (→ **0012**), `./village start`, `./village doctor`
  **no failures** (`ai:` INFO — Demo chosen). Left running, chat brain still **Demo**.
- Real Ollama Test connection: **OK, qwen2.5:1.5b, 5.3 s**. Details in "DEV-M7-B".
- One flaky test fixed (`tasks.test.tsx`, waits for `aria-current`); no assertion removed.

## Earlier: DEV-M7-A
DEV-M7-A (2026-11-29): `ci:` fix, D-AI-01 (first version), M7-A chat brain and a `test:` fix. Pushed;
CI run 46271299068 green. Superseded by M7-B. Before it, DEV-NIGHT-01 (M6 Chat A–C, committed
2026-11-29 and **pushed the same day in DEV-PREP-01**, `ec23c1e..3dcd4a3`).

## Previous session
- DEV-DOCS-02 (2026-11-27), docs only: `docs/ASSISTANT.md` (the owner's Spec v2 text, verbatim);
  D-V2-01..04 and D-AI-01 (PENDING) in `docs/DECISIONS.md`; a "Read order" note in `CLAUDE.md`;
  the v2 roadmap in this file and in `README.md`. No application code, migration or test was
  changed. pytest and Vitest were run anyway: pytest 478 passed + 1 skipped, Vitest 218 passed.
- Before it, at the owner's request: `./village setup && ./village start` (live database now at
  0010, village running on port 8000) and `git push` of `main` (5c29752..7c525ab).

## Session before
- DEV-M6-A (2026-11-26): one commit on `main`, "M6 Part A: documents upload, storage, text
  extraction" (pushed 2026-11-27). pytest 478 passed + 1 skipped, Vitest 218 passed, build OK,
  `bash -n village` OK. Migration 0010; deps per D-M6-01 (the owner chose python-multipart when
  asked, and gave the D-M6-01 wording).
- **⚠ The live village was stopped by the assistant.** For the final check the assistant ran
  `./village setup / start / doctor / stop` with `VILLAGE_ENV_FILE`, `VILLAGE_DB_PATH` (scratch)
  and `VILLAGE_PORT=8014`. `start` read the shared `run/village.pid`, said "already running
  (PID 1318624)" — the live village on port 8000 — and the following `stop` sent it SIGTERM.
  `logs/village.log` shows a clean shutdown at 00:01:27. The live database was checked read-only
  afterwards: still at 0009, no `document` table. The assistant did **not** restart it, because
  the new code needs the live database migrated first: run `./village setup && ./village start`.
- `npm run build` (part of the tests) rebuilt `frontend/dist`, which the live village serves:
  until `./village setup` + start, the new frontend would talk to an old backend.
- `data/documents/` was added to `.gitignore`.
- Not done: Parts B (FTS5 search, notes, summaries) and C (Document Manager page, PDF reports).

## Earlier session
- DEV-M5-FIX-01 follow-up, map labels + cleanups (2026-11-22): one commit on `main` (pushed since).
  - Items 1 and 2 (long Upazila names, "Ward 1: Ward 1") were **already done** in 5ef5a1f: the
    map wraps or shrinks long names, keeps the full name in `<title>`, and the server sends
    `Ward.label`. This session found three frontend places that still built "Ward n: name"
    themselves: the ward picker in the agent forms (`components/agents.tsx`), the Ward card's
    accessible name and the Wards page breadcrumb (`pages/Wards.tsx`). They now use
    `wardLabel()` in `components/org.tsx`, the same rule as the server.
  - New tests: `frontend/src/test/labels.test.ts` (same name, different name, long Upazila and
    Ward names). Vitest 211 passed (15 files), pytest 437 passed + 1 skipped, `npm run build`
    OK, `bash -n village` OK.
  - Not checked in a browser this session; the map rule itself was browser-checked in 5ef5a1f.
    The live village on port 8000 was not rebuilt: `./village stop && ./village setup &&
    ./village start` to see the picker/breadcrumb change.
  - `docs/DECISIONS.md` exists (fixed decisions F1–F10 plus D-UI-01). Nothing was added.
  - Data, reported only, not changed: in the live database agent 2 is named
    "Study AssistantMina" (missing space or a mistyped name). Rename it in Agent Management if
    that is not intended. The database was only opened read-only.
  - The audit text for a deleted ward still says e.g. `Ward 1 'Ward 1'` (`api/org.py`); audit
    entries are history and were left alone.
  - Note: the live-updates work (SSE, D-UI-01) is already committed in 5ef5a1f, although this
    brief calls that decision pending. Nothing about it was changed.

## Older session
- DEV-M5-FIX-01 (2026-11-17): one commit on `main`, "M5 fix: live updates over SSE and map label
  fixes" (pushed since). Tests pass (pytest 437 + 1 skip, Vitest 205). No migration, no new
  dependency. Decision D-UI-01 is in `docs/DECISIONS.md`.
- The live village (running on port 8000) was not touched. To use it:
  `./village stop && ./village setup && ./village start` (rebuilds the frontend).
- Two local folders in the project root, `.ipynb_checkpoints/` and `anaconda_projects/` (Jupyter /
  Anaconda, not from this project), are now in `.gitignore` at the owner's request — not committed,
  not deleted.
- Final run before the commit: pytest 437 passed + 1 skipped, Vitest 205 passed (14 files),
  `tsc --noEmit` OK, `bash -n village` OK.
- Waiting for: the owner's check (see "How to verify DEV-M5-FIX-01 on the live village"); the
  milestone for Agent Chat and Communication History (parked on M9); the ward names for the
  Business/Career/Research/Project/Personal templates; the Node 20 vs 22 decision; the first CI
  run on GitHub.
