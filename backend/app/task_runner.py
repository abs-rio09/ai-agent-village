"""The task queue: one in-process background worker that runs ONE step at a time. It is woken by
every commit that touches tasks or approvals (app.live) and polls SQLite as the safety net.

A step is one of:
  1. finish a RUNNING task whose child tasks are all done (collect the outputs → report),
  2. start the next waiting task: the Central Manager routes a request of the Chairman,
     or an agent answers a delegated task through its provider.

An agent's reply may ask for tools. Each request goes through `app.tools.call_tool`, which
checks the agent's tools and permissions and writes the audit log; a refused or failed tool
call fails the task with the reason. A SENSITIVE tool is not run: the task moves to
WAITING_APPROVAL. When the Chairman approves, the task is RUNNING again and step 0 below
carries out the approved call:
  0. resume a RUNNING task that has an approved, not yet executed approval.

Tasks have a kind (models.Task.kind): a 'request' of the Chairman is routed by the Central
Manager; a 'delegated', 'scheduled' or 'direct' (an @mention in the chat, M6 Chat) task is worked
by its agent; 'reminder' and 'general' tasks are held by the Central Manager and never run
(DEV-ROUTE-01: open until the Chairman cancels them); 'health_check' and
'daily_report' are the two system tasks the scheduler creates — the runner itself does them.

Every status change goes through `move_task`, which checks app.task_status and only changes a
task that still has the status the caller saw — so a cancel from the API and the worker cannot
overwrite each other. Tasks persist in the database: on start, a task a crash left RUNNING is
queued again (`recover_interrupted`).
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import case, delete, exists, func, select, update
from sqlalchemy.orm import Session, aliased, sessionmaker

from app import approvals, audit, documents, live, memory
from app import central_manager as manager_rules
from app.api.agents import agent_rows_query, location_of
from app.config import get_settings
from app.db import get_session_factory, utcnow
from app.models import Agent, AgentMessage, Approval, AuditLog, ScheduleRun, Task
from app.ai import work
from app.ai.providers import ProviderError
from app.ai.work import OllamaWorker
from app.providers import AgentContext, AgentReply, TaskContext, ToolRequest, get_provider
from app.providers.demo import rule_tools
from app.task_status import (
    ACTIVE,
    ASSIGNED,
    FAILED,
    QUEUED,
    RUNNING,
    SUCCEEDED,
    TERMINAL,
    WAITING_APPROVAL,
    ensure_transition,
)
from app.tools import call_tool

log = logging.getLogger("village.tasks")

SCHEDULED = "scheduled"
DIRECT = "direct"  # the Chairman wrote "@Agent …" in the chat: straight to that agent, not routed
HEALTH_CHECK = "health_check"
DAILY_REPORT = "daily_report"
POLL_SECONDS = 0.5
INTERRUPTED_NOTE = "Interrupted by a restart of the village; queued again."
_PRIORITY_RANK = case({"high": 0, "normal": 1, "low": 2}, value=Task.priority, else_=1)


# ---------------------------------------------------------------- status changes


def move_task(db: Session, task: Task, status: str, **values: Any) -> bool:
    """Change a task's status if the change is valid (InvalidTransition otherwise) AND the task
    still has the status this session last saw. Returns False — changing nothing, with `task`
    refreshed — when someone else changed it first. Sets started_at / completed_at. The caller
    commits; call this before other writes of the same step, because a lost race rolls back."""
    ensure_transition(task.status, status)
    previous = task.status
    now = utcnow()
    values = {"status": status, "updated_at": now, **values}
    if status == RUNNING:
        values.setdefault("started_at", now)
    if status in TERMINAL:
        values.setdefault("completed_at", now)
    result = db.execute(
        update(Task)
        .where(Task.id == task.id, Task.status == task.status)
        .values(**values)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.rollback()
        db.refresh(task)
        return False
    db.refresh(task)
    if status in TERMINAL:
        memory.clear_context(db, task.id)  # temporary task context does not outlive the task
    if previous == WAITING_APPROVAL and status in TERMINAL:
        # It ended without the Chairman's decision (cancelled): withdraw the open request.
        approvals.cancel_for_task(db, task.id, f"its task was {status.lower()} before a decision.")
    return True


def settle_agent(db: Session, agent_id: int | None) -> None:
    """Runtime state after a step: an active agent that still has RUNNING tasks is waiting for
    their child tasks, and one with a task in WAITING_APPROVAL is waiting for the Chairman;
    otherwise it is idle. Paused and disabled agents stay offline."""
    if agent_id is None:
        return
    busy = db.execute(
        select(Task.id).where(Task.assigned_agent_id == agent_id, Task.status.in_((RUNNING, WAITING_APPROVAL))).limit(1)
    ).first()
    db.execute(
        update(Agent)
        .where(Agent.id == agent_id, Agent.lifecycle == "active")
        .values(runtime_state="waiting" if busy else "idle")
        .execution_options(synchronize_session=False)
    )


def _set_runtime(db: Session, agent_id: int, state: str) -> None:
    db.execute(
        update(Agent)
        .where(Agent.id == agent_id, Agent.lifecycle == "active")
        .values(runtime_state=state)
        .execution_options(synchronize_session=False)
    )


def _message(db: Session, task: Task, sender_id: int, receiver_id: int, payload: dict[str, Any]) -> None:
    db.add(AgentMessage(sender_agent_id=sender_id, receiver_agent_id=receiver_id, task_id=task.id, type="result", payload=payload))


def report_to_parent(db: Session, task: Task) -> None:
    """Log the result of a delegated task as a message from its agent to the delegating agent."""
    if task.parent_task_id is None or task.assigned_agent_id is None:
        return
    parent = db.get(Task, task.parent_task_id)
    if parent is None or parent.assigned_agent_id is None:
        return
    payload: dict[str, Any] = {"parent_task_id": parent.id, "status": task.status}
    if task.status == SUCCEEDED:
        payload["output"] = task.output
    else:
        payload["error"] = task.error
    _message(db, task, task.assigned_agent_id, parent.assigned_agent_id, payload)


# ---------------------------------------------------------------- crash recovery


def recover_interrupted(db: Session) -> int:
    """After a restart: tasks left RUNNING go back to QUEUED with a note in `error`, and no agent
    is still shown as working. Returns the number of tasks that were queued again."""
    interrupted = db.execute(select(Task).where(Task.status == RUNNING).order_by(Task.id)).scalars().all()
    # A task the Chairman approved just before the restart only has to carry out that approved
    # call: it stays RUNNING and is resumed. Queuing it again would ask for the approval twice.
    approved = set(
        db.execute(select(Approval.task_id).where(Approval.status == approvals.APPROVED, Approval.executed_at.is_(None))).scalars()
    )
    recovered = 0
    for task in interrupted:
        if task.id in approved:
            continue
        if move_task(db, task, QUEUED, error=INTERRUPTED_NOTE):
            recovered += 1
    db.execute(
        update(Agent)
        .where(Agent.runtime_state.in_(("working", "waiting")))
        .values(runtime_state=case((Agent.lifecycle == "active", "idle"), else_="offline"))
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return recovered


# ---------------------------------------------------------------- the steps


def _fail(db: Session, task: Task, reason: str, **values: Any) -> None:
    if move_task(db, task, FAILED, error=reason, **values):
        report_to_parent(db, task)
    settle_agent(db, task.assigned_agent_id)
    db.commit()


def _finish_parent(db: Session, task: Task) -> None:
    """All child tasks are done: collect their outputs into this task's report."""
    children = db.execute(select(Task).where(Task.parent_task_id == task.id).order_by(Task.id)).scalars().all()
    if any(child.status == SUCCEEDED for child in children):
        ids = [child.assigned_agent_id for child in children if child.assigned_agent_id is not None]
        names = dict(db.execute(select(Agent.id, Agent.display_name).where(Agent.id.in_(ids))).all())
        owner = db.get(Agent, task.assigned_agent_id) if task.assigned_agent_id is not None else None
        if owner is not None and not owner.is_central_manager:
            # an ordinary agent that handed work on: its own reply, then what came back
            output = "\n\n".join(part for part in (task.output, manager_rules.child_results(children, names)) if part)
        else:
            output = manager_rules.final_report(task, children, names)
        moved = move_task(db, task, SUCCEEDED, output=output, error=None)
    else:
        reasons = "; ".join(f"task #{child.id} {child.status}" + (f" ({child.error})" if child.error else "") for child in children)
        moved = move_task(db, task, FAILED, error=f"None of the delegated tasks succeeded: {reasons}")
    if moved:
        report_to_parent(db, task)
    settle_agent(db, task.assigned_agent_id)
    db.commit()


