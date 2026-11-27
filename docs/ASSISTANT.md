# Village Assistant — Spec v2 (chat-first)

This extends docs/SPEC.md. Where they differ, THIS file wins.

## 1. The idea
AI Agent Village is the owner's personal working environment: open it, see a simple chat (like Claude), ask anything, give work, get and give suggestions. The village (Upazilas, agents, tasks, map) works behind the chat. It grows as the owner's work grows.

## 2. Design principles
- Simple first: chat is the home page. Everything else is one click away.
- Less complex, high performance: fewer screens and options, fast and reliable. Hide unused features instead of adding more.
- Owner arranges it: rename, add, hide or reorder Upazilas, agents, sidebar items and home widgets from the UI, no code.
- Correct over clever: never invent facts, numbers, progress or "done" work. Say "I don't know" or "not tested" when true.
- Local first: data stays on this PC. Cloud AI only when turned on, per provider, with a visible badge.
- Light: Ryzen 7 5700G, 8 GB RAM, no GPU, alongside Chrome.
- Grows: new work area = new Upazila/agent made from chat, no code change.
- Safe: sensitive actions go through Approvals. Agents never get a shell or free file access.

## 3. Main screens
1. Chat (home): conversation list left, chat middle, small status strip on top (running tasks, pending approvals). Markdown, code blocks with copy, Bangla + English.
2. Control Room: existing pages grouped (Overview, Map, Organization, Agents, Tasks, Approvals, Memory, Schedules, Documents later, Settings).
3. Suggestions inbox.

## 4. Chat features
- Ask anything; Village Assistant answers via the AI brain (§6). In Demo mode it answers honestly from rules and says it is in Demo mode.
- Give work ("remind me…", "make a report…", "ask the Study agent…") → Task through Central Manager; inline task card with live status (SSE).
- Inline approvals: Approve / Reject buttons in the chat.
- "@Agent …" talks to that agent directly.
- Read-only context within permission scopes: memory, tasks, schedules, org structure, later documents.
- Every answer shows which provider answered (Demo / Local model / Claude API).
- Conversations saved in SQLite, searchable, rename/delete.
- Streaming answers.

## 5. Agent modes
Every agent and chat session has a mode set by the owner (default per template, changeable any time):
- Strict (worker): does exactly what is asked. No suggestions, no extras, no small talk. Ends every job with a fixed report:
  DONE: what was done + where the result is.
  NOT DONE: what is missing + exact reason (permission, data, approval, error) + what the owner must give.
  PARTLY DONE: done part + not-done part with reason.
  Never DONE unless the system confirms the result exists (task status, saved record/file).
- Discuss (open chat): free conversation on any topic; can suggest and ask back.
- Mode badge on agent and chat. Suggestions come only from Discuss agents and the Village Assistant.

## 6. AI brain (providers)
One provider interface, chosen in Settings: Demo (default, rule-based, no AI claims); Local Ollama (small 1.5B–3B model, private, slow, RAM); Claude API (best, paid, cloud, opt-in). Persona "Village Assistant": short, clear, honest, English by default, Bangla when asked; never claims to be Claude unless the Claude API is active. No provider is "working" until tested on this PC. [Which one is primary: D-AI-01 pending.]

## 7. Voice
Push-to-talk only. Local speech-to-text (English + Bangla). TTS via browser speechSynthesis first; Piper optional later. Optional; app works without it.

## 8. Suggestions (two-way)
- Village → owner: daily brief, deadline nudges, "make an agent for this?" ideas. Scheduler-made; inbox + chat card. Max 3/day, mutable by type.
- Owner → village: 👍/👎 on answers, "remember this" (memory with scope), "teach" an agent a rule, feature ideas saved to an exportable backlog.
- Nothing changes until the owner accepts.

## 9. Grows with work
Create Upazila / agent / schedule from chat → preview → approve → created. Templates editable without code. Later: skills (saved instructions per agent).

## 10. Study helper
Study mode in chat: explain simply, step by step, short examples; quiz; save short notes. Uses memory/notes and (from M10) uploaded documents, and names the source. Easy answer first, details on request.

## 11. Out of scope for now
Always-listening wake word, video, calls, multi-user, cloud hosting, agents running shell commands.
