"""Chat with the Village Assistant (M6 Chat, docs/ASSISTANT.md §4).

The rules here work in every mode: "help" and "status" are answered from the database, and
work messages / @mentions become Tasks. Everything else is an open question: the Demo responder
says plainly that it has no AI model, or — when the owner switched the chat brain to Ollama
(D-AI-01 revised, app.ai) — the local model answers it.

The answer is streamed to the browser in small chunks over the per-message SSE response
(D-V2-02).
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import utcnow
from app.due import describe as describe_due, parse_due
from app import recurring
from app.models import Agent, Approval, Schedule, Task
from app.scheduler import village_timezone

DEMO_PROVIDER = "demo"
# A reply made by fixed rules (help, status, work → Task, @mentions) while an AI brain is on: its
# badge says "Rules", so it is not mistaken for an AI answer (DEV-UI-01). In Demo mode every
# reply keeps "demo".
RULES_PROVIDER = "rules"
DEFAULT_TITLE = "New chat"
TITLE_MAX = 120
CHUNK_CHARS = 12  # characters per "token" event

_HELP = re.compile(r"^\s*(help|\?|what can you do|commands|সাহায্য|হেল্প)\b", re.I)
_GREETING = re.compile(r"^\s*(hi|hello|hey|salam|assalamu ?alaikum|good (morning|afternoon|evening)|হ্যালো|সালাম)\b", re.I)
_STATUS = re.compile(r"\b(status|what'?s running|running tasks?|pending approvals?|approvals?|অবস্থা|স্ট্যাটাস)\b", re.I)

# "What is due today / tomorrow?" (DEV-QA-01): answered from the database by rule, because the
# small model mixed up today and tomorrow even with the day words in its facts.
_DUE_QUESTION = re.compile(
    r"\b(due|deadlines?|reminders?|overdue)\b.*\b(today|tonight|tomorrow|this week|overdue)\b"
    r"|\b(what|which|anything)('?s| is| are)? (is |are )?(due|overdue)\b",
    re.I,
)

# Task statuses that are "open" — not finished yet.
_OPEN = ("QUEUED", "ASSIGNED", "RUNNING", "WAITING_APPROVAL")


@dataclass(frozen=True)
class Answer:
    text: str
    provider: str = DEMO_PROVIDER
    agent_id: int | None = None
    task_id: int | None = None


def help_text(brain: str = DEMO_PROVIDER) -> str:
    if brain == "ollama":
        return (
            "**Village Assistant — Ollama (local).** Open questions are answered by a small AI model "
            "that runs on this PC; nothing is sent to the internet. It can be slow and it can be wrong.\n\n"
            "- `status` — open tasks and pending approvals, counted from the village database.\n"
            "- “what is due today?” / “… tomorrow?” — due reminders and tasks, from the village database.\n"
            "- `help` — this list.\n"
            "- *remember that …* — saved to village memory (I see your five newest); *forget …* removes one after you say yes.\n"
            "- Start with *remind me*, *make*, *create*, *ask* or *do*, or write `@AgentName …`, to give "
            "work: it becomes a real Task.\n"
            "- Add a time to a reminder — “tomorrow at 9am”, “in 2 hours”, “on Friday at 5pm” — and it "
            "alerts you then.\n"
            "- *remind me every day at 9pm to …* (or “every Monday at 8am”, “every 2 hours”) — a recurring "
            "reminder; pause or delete it in Schedules.\n\n"
            "The model can read your open tasks, agents and schedules (read-only)."
        )
    return (
        "**Village Assistant — Demo mode.** I am a set of fixed rules, not an AI model: I can only "
        "do what is listed here.\n\n"
        "- `status` — open tasks and pending approvals, counted from the village database.\n"
        "- “what is due today?” / “… tomorrow?” — due reminders and tasks, from the village database.\n"
        "- `help` — this list.\n"
        "- *remember that …* — saved to village memory; *forget …* removes one after you say yes.\n"
        "- *remind me to … tomorrow at 9am* (or “in 2 hours”) — a reminder that alerts you at that time.\n"
        "- *remind me every day at 9pm to …* (or “every Monday at 8am”, “every 2 hours”) — a recurring reminder.\n\n"
        "Open questions get no real answer in Demo mode. A real AI brain comes in M7."
    )


def status_text(db: Session) -> str:
    counts = dict(
        db.execute(
            select(Task.status, func.count())
            .where(Task.status.in_(_OPEN), Task.kind != "health_check")
            .group_by(Task.status)
        ).all()
    )
    pending = db.execute(select(func.count()).select_from(Approval).where(Approval.status == "PENDING")).scalar_one()
    lines = [
        "**Village status** (counted from the database just now):",
        "",
        f"- Running tasks: **{counts.get('RUNNING', 0)}**",
        f"- Waiting to start (queued or assigned): **{counts.get('QUEUED', 0) + counts.get('ASSIGNED', 0)}**",
        f"- Waiting for your approval: **{counts.get('WAITING_APPROVAL', 0)}** task(s), **{pending}** pending approval request(s)",
    ]
    if pending:
        lines += ["", "Open the [Approval Center](/approvals) to decide them."]
    return "\n".join(lines)


def due_text(db: Session, text: str) -> str:
    """Open tasks with a due time, grouped by day in the village timezone, from the database."""
    tz = village_timezone(db)
    now = utcnow()
    today = now.replace(tzinfo=UTC).astimezone(tz).date()
    rows = db.execute(
        select(Task.id, Task.title, Task.due_at)
        .where(Task.status.in_(_OPEN), Task.due_at.is_not(None), Task.kind != "health_check")
        .order_by(Task.due_at, Task.id)
    ).all()
    lowered = text.lower()
    wanted = {"today": 0, "tonight": 0, "tomorrow": 1}
    asked = [days for word, days in wanted.items() if word in lowered]
    groups: dict[str, list[str]] = {"Overdue": [], "Today": [], "Tomorrow": [], "Later": []}
    for task_id, title, due_at in rows:
        local = due_at.replace(tzinfo=UTC).astimezone(tz)
        days = (local.date() - today).days
        line = f"- #{task_id} {title} — {local:%a %d %b, %H:%M}"
        if due_at <= now:
            groups["Overdue"].append(line)
        elif days == 0:
            groups["Today"].append(line)
        elif days == 1:
            groups["Tomorrow"].append(line)
        else:
            groups["Later"].append(line)
    shown = ["Overdue", "Today"] if asked == [0] else ["Tomorrow"] if asked == [1] else list(groups)
    lines = [f"**Due dates** (open tasks, read from the village database just now; times in {tz.key}):", ""]
    for name in shown:
        day = {"Today": f" ({today:%a %d %b})", "Tomorrow": f" ({today + timedelta(days=1):%a %d %b})"}.get(name, "")
        if lines[-1] != "":
            lines.append("")  # a blank line: else Markdown joins the header to the list above
        lines.append(f"**{name}{day}:**")
        lines += groups[name] or ["- nothing"]
    return "\n".join(lines)


def rule_answer(db: Session, text: str, brain: str = DEMO_PROVIDER) -> Answer | None:
    """help, status and "what is due today / tomorrow": answered from rules and the database in
    every mode (provider "demo"; the caller marks it "rules" when an AI brain is on)."""
    if _HELP.search(text):
        return Answer(help_text(brain))
    if _DUE_QUESTION.search(text):
        return Answer(due_text(db, text))
    if _STATUS.search(text):
        return Answer(status_text(db))
    return None


def demo_answer(db: Session, text: str) -> Answer:
    """The Demo responder. Honest: it only knows help and status."""
    rule = rule_answer(db, text)
    if rule is not None:
        return rule
    if _GREETING.search(text):
        return Answer(
            "Hello! I am the Village Assistant in **Demo mode** — fixed rules, not an AI model. "
            "Type `help` to see what I can do, or `status` for the village's open work."
        )
    return Answer(
        "I am in **Demo mode**: I have no AI model, so I cannot answer open questions. "
        "I did not guess an answer.\n\n"
        "Type `help` to see what I can do in Demo mode."
    )


def title_from(text: str) -> str:
    """A conversation title from its first message: the first line, cut at a word."""
    first = " ".join(text.strip().split("\n", 1)[0].split())
    if len(first) <= 60:
        return first or DEFAULT_TITLE
    cut = first[:60].rsplit(" ", 1)[0] or first[:60]
    return cut + "…"


def chunks(text: str, size: int = CHUNK_CHARS) -> Iterator[str]:
    """Split the answer into small pieces for the "token" events (whole text, no loss)."""
    for start in range(0, len(text), size):
        yield text[start : start + size]


def like_pattern(query: str) -> str:
    """A LIKE pattern that finds `query` literally (% and _ are escaped with \\)."""
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


# ---------------------------------------------------------------- giving work (M6 Chat C)
#
# A message gives work when it starts with one of the work verbs below (after an optional
# "please" / "can you" / "could you"), or when it @mentions an agent anywhere. Work becomes a
# Task — never a promise in text:
#   - "@Name …"   → a 'direct' task for that agent (case-insensitive name). The task runner works it
#                   like a scheduled task: the agent's tools, permissions and approvals all apply.
#                   "@<Central Manager's name> …" is routed like any request.
#   - otherwise  → a 'request' task for the Central Manager. Its routing is checked FIRST with
#                   the same rules the worker uses; if no agent can take it, nothing is created
#                   and the answer is NOT DONE with the reason.
# An unknown @name gets the closest names and no task.


_WORK = re.compile(
    r"^\s*(?:please\s+|pls\s+)?(?:(?:can|could|would|will)\s+you\s+(?:please\s+)?)?(remind\s+me|make|create|ask|do)\b",
    re.I,
)
_MENTION = re.compile(r"(?<![\w@])@(\S+)")
_IDEA = re.compile(r"^\s*(?:feature\s+)?idea\s*:\s*(.{3,2000})$", re.I | re.S)
_NAME_END = re.compile(r"^(?:$|[\s,.:;!?)\]'\"-])")


def is_work(text: str) -> bool:
    return bool(_WORK.search(text)) or bool(_MENTION.search(text))


@dataclass(frozen=True)
class Mention:
    agent: Agent | None  # None: not found (see `close`) or ambiguous (see `same_name`)
    written: str  # the name as the Chairman wrote it
    rest: str  # the message without the @mention
    close: tuple[str, ...] = ()
    same_name: tuple[Agent, ...] = ()


def find_mention(db: Session, text: str) -> Mention | None:
    """The first @mention of the message, matched against every agent's display name
    (longest name first, case-insensitive, whole name only). None when there is no "@"."""
    first = _MENTION.search(text)
    if first is None:
        return None
    agents = list(db.execute(select(Agent).order_by(Agent.id)).scalars())
    for match in _MENTION.finditer(text):
        after = text[match.start() + 1 :]
        candidates = sorted(agents, key=lambda agent: -len(agent.display_name))
        for agent in candidates:
            name = agent.display_name
            if after[: len(name)].casefold() == name.casefold() and _NAME_END.match(after[len(name) :]):
                same = tuple(a for a in agents if a.display_name.casefold() == name.casefold())
                joined = text[: match.start()] + after[len(name) :]
                joined = re.sub(r"[ \t]+([,.:;!?])", r"\1", re.sub(r"[ \t]{2,}", " ", joined))
                rest = joined.strip(" \t\n,:;-")
                if len(same) > 1:
                    return Mention(agent=None, written=name, rest=rest, same_name=same)
                return Mention(agent=agent, written=name, rest=rest)
    written = first.group(1).rstrip(",.:;!?")
    names = [agent.display_name for agent in agents]
    lowered = {name.casefold(): name for name in names}
    close = difflib.get_close_matches(written.casefold(), list(lowered), n=3, cutoff=0.5)
    # also compare with the first word of each name ("@mina" ~ "Mina Rahman")
    firsts = {name.split()[0].casefold(): name for name in names if name.split()}
    close += [firsts[key] for key in difflib.get_close_matches(written.casefold(), list(firsts), n=3, cutoff=0.6)]
    ordered = tuple(dict.fromkeys(lowered.get(name, name) for name in close))
    return Mention(agent=None, written=written, rest=text, close=ordered)


def _task_title(text: str) -> tuple[str, str]:
    """(title ≤ 200, description ≤ 4000) from a chat message: first line, then the rest."""
    first, _, rest = text.strip().partition("\n")
    title = " ".join(first.split())
    if len(title) > 200:
        title = title[:199].rsplit(" ", 1)[0] + "…"
    return title, rest.strip()[:4000]


def _not_done(reason: str, what_to_give: str) -> Answer:
    return Answer(f"**NOT DONE** — no task was created.\n\n- Reason: {reason}\n- What I need from you: {what_to_give}")


def _agent_path(db: Session, agent_id: int) -> str:
    from app.api.agents import agent_rows_query, location_of  # here: app.api imports this module

    row = db.execute(agent_rows_query().where(Agent.id == agent_id)).first()
    if row is None:
        return ""
    _agent, _template, office, ward, union, upazila = row
    return location_of(office, ward, union, upazila).path if office is not None else ""


def _held_task(db: Session, manager: Agent, kind: str, title: str, description: str, text: str, username: str, conversation_id: int, output: str, due_at: datetime | None = None) -> Task:
    """A task the Central Manager keeps open itself (DEV-ROUTE-01): ASSIGNED, never run."""
    task = Task(
        title=title,
        description=description,
        created_by=username,
        kind=kind,
        assigned_agent_id=manager.id,
        input={"request": text.strip(), "source": "chat", "conversation_id": conversation_id},
        status="ASSIGNED",
        output=output,
        due_at=due_at,
    )
    db.add(task)
    db.commit()
    return task


_STILL_OPEN = "It stays open — “what tasks are open?” lists it — until you mark it done or cancel it in the Task Center."


def _request_task(db: Session, text: str, username: str, conversation_id: int) -> Answer:
    """Work for the Central Manager (DEV-ROUTE-01). Never refused just because no keyword matched:
    "remind me …" → a reminder it keeps; a keyword match → routed; else (Ollama on) an AI pick
    from the real agent list; else a general task it keeps. The reply says which and why."""
    from app import central_manager as manager_rules  # here: it imports app.api, which imports this module

    manager = manager_rules.central_manager(db)
    if manager is None:
        return _not_done("The village has no Central Manager.", "Restart the village so it is restored.")
    title, description = _task_title(text)
    verb = _WORK.search(text)
    if verb is not None and verb.group(1).lower().startswith("remind") and recurring.looks_recurring(text):
        return _recurring_reminder(db, manager, recurring.parse(text), text, username, conversation_id)
    if verb is not None and verb.group(1).lower().startswith("remind"):
        tz = village_timezone(db)
        due = parse_due(text, utcnow(), tz)
        if due.question is not None:  # a time word, but no clear time: ask, never guess (DEV-TASK-01)
            return Answer(f"**NOT DONE** — no reminder was created yet.\n\n{due.question}")
        when = f", due **{describe_due(due.due_at, tz)}**" if due.due_at is not None else ""
        task = _held_task(
            db, manager, manager_rules.REMINDER, title, description, text, username, conversation_id,
            output="Personal reminder, kept by the Central Manager (no routing needed).",
            due_at=due.due_at,
        )
        alert = (
            "At the due time I post a ⏰ reminder in this chat and open village pages show an alert "
            "(only while the village is running; if it is stopped then, the reminder comes at the next start)."
            if due.due_at is not None
            else "No time was given, so there is no alert at a set time — the reminder is the open task."
        )
        return Answer(
            f"Task **#{task.id}** was created: a **personal reminder**{when}, kept by the **Central Manager** "
            f"(reminders need no Upazila or keyword).\n\n{_STILL_OPEN} {alert}",
            agent_id=manager.id,
            task_id=task.id,
        )

    probe = Task(title=title, description=description)  # never added to the session
    routing = manager_rules.route(db, probe)
    how = ""
    if routing.row is not None:
        keywords = ", ".join((routing.details or {}).get("matched_keywords", []))
        how = f"routed by keyword ({keywords})"
    else:
        tied = routing.tied
        among = [upazila.id for upazila, _ in tied] if tied else None
        picked, note = manager_rules.ai_route(db, text, among)
        if picked is not None:
            routing = picked
            because = f"the keywords matched {manager_rules.tie_text(tied)} equally" if tied else "no keyword matched"
            how = f"{(picked.details or {}).get('method', 'picked by AI')}, because {because}"
        elif tied:  # DEV-ROUTE-02: a tie is the owner's choice, never the list order
            return _which_one(db, tied, "" if note == "Ollama is not the chat brain" else f" The AI could not choose either ({note}).")
        else:
            why = routing.reason or "No Upazila or agent was found for it."
            ai_note = "" if note == "Ollama is not the chat brain" else f" The AI could not pick an agent either ({note})."
            task = _held_task(
                db, manager, manager_rules.GENERAL, title, description, text, username, conversation_id,
                output=f"General task, kept by the Central Manager: no Upazila or agent was found for it. {why}{ai_note}",
            )
            return Answer(
                f"Task **#{task.id}** was created as a **general task, kept by the Central Manager** — no routing "
                f"keyword matched.{ai_note}\n\n{_STILL_OPEN} To give it to an agent, send it again with @Name.",
                agent_id=manager.id,
                task_id=task.id,
            )
    agent = routing.row[0]
    request_input: dict[str, object] = {"request": text.strip(), "source": "chat", "conversation_id": conversation_id}
    if how.startswith("picked by AI"):
        request_input["routing"] = routing.details  # the worker delegates to this agent, not routing again
    task = Task(
        title=title,
        description=description,
        created_by=username,
        kind="request",
        input=request_input,
        status="QUEUED",
    )
    db.add(task)
    db.commit()
    where = (routing.details or {}).get("agent_path") or ""
    return Answer(
        f"Task **#{task.id}** was created and sent to the Central Manager. It goes to "
        f"**{agent.display_name}**" + (f" ({where})" if where else "") + f" — {how}.\n\n"
        "The card below shows its real status. I will not call it done before the task says so.",
        agent_id=agent.id,
        task_id=task.id,
    )


def _recurring_reminder(db: Session, manager: Agent, rule: recurring.Recurrence | None, text: str, username: str, conversation_id: int) -> Answer:
    """DEV-WORK-03: "remind me every day at 9pm …" → a reminder SCHEDULE (no task yet). Each
    occurrence later creates one reminder task, which fires once (app.scheduler, app.reminders)."""
    from app import audit, scheduler  # here: scheduler is imported at the top as a module of functions only

    if rule is None or rule.question is not None:
        question = rule.question if rule is not None else "I could not tell how often to repeat it."
        return Answer(f"**NOT DONE** — no recurring reminder was created.\n\n{question}")
    count = db.execute(select(func.count()).select_from(Schedule).where(Schedule.kind == "custom")).scalar_one()
    if count >= scheduler.MAX_CUSTOM_SCHEDULES:
        return _not_done(
            f"there are already {scheduler.MAX_CUSTOM_SCHEDULES} schedules.",
            "delete one in Control Room → Schedules, then send it again.",
        )
    what = rule.what[:200]
    row = Schedule(
        name=f"Reminder: {what}"[:120],
        kind="custom",
        action=scheduler.REMINDER_ACTION,
        agent_id=manager.id,
        request_text=what,
        trigger_type=rule.trigger_type or "daily",
        interval_minutes=rule.interval_minutes,
        daily_time=rule.daily_time,
        weekday=rule.weekday,
        conversation_id=conversation_id,
        paused=False,
        anchor_at=utcnow().replace(microsecond=0),
    )
    db.add(row)
    db.flush()
    trigger = scheduler.describe_trigger(row)
    audit.record(
        db,
        "schedule.created",
        actor=audit.chairman(username),
        agent=manager,
        summary=f"Created recurring reminder '{what}': {trigger} (from the chat).",
        details={"schedule_id": row.id, "trigger": trigger},
    )
    db.commit()
    engine = scheduler.get_scheduler()
    engine.apply(row)
    tz = village_timezone(db)
    upcoming = (engine.job_next_run(row.id) if engine.running else None) or scheduler.next_run_time(row, utcnow(), tz)
    first = f" The first one is due **{describe_due(upcoming, tz)}**." if upcoming is not None else ""
    running = "" if engine.running else " (The scheduler is not running right now, so nothing fires until the village runs again.)"
    return Answer(
        f"A **recurring reminder** was created: **{what}**, {trigger} ({tz.key}).{first}{running}\n\n"
        "Each time I post a ⏰ reminder in this chat and open village pages show an alert — once per occurrence. "
        "Pause or delete it in [Control Room → Schedules](/schedules).",
        agent_id=manager.id,
    )


def _which_one(db: Session, tied: tuple, ai_note: str) -> Answer:
    """A keyword tie without an AI pick: ask the owner which Upazila (DEV-ROUTE-02). No task."""
    from app import central_manager as manager_rules  # here: it imports app.api, which imports this module

    examples = []
    for upazila, _matched in tied:
        rows = manager_rules._active_agent_rows(db, [upazila.id])
        if rows:
            examples.append(f"`@{rows[0][0].display_name}` ({upazila.name})")
    hint = f" — for example {' or '.join(examples)}" if examples else ""
    return _not_done(
        f"this matches {manager_rules.tie_text(tied)} equally, and I do not pick one by list order.{ai_note}",
        f"which one? Send it again with @AgentName{hint}, or add words that name one of them.",
    )


def _direct_task(db: Session, mention: Mention, text: str, username: str, conversation_id: int) -> Answer:
    agent = mention.agent
    assert agent is not None
    if agent.is_central_manager:
        return _request_task(db, mention.rest or text, username, conversation_id)
    if agent.lifecycle != "active":
        return _not_done(
            f"'{agent.display_name}' is {agent.lifecycle}, so it cannot receive tasks.",
            f"activate '{agent.display_name}' in Control Room → Agents, or name another agent.",
        )
    if not mention.rest:
        return _not_done(
            f"the message names '{agent.display_name}' but does not say what to do.",
            f"the job itself, for example “@{agent.display_name} make a study plan for Friday”.",
        )
    title, description = _task_title(mention.rest)
    task = Task(
        title=title,
        description=description,
        created_by=username,
        kind="direct",
        assigned_agent_id=agent.id,
        input={"request": mention.rest, "source": "chat", "conversation_id": conversation_id, "mention": agent.display_name},
        status="ASSIGNED",
    )
    db.add(task)
    db.commit()
    where = _agent_path(db, agent.id)
    return Answer(
        f"Task **#{task.id}** was created for **{agent.display_name}**" + (f" ({where})" if where else "") + ", "
        "straight from this chat (not routed).\n\n"
        "The card below shows its real status. If the agent asks for a sensitive action, "
        "you can approve or reject it on the card.",
        agent_id=agent.id,
        task_id=task.id,
    )


def give_work(db: Session, text: str, username: str, conversation_id: int) -> Answer | None:
    """A task for a work message, or the NOT DONE answer. None: the message is not work.
    "remember that …" / "forget …" / the "yes" to a forget question are handled first (DEV-M9-B)."""
    from app import remember  # here: it imports app.audit, which needs the models only

    kept = remember.handle(db, text, conversation_id, username)
    if kept is not None:
        return Answer(kept.text)
    if found := _IDEA.match(text):  # DEV-M9-C: "idea: …" → the exportable feature backlog
        from app.api.feedback import save_idea  # here: app.api imports this module

        idea = save_idea(db, found.group(1), username, "chat")
        db.commit()
        return Answer(f"Idea **#{idea.id}** saved to your feature ideas. Settings → “Export feedback + feature ideas (.md)” collects them for Claude Code. Nothing in the village changed.")
    mention = find_mention(db, text)
    if mention is not None:
        if mention.agent is not None:
            return _direct_task(db, mention, text, username, conversation_id)
        if mention.same_name:
            ids = ", ".join(f"#{agent.id}" for agent in mention.same_name)
            return _not_done(
                f"{len(mention.same_name)} agents are called '{mention.written}' ({ids}).",
                "rename one of them in Control Room → Agents so the name is unique.",
            )
        suggestion = (
            "Did you mean " + ", ".join(f"@{name}" for name in mention.close) + "?"
            if mention.close
            else "No agent has a similar name."
        )
        return _not_done(
            f"there is no agent called '{mention.written}'. {suggestion}",
            "the exact agent name after @ (Control Room → Agents lists them).",
        )
    if _WORK.search(text):
        return _request_task(db, text, username, conversation_id)
    if recurring.starts_recurring(text):  # "every 2 hours drink water" (DEV-WORK-03)
        rule = recurring.parse(text)
        if rule is not None and rule.question is None:  # unclear "every …" chat stays a question
            from app import central_manager as manager_rules  # here: it imports app.api, which imports this module

            manager = manager_rules.central_manager(db)
            if manager is None:
                return _not_done("The village has no Central Manager.", "Restart the village so it is restored.")
            return _recurring_reminder(db, manager, rule, text, username, conversation_id)
    return None