def _hold_as_general(db: Session, task: Task, reason: str | None) -> None:
    """Keep an unroutable request with the Central Manager as an open general task (it stays
    ASSIGNED; the queue skips held kinds). Its output says why; nothing claims it was done."""
    task.kind = manager_rules.GENERAL
    why = f" {reason}" if reason else ""
    task.output = (
        "General task, kept by the Central Manager: no Upazila or agent was found for it." + why + " "
        "It stays open until you cancel it, or send it again naming an agent with @Name."
    )
    task.updated_at = utcnow()
    db.commit()


def _route(db: Session, task: Task) -> None:
    """The Central Manager's step for a request of the Chairman. It only routes and delegates."""
    manager = manager_rules.central_manager(db)
    if manager is None:
        if move_task(db, task, FAILED, error="The village has no Central Manager. Restart the village to restore it."):
            db.commit()
        return
    if task.status == QUEUED and not move_task(db, task, ASSIGNED, assigned_agent_id=manager.id):
        return
    has_children = db.execute(select(Task.id).where(Task.parent_task_id == task.id).limit(1)).first()
    routing: manager_rules.Routing | None = None
    if not has_children:
        # An AI pick made in the chat first; then the keywords; then (Ollama only) a fresh AI pick.
        routing = manager_rules.stored_routing(db, task) or manager_rules.route(db, task)
        if routing.row is None:
            # A keyword tie (DEV-ROUTE-02): the AI may pick only among the tied Upazilas.
            among = [upazila.id for upazila, _ in routing.tied] if routing.tied else None
            picked, _note = manager_rules.ai_route(db, manager_rules.request_text(task), among)
            routing = picked or routing
        if routing.row is None:
            # DEV-ROUTE-01: never FAILED just because nothing matched — the Central Manager keeps it.
            _hold_as_general(db, task, routing.reason)
            return
    if not move_task(db, task, RUNNING):
        return
    _set_runtime(db, manager.id, "working")
    db.commit()

    if has_children or routing is None:  # routed before a restart: do not delegate twice, just wait
        settle_agent(db, manager.id)
        db.commit()
        return
    # Delegation is a tool call like any other: checked against the manager's own tools and
    # permissions, and written to the audit log.
    outcome = call_tool(
        db,
        manager,
        task,
        "task.create_child",
        {"agent_id": routing.row[0].id, "routing": routing.details},
        reason="Routing a request of the Chairman.",
    )
    if not outcome.ok:
        _fail(db, task, f"The Central Manager could not delegate this request. {outcome.summary}")
        return
    settle_agent(db, manager.id)  # waiting for the child task
    db.commit()


