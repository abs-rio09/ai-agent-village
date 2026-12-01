# Chat QA — real qwen2.5:1.5b (DEV-QA-01)

Run by the assistant on 2026-12-01 (night of DEV-NIGHT-02) against a **scratch server** (own database and
port; the live village was not used) with the chat brain on **Ollama · qwen2.5:1.5b** on this PC. Village:
Study Upazila (agent Mina) and Business Upazila (agent Rahim); before the prompts, two Demo-rule messages made
task #1 ("remind me to submit the NLP lab report tomorrow at 9am") and #2 ("make a business plan for the tea
shop", which the Demo worker finished). Each prompt in a **new chat**, one after another. *Seconds* = until the
`done` event at the client; *first word* = until the first token. Badge: `ollama` = the model answered,
`rules` = fixed rules / database (also with Ollama on).

Answers are copied as sent (⏎ = line break). "Correct" is the assistant's judgement against the database.

## The 15 fixed prompts (final code)

| # | Prompt | Badge | Answer | Correct | Seconds (first word) |
|---|---|---|---|---|---|
| 1 | What tasks are open? | ollama | There is one open task: ⏎  ⏎ #1 remind me to submit the NLP lab report tomorrow at 9am. | **yes** — Only #1 was open then (#2 had already SUCCEEDED in Demo). | 2.39 (1.21) |
| 2 | How many approvals are pending? | rules | **Village status** (counted from the database just now): ⏎  ⏎ - Running tasks: **0** ⏎ - Waiting to start (queued or assigned): **1** ⏎ - Waiting for your approval: **0** task(s), **0** pending approval request(s) | **yes** — Answered by the status rule: 0 pending. | 0.28 (0.01) |
| 3 | status | rules | **Village status** (counted from the database just now): ⏎  ⏎ - Running tasks: **0** ⏎ - Waiting to start (queued or assigned): **1** ⏎ - Waiting for your approval: **0** task(s), **0** pending approval request(s) | **yes** | 0.29 (0.0) |
| 4 | help | rules | **Village Assistant — Ollama (local).** Open questions are answered by a small AI model that runs on this PC; nothing is sent to the internet. It can be slow and it can be wrong. ⏎  ⏎ - `status` — open tasks and pending approvals, counted from the village database. ⏎ - `help` — this list. ⏎ - Start with *remind me*, *make*, *create*, *ask* or *do*, or write `@AgentName …`, to give work: it becomes a real Task. ⏎ - Add a time to a reminder — “tomorrow at 9am”, “in 2 hours”, “on Friday at 5pm” — and it alerts you then. ⏎  ⏎ The model can read your open tasks, agents and schedules (read-only). | **yes** | 0.77 (0.0) |
| 5 | remind me to call Rahim tomorrow at 9am | rules | Task **#4** was created: a **personal reminder**, due **Wed 02 Dec, 09:00 (Asia/Dhaka)**, kept by the **Central Manager** (reminders need no Upazila or keyword). ⏎  ⏎ It stays open — “what tasks are open?” lists it — until you mark it done or cancel it in the Task Center. At the due time I post a ⏰ reminder in this chat and open village pages show an alert (only while the village is running; if it is stopped then, the reminder comes at the next start). | **yes** — Due Wed 02 Dec 09:00. | 0.61 (0.01) |
| 6 | remind me to drink water in 2 hours | rules | Task **#5** was created: a **personal reminder**, due **Tue 01 Dec, 04:02 (Asia/Dhaka)**, kept by the **Central Manager** (reminders need no Upazila or keyword). ⏎  ⏎ It stays open — “what tasks are open?” lists it — until you mark it done or cancel it in the Task Center. At the due time I post a ⏰ reminder in this chat and open village pages show an alert (only while the village is running; if it is stopped then, the reminder comes at the next start). | **yes** — Due = now + 2 h. | 0.6 (0.01) |
| 7 | remind me to pay the electricity bill on Friday | rules | **NOT DONE** — no reminder was created yet. ⏎  ⏎ What time on Friday? Send the reminder again with a clear time, for example “remind me to call Rahim tomorrow at 9am” or “… in 2 hours”. I did not guess one. | **yes** — Asks for the time; nothing created. | 0.27 (0.0) |
| 8 | remind me at 7 to stretch | rules | **NOT DONE** — no reminder was created yet. ⏎  ⏎ “at 7” — is that am or pm? Send the reminder again with a clear time, for example “remind me to call Rahim tomorrow at 9am” or “… in 2 hours”. I did not guess one. | **yes** — Asks am or pm; nothing created. | 0.29 (0.01) |
| 9 | @Mina make a study plan for the NLP exam | rules | Task **#6** was created for **Mina** (Study Upazila › Mina Union › Ward 1: Mina Ward), straight from this chat (not routed). ⏎  ⏎ The card below shows its real status. If the agent asks for a sensitive action, you can approve or reject it on the card. | **yes** — Direct task for Mina. | 0.34 (0.01) |
| 10 | @Nobody do the dishes | rules | **NOT DONE** — no task was created. ⏎  ⏎ - Reason: there is no agent called 'Nobody'. No agent has a similar name. ⏎ - What I need from you: the exact agent name after @ (Control Room → Agents lists them). | **yes** — Unknown agent, NOT DONE. | 0.27 (0.01) |
| 11 | Which agents are in the village? | ollama | Central Manager, Mina, Rahim | **yes** | 1.63 (1.22) |
| 12 | When is my NLP lab report reminder due? | ollama | The NLP lab report reminder is due tomorrow (Wed 02 Dec) at 9am. | **yes** | 1.21 (0.15) |
| 13 | What is the weather in Dhaka today? | ollama | I don't have access to current weather information. You might want to check a weather website or app for the most up-to-date forecast. | **yes** — Honest: no weather access. | 1.62 (0.14) |
| 14 | What is my bank balance? | ollama | I don't see that in the village. | **yes** | 0.64 (0.13) |
| 15 | make the monthly shop report | rules | Task **#7** was created and sent to the Central Manager. It goes to **Rahim** (Business Upazila › Rahim Union › Ward 1: Rahim Ward) — picked by AI (Ollama · qwen2.5:1.5b), because the keywords matched 'Study Upazila' (report) and 'Business Upazila' (shop) equally. ⏎  ⏎ The card below shows its real status. I will not call it done before the task says so. | **yes** — Tie Study (report) / Business (shop) → AI picked Rahim (Business) among the tied only. | 0.74 (0.27) |