def _as_reply(reply: str | AgentReply) -> AgentReply:
    return reply if isinstance(reply, AgentReply) else AgentReply(text=str(reply))


def _tool_line(name: str, summary: str) -> str:
    return f"[Tool] {name}: {summary}"


def _run_tool_calls(db: Session, task: Task, agent: Agent, output: str, calls: Sequence[ToolRequest]) -> None:
    """Run the tools an agent asked for, in order, then finish the task (or leave it RUNNING
    while child tasks it created are still open). Everything here is ONE transaction: if the
    task was cancelled meanwhile, `move_task` loses the race and nothing of it is kept."""
    for index, call in enumerate(calls):
        outcome = call_tool(db, agent, task, call.tool, call.args, reason=call.reason)
        if outcome.status == "pending_approval":
            # SENSITIVE: nothing was done. The task waits for the Chairman; what the reply asked
            # for after this call is kept with the request and runs after an approval.
            request = db.get(Approval, outcome.approval_id)
            assert request is not None
            request.continuation = [
                {"tool": later.tool, "args": later.args, "reason": later.reason} for later in calls[index + 1 :]
            ]
            move_task(db, task, WAITING_APPROVAL, output=f"{output}\n\n[Approval] {outcome.summary}")
            settle_agent(db, agent.id)
            db.commit()
            return
        if not outcome.ok:
            prefix = "Tool call refused. " if outcome.status == "denied" else ""
            _fail(db, task, f"{prefix}{outcome.summary}", output=output)
            return
        output = f"{output}\n\n{_tool_line(outcome.tool_name, outcome.summary)}"

    children = db.execute(select(Task.status).where(Task.parent_task_id == task.id)).scalars().all()
    if children:  # it created child tasks: its own part is done, the children decide the rest
        db.execute(
            update(Task)
            .where(Task.id == task.id, Task.status == RUNNING)
            .values(output=output, updated_at=utcnow())
            .execution_options(synchronize_session=False)
        )
        if any(status in ACTIVE for status in children):  # keep RUNNING, _finish_parent completes it later
            settle_agent(db, agent.id)
            db.commit()
        else:  # (they finished while this task was waiting for an approval)
            db.refresh(task)
            _finish_parent(db, task)
        return
    # A cancel may have arrived while the provider was working: then the task stays CANCELLED.
    if move_task(db, task, SUCCEEDED, output=output, error=None):
        report_to_parent(db, task)
    settle_agent(db, agent.id)
    db.commit()


def _work(db: Session, task: Task) -> None:
    """An agent answers a delegated task through its provider."""
    row = db.execute(agent_rows_query().where(Agent.id == task.assigned_agent_id)).first()
    if row is None:
        _fail(db, task, "The task has no agent to run it.")
        return
    agent, template, office, ward, union, upazila = row
    if agent.is_central_manager:  # it routes and reports; it never answers a task itself
        _fail(db, task, "The Central Manager does not do delegated work itself.")
        return
    if agent.lifecycle != "active":  # paused or disabled after the task was handed over
        reason = f"'{agent.display_name}' is {agent.lifecycle}, so it did not receive this task."
        if move_task(db, task, FAILED, error=reason):
            audit.record(
                db, "agent.work_denied", agent=agent, task_id=task.id, decision="denied", summary=reason
            )
            report_to_parent(db, task)
        settle_agent(db, task.assigned_agent_id)
        db.commit()
        return
    if task.status == QUEUED and not move_task(db, task, ASSIGNED):
        return
    if not move_task(db, task, RUNNING):
        return
    _set_runtime(db, agent.id, "working")
    db.commit()

    has_children = db.execute(select(Task.id).where(Task.parent_task_id == task.id).limit(1)).first()
    if has_children:  # worked before a restart and handed work on: do not start again, wait
        settle_agent(db, agent.id)
        db.commit()
        return

    context = AgentContext(
        display_name=agent.display_name,
        role=agent.role,
        template_key=template.key if template is not None else None,
        system_instructions=agent.system_instructions,
        location=location_of(office, ward, union, upazila).path if office is not None else "",
    )
    task_context = TaskContext(title=task.title, description=task.description)
    worker = work_brain(db)
    if worker is not None:  # DEV-WORK-01: the owner chose Ollama — the agent really writes the result
        _work_with_ollama(db, task, agent, context, task_context, worker)
        return
    provider = get_provider(agent.provider)
    try:
        reply = _as_reply(provider.reply(context, task_context))
    except Exception as exc:  # noqa: BLE001  (a provider failure must not stop the queue)
        log.warning("task %s: the %s provider failed (%s)", task.id, provider.name, type(exc).__name__)
        _fail(db, task, f"The {provider.name} provider failed ({type(exc).__name__}).")
        return
    _run_tool_calls(db, task, agent, reply.text, reply.tool_calls)