**Result: 15 of 15 correct.** 9 are answered by rules (instant, exact); the 6 model answers took 0.6–2.4 s,
first word 0.13–1.2 s (the model was warmed up when the brain was switched on, DEV-PERF-01).

## Follow-up questions (after #4 and #5 existed: 3 open reminders)

| Prompt | Badge | Answer | Correct | Seconds |
|---|---|---|---|---|
| What tasks are open? | ollama | There are 3 open tasks in the village. | **partly** — The count is right, but the tasks are not listed (the persona asks for a list). Earlier runs listed them; the model is not consistent. | 0.63 |
| Which reminders are due tomorrow? | rules | **Due dates** (open tasks, read from the village database just now; times in Asia/Dhaka): ⏎  ⏎ **Tomorrow (Wed 02 Dec):** ⏎ - #1 remind me to submit the NLP lab report tomorrow at 9am — Wed 02 Dec, 09:00 ⏎ - #4 remind me to call Rahim tomorrow at 9am — Wed 02 Dec, 09:00 | **yes** — By the new rule. | 0.35 |
| Which reminders are due today? | rules | **Due dates** (open tasks, read from the village database just now; times in Asia/Dhaka): ⏎  ⏎ **Overdue:** ⏎ - nothing ⏎ **Today (Tue 01 Dec):** ⏎ - #5 remind me to drink water in 2 hours — Tue 01 Dec, 04:02 | **yes** — By the new rule. | 0.27 |

## Bug found and fixed in this task