def work_brain(db: Session) -> OllamaWorker | None:
    """The Ollama worker when the owner chose Ollama as the AI brain, else None (Demo)."""
    from app.ai import brain  # here: app.ai.brain imports app.ai.context, which imports the scheduler

    if brain.choice(db) != "ollama":
        return None
    return OllamaWorker(brain.model(db), transport=brain.ollama_transport)


def _work_with_ollama(db: Session, task: Task, agent: Agent, context: AgentContext, task_context: TaskContext, worker: OllamaWorker) -> None:
    """One real model call (≤ 120 s), then the system's DONE / PARTLY DONE / NOT DONE report.
    Tools are asked for only by the fixed rules (app.providers.demo.rule_tools) and go through
    call_tool like every other request; a SENSITIVE one waits for the Chairman."""
    try:
        result = worker.work(context, task_context)
    except ProviderError as exc:
        log.warning("task %s: Ollama could not do it (%s)", task.id, exc.kind)
        _fail(db, task, work.not_done_error(exc.message))
        return
    except Exception as exc:  # noqa: BLE001  (a provider failure must not stop the queue)
        log.warning("task %s: the Ollama worker failed (%s)", task.id, type(exc).__name__)
        _fail(db, task, work.not_done_error(f"the local model failed ({type(exc).__name__})."))
        return
    task.input = {**(task.input or {}), "worked_by": f"ollama:{result.model}", "work_seconds": round(result.seconds, 1)}
    if result.outcome == "NOT DONE":
        _fail(db, task, work.not_done_error(f"{agent.display_name} could not do it: {result.reason}."), output=result.text)
        return
    note, calls = rule_tools(task_context)
    calls = work.with_draft(calls, result.text.split("\n\n---\n")[0])
    _run_tool_calls(db, task, agent, result.text + note, calls)


def _resume(db: Session, task: Task) -> None:
    """The Chairman approved: carry out the approved call, then go on with the rest of the reply."""
    request = db.execute(
        select(Approval)
        .where(Approval.task_id == task.id, Approval.status == approvals.APPROVED, Approval.executed_at.is_(None))
        .order_by(Approval.id)
        .limit(1)
    ).scalar_one()
    if task.kind == documents.DELETE_TASK_KIND:  # the Chairman's own request: no agent, no tool
        documents.carry_out_delete(db, task, request)
        return
    agent = db.get(Agent, request.agent_id) if request.agent_id is not None else None
    if agent is None:
        request.executed_at = utcnow()
        request.result = "Not carried out: the requesting agent no longer exists."
        _fail(db, task, "The approved action was not carried out: the requesting agent no longer exists.")
        return
    # The agent is checked again NOW: it may have been paused, or lost the tool, since it asked.
    outcome = call_tool(db, agent, task, request.tool_key, request.args, reason=request.reason, approval=request)
    if not outcome.ok:
        request.executed_at = utcnow()  # used up: it is not tried again
        request.result = f"Not carried out. {outcome.summary}"
        _fail(db, task, f"The approved action was not carried out. {outcome.summary}")
        return
    later = [ToolRequest(tool=item["tool"], args=item.get("args") or {}, reason=item.get("reason", "")) for item in request.continuation]
    _run_tool_calls(db, task, agent, f"{task.output or ''}\n\n{_tool_line(outcome.tool_name, outcome.summary)}", later)


# ---------------------------------------------------------------- system tasks (created by schedules)


def _start_system_task(db: Session, task: Task, agent_id: int | None = None) -> bool:
    if task.status == QUEUED and not move_task(db, task, ASSIGNED, assigned_agent_id=agent_id):
        return False
    if not move_task(db, task, RUNNING):
        return False
    db.commit()
    return True


def _health_check(db: Session, task: Task) -> None:
    """Agent health check: a task that has been RUNNING for too long without any progress is
    marked FAILED, and agents shown as busy without a task are set right again. A task that
    waits for child tasks, for the Chairman's approval, or to carry out an approved call is
    not stuck and is left alone."""
    if not _start_system_task(db, task):
        return
    minutes = get_settings().stuck_task_minutes
    cutoff = utcnow() - timedelta(minutes=minutes)
    child = aliased(Task)
    running = db.execute(select(func.count()).select_from(Task).where(Task.status == RUNNING, Task.id != task.id)).scalar_one()
    stuck = db.execute(
        select(Task)
        .where(
            Task.status == RUNNING,
            Task.id != task.id,
            Task.updated_at < cutoff,
            ~exists().where(child.parent_task_id == Task.id, child.status.in_(ACTIVE)),
            ~exists().where(Approval.task_id == Task.id, Approval.status == approvals.APPROVED, Approval.executed_at.is_(None)),
        )
        .order_by(Task.id)
    ).scalars().all()
    failed: list[int] = []
    for victim in stuck:
        reason = f"Marked as failed by the agent health check: RUNNING for more than {minutes} minutes without progress."
        if move_task(db, victim, FAILED, error=reason):
            report_to_parent(db, victim)
            settle_agent(db, victim.assigned_agent_id)
            audit.record(
                db,
                "task.stuck_failed",
                agent=db.get(Agent, victim.assigned_agent_id) if victim.assigned_agent_id is not None else None,
                task_id=victim.id,
                decision="failed",
                summary=f"Task #{victim.id} '{victim.title}' was stuck and has been marked FAILED.",
            )
            db.commit()
            failed.append(victim.id)
    # agents still shown as working or waiting although no task of theirs is open
    stale = db.execute(select(Agent.id).where(Agent.runtime_state.in_(("working", "waiting")))).scalars().all()
    for agent_id in stale:
        settle_agent(db, agent_id)
    # housekeeping: uneventful health checks older than a week, and old run keys
    week_ago = utcnow() - timedelta(days=7)
    db.execute(delete(Task).where(Task.kind == HEALTH_CHECK, Task.status.in_(TERMINAL), Task.created_at < week_ago, Task.id != task.id))
    db.execute(delete(ScheduleRun).where(ScheduleRun.fired_at < utcnow() - timedelta(days=30)))
    if failed:
        output = f"Checked {running} running task(s). {len(failed)} had been stuck for more than {minutes} minutes and were marked FAILED: " + ", ".join(f"#{item}" for item in failed) + "."
    else:
        output = f"Checked {running} running task(s). None was stuck (limit: {minutes} minutes without progress)."
    move_task(db, task, SUCCEEDED, output=output, error=None)
    db.commit()