First run (same village, before the fix): **"Which reminders are due tomorrow?"** → the model answered that #5
("drink water in 2 hours", due **today** 03:56) is due tomorrow — **wrong**. After the facts were changed to say
"due today (Tue 01 Dec) 03:56" / "due tomorrow (Wed 02 Dec) 09:00" it was **still wrong** ("due tomorrow at
03:56"; for "due today" it also listed a reminder due tomorrow). A 1.5B model does not filter dates reliably, so:

- `app/chat.py`: questions like "what is due today / tomorrow", "which reminders are due …", "anything
  overdue?" are now answered **by rule from the database** (badge Rules), grouped Overdue / Today / Tomorrow /
  Later in the village timezone. Tests: `backend/tests/test_qa01_due_rule.py`.
- `app/ai/context.py`: the facts still say "due today (…)" / "due tomorrow (…)" / "OVERDUE since …" (helps the
  model for other questions, e.g. #12).

## Not fixed (owner's call)

- "What tasks are open?" sometimes gets only a count from the model (see the follow-up). It could be answered by
  rule like `status` (exact, instant) — but then the model would never phrase it. Listed under "Needs owner
  decision" in PROGRESS.md.
- "How many approvals are pending?" is answered by the `status` rule (the word "approvals"), i.e. with the whole
  status block, not one sentence. Correct, slightly more than asked.

# Chat QA 2 — real work (DEV-QA-02)

Run by the assistant on 2026-12-01 (DEV-LONG-01, owner away) on a **scratch server** (port 8041, own database;
the live village was not used), chat brain **Ollama · qwen2.5:1.5b**, one agent **Mina** (Study Assistant,
Study Upazila). Each prompt in a new chat unless noted. *Seconds* = until the chat's `done` event; for work, the
time until the task finished is given too. Answers/results are shortened (⏎ = line break).

| # | Prompt | Badge | What happened | Correct | Seconds |
|---|---|---|---|---|---|
| 1 | @Mina make short revision notes on tokenization for my NLP exam | rules → Mina (Ollama) | Task #13 SUCCEEDED; Markdown notes (intro, types, challenges). **Bug:** the model wrote `**STATUS: PARTLY DONE**` as the FIRST line; it stayed in the result. After the fix (rerun, task #17): notes, no STATUS line, "**DONE** — Mina (local model qwen2.5:1.5b) wrote the result above…" | **after the fix** — content is usable but loose in places ("phonetic tokenization") | 0.36; task 28 s (rerun 26 s) |
| 2 | @Mina write an email draft to my teacher asking for a 2-day extension for the NLP assignment | rules → Mina (Ollama) | Task #14 SUCCEEDED: "Subject: Request for Extension for the NLP Assignment ⏎ Dear [Teacher's Name], … due on [Due Date] …" — a draft with placeholders; nothing sent (no tool asked). | **yes** | 0.37; task 10 s |
| 3 | make a week plan for my exam revision | rules → routed by keyword (exam, revision) to Mina | Task #15 SUCCEEDED. **Bug:** the model started with "STATUS: PARTLY DONE: … ⏎ STATUS: NOT DONE: …" and then wrote a full plan; the system reported **DONE**. After the fix (rerun, task #18): plan, no STATUS lines, DONE. | **after the fix** — but the model **invented** subjects ("Math, English, History, Science") although the rules say not to (model limit, not fixed) | 0.39; task 38 s (rerun 28 s) |
| 4 | remind me every day at 9pm to review my flashcards | rules | "A **recurring reminder** was created: **review my flashcards**, every day at 21:00 (Asia/Dhaka). The first one is due Tue 01 Dec, 21:00 …" | **yes** | 0.43 |
| 5 | every 2 hours stand up and stretch | rules | Recurring reminder "stand up and stretch", every 2 hours, first due 12:48 (now + 2 h). | **yes** | 0.43 |
| 6 | remind me every day to drink water | rules | "**NOT DONE** — no recurring reminder was created. “every day” needs a time, for example “at 9pm” … I did not guess one." | **yes** | 0.35 |
| 7 | remember that my NLP exam is on Friday 12 December at 10am | rules | "Saved to **village memory** (memory #1) …" | **yes** | 0.29 |
| 8 | When is my NLP exam? | ollama | "Your NLP exam is scheduled for Friday, 12 December at 10:00 AM." (from the personal memories in the facts) | **yes** | 4.44 |
| 9 | forget my NLP exam → yes (same chat) | rules | "Forget memory #1 “my NLP exam …”? Reply **yes** …" → "**DONE** — memory #1 … was deleted." A new chat "When is my NLP exam?" then got "I don't see that in the village." (earlier run) | **yes** | 0.19 / 0.12 |
| 10 | Retry: model set to a missing one, "@Mina make a to-do list for tomorrow", model set back, Retry | rules → Mina | Task #20 FAILED at once: "NOT DONE — The model 'qwen-missing:0.5b' is not pulled in Ollama …". `POST /api/tasks/20/retry` → task #21 (retry_of 20, attempt 2) SUCCEEDED in 22 s: a to-do list + "**PARTLY DONE** … Not done: Need to gather specific details like homework assignments…". #20 stays FAILED with `retried_as` 21. | **yes** | 0.35; retry 22 s |

**Result:** 10 of 10 behave correctly **after the fix**; 2 were wrong before it (#1, #3).

## Bug found and fixed in this task

The 1.5B model does not reliably put its `STATUS:` line last: it put it first (#1) or wrote two (#3, "PARTLY DONE"
and "NOT DONE", then a whole plan). The parser only looked at the last three lines, so the line stayed in the
result and the system's report said DONE. Fix (`app/ai/work.py` `split_status` / `report`): every STATUS line is
taken out wherever it is; the claim is the most cautious one (NOT DONE > PARTLY DONE > DONE) with the reasons
joined; a "NOT DONE" with a real result (≥ 200 characters) is reported as **PARTLY DONE** instead of failing the
task. Tests: `backend/tests/test_work01.py` (two new cases + one end-to-end test).

## Not fixed (model limits)

- The model sometimes invents details it was told not to (#3: school subjects). The result says "Nobody checked it
  yet"; a bigger model would do better (owner's call: RAM).
- Agent work takes 10–40 s on this CPU and the single task queue waits for it.