def _daily_report(db: Session, task: Task) -> None:
    """Daily report: counted from the database for one day of the village's calendar. It is a
    summary of facts — no AI model writes it and nothing in it is estimated."""
    manager = manager_rules.central_manager(db)
    if not _start_system_task(db, task, manager.id if manager is not None else None):
        return
    info = task.input or {}
    try:
        tz = ZoneInfo(str(info.get("timezone") or "Asia/Dhaka"))
        day = datetime.fromisoformat(str(info.get("day"))).date()
    except (ValueError, KeyError):
        tz, day = ZoneInfo("Asia/Dhaka"), datetime.now(ZoneInfo("Asia/Dhaka")).date()
    start_local = datetime(day.year, day.month, day.day, tzinfo=tz)
    start = start_local.astimezone(UTC).replace(tzinfo=None)
    end = (start_local + timedelta(days=1)).astimezone(UTC).replace(tzinfo=None)
    today = (Task.created_at >= start, Task.created_at < end)

    def count(*conditions: Any) -> int:
        return db.execute(select(func.count()).select_from(Task).where(*conditions)).scalar_one()

    # (held reminder / general tasks are the Chairman's requests too — DEV-ROUTE-01)
    requests = (Task.parent_task_id.is_(None), Task.kind.in_(("request", SCHEDULED, DIRECT, *manager_rules.HELD_KINDS)), *today)
    by_status = dict(db.execute(select(Task.status, func.count()).where(*requests).group_by(Task.status)).all())
    total = sum(by_status.values())
    failed_titles = db.execute(select(Task.id, Task.title).where(*requests, Task.status == FAILED).order_by(Task.id).limit(5)).all()
    pending = db.execute(select(func.count()).select_from(Approval).where(Approval.status == approvals.PENDING)).scalar_one()
    decided = dict(
        db.execute(
            select(Approval.status, func.count())
            .where(Approval.decided_at >= start, Approval.decided_at < end, Approval.status.in_((approvals.APPROVED, approvals.REJECTED)))
            .group_by(Approval.status)
        ).all()
    )
    denied = db.execute(
        select(func.count()).select_from(AuditLog).where(AuditLog.action == "tool.denied", AuditLog.created_at >= start, AuditLog.created_at < end)
    ).scalar_one()
    agents = dict(db.execute(select(Agent.lifecycle, func.count()).group_by(Agent.lifecycle)).all())
    lines = [
        f"Daily report for {day.isoformat()} ({tz.key})",
        "",
        f"Requests and scheduled tasks created: {total}",
        *[f"  {status}: {by_status[status]}" for status in (SUCCEEDED, FAILED, "CANCELLED", RUNNING, WAITING_APPROVAL, QUEUED, ASSIGNED) if by_status.get(status)],
        f"Delegated tasks created: {count(Task.kind == 'delegated', *today)}",
        "",
        f"Waiting for your approval right now: {pending}",
        f"Approvals decided: {decided.get(approvals.APPROVED, 0)} approved, {decided.get(approvals.REJECTED, 0)} rejected",
        f"Tool calls refused: {denied}",
        "",
        f"Agents: {agents.get('active', 0)} active, {agents.get('paused', 0)} paused, {agents.get('disabled', 0)} disabled",
    ]
    if failed_titles:
        lines += ["", "Failed:"] + [f"  #{task_id} {title}" for task_id, title in failed_titles]
    lines += ["", "Counted from the village's database. No AI model wrote this report."]
    move_task(db, task, SUCCEEDED, output="\n".join(lines), error=None)
    settle_agent(db, task.assigned_agent_id)
    db.commit()


def _next_step(db: Session) -> tuple[str, Task | int] | None:
    approved = db.execute(
        select(Task)
        .join(Approval, Approval.task_id == Task.id)
        .where(Task.status == RUNNING, Approval.status == approvals.APPROVED, Approval.executed_at.is_(None))
        .order_by(Task.id)
        .limit(1)
    ).scalar_one_or_none()
    if approved is not None:
        return "resume", approved
    child = aliased(Task)
    finished_parent = db.execute(
        select(Task)
        .where(
            Task.status == RUNNING,
            exists().where(child.parent_task_id == Task.id),
            ~exists().where(child.parent_task_id == Task.id, child.status.in_(ACTIVE)),
        )
        .order_by(Task.id)
        .limit(1)
    ).scalar_one_or_none()
    if finished_parent is not None:
        return "finish", finished_parent
    # Uploaded documents waiting for their text (M6). Before new tasks, so a busy queue cannot
    # starve them; one document per step, so tasks are never blocked for more than one file.
    document_id = documents.next_pending(db)
    if document_id is not None:
        return "extract", document_id
    waiting = db.execute(
        select(Task)
        .where(Task.status.in_((QUEUED, ASSIGNED)), Task.kind.notin_(manager_rules.HELD_KINDS))  # held: never run
        .order_by(_PRIORITY_RANK, Task.id)
        .limit(1)
    ).scalar_one_or_none()
    if waiting is None:
        return None
    if waiting.kind == HEALTH_CHECK:
        return "health", waiting
    if waiting.kind == DAILY_REPORT:
        return "report", waiting
    if waiting.parent_task_id is None and waiting.kind not in (SCHEDULED, DIRECT):
        return "route", waiting
    return "work", waiting  # delegated by an agent, created by a schedule, or an @mention in the chat


def run_once(session_factory: sessionmaker[Session] | None = None) -> bool:
    """Run one step of the queue. Returns False when there was nothing to do."""
    factory = session_factory or get_session_factory()
    with factory() as db:
        step = _next_step(db)
        if step is None:
            return False
        kind, target = step
        if isinstance(target, int):  # "extract": a document, not a task
            try:
                documents.extract_one(db, target)
            except Exception as exc:  # noqa: BLE001  (a broken file must never stop the queue)
                log.exception("document %s: text extraction failed", target)
                documents.mark_failed(db, target, f"Internal error while reading the file ({type(exc).__name__}).")
            return True
        task = target
        task_id = task.id
        try:
            steps = {
                "resume": _resume,
                "finish": _finish_parent,
                "route": _route,
                "work": _work,
                "health": _health_check,
                "report": _daily_report,
            }
            steps[kind](db, task)
        except Exception as exc:  # noqa: BLE001  (one broken task must not block the queue forever)
            db.rollback()
            log.exception("task %s: step '%s' failed", task_id, kind)
            broken = db.get(Task, task_id)
            if broken is not None and broken.status in ACTIVE:
                db.refresh(broken)
                _fail(db, broken, f"Internal error while running the task ({type(exc).__name__}).")
        return True


def drain(limit: int = 1000, session_factory: sessionmaker[Session] | None = None) -> int:
    """Run steps until the queue is empty (tests and scripts). Returns the number of steps."""
    steps = 0
    while steps < limit and run_once(session_factory):
        steps += 1
    return steps


# ---------------------------------------------------------------- the background worker


class TaskWorker:
    """One daemon thread, started and stopped with the FastAPI lifespan."""

    def __init__(self, poll_seconds: float = POLL_SECONDS) -> None:
        self.poll_seconds = poll_seconds
        self._stop = threading.Event()
        self._wake = threading.Event()  # set by a commit that touched tasks or approvals
        self._forget_commits: Callable[[], None] | None = None
        self._thread: threading.Thread | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        with get_session_factory()() as db:
            recovered = recover_interrupted(db)
        if recovered:
            log.info("queued %s interrupted task(s) again", recovered)
        self._stop.clear()
        self._wake.clear()
        # No waiting for the next poll: a new task, a cancel or an approval wakes the worker.
        self._forget_commits = live.on_commit(self._on_commit)
        self._thread = threading.Thread(target=self._loop, name="village-task-worker", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 10.0) -> None:
        self._stop.set()
        self._wake.set()
        if self._forget_commits is not None:
            self._forget_commits()
            self._forget_commits = None
        if self._thread is not None:
            self._thread.join(timeout)
        self._thread = None

    def _on_commit(self, topics: frozenset[str]) -> None:
        if "tasks" in topics or "approvals" in topics or "documents" in topics:
            self._wake.set()

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                worked = run_once()
            except Exception:  # noqa: BLE001  (for example: the database is locked for a moment)
                log.exception("task worker: step failed")
                worked = False
            if not worked:
                self._wake.wait(self.poll_seconds)  # the poll stays as the safety net
                self._wake.clear()
