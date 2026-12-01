"""SQLAlchemy 2 typed models. Schema changes go through Alembic migrations only."""

from __future__ import annotations

from datetime import datetime

from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    Unicode,
    UniqueConstraint,
    select,
    text,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db import Base, utcnow


class AppMeta(Base):
    __tablename__ = "app_meta"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)



class Village(Base):
    __tablename__ = "village"
    __table_args__ = (
        CheckConstraint("ai_mode IN ('demo', 'ollama', 'anthropic')", name="ck_village_ai_mode"),
        CheckConstraint("default_structure IN ('empty', 'standard')", name="ck_village_default_structure"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    chairman_name: Mapped[str] = mapped_column(String(80), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    ai_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    ollama_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    default_structure: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


class AdminUser(Base):
    __tablename__ = "admin_user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class UserSession(Base):
    """Login session. Only the sha256 of the cookie token is stored."""

    __tablename__ = "session"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("admin_user.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # "Chrome on Android" — derived from the User-Agent at login; the User-Agent itself is not kept.
    device_label: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class LoginFailure(Base):
    """One counted login attempt. The lockout (5 per 5 minutes per username) is computed from
    these rows, so it survives a restart. A successful login deletes the username's rows."""

    __tablename__ = "login_failure"
    __table_args__ = (Index("ix_login_failure_username", "username"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    failed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

# ---------------------------------------------------------------- organization (M2)
#
# Hierarchy: village -> upazila -> union_unit -> ward -> office. Every foreign key down the
# hierarchy is ON DELETE CASCADE, so deleting a unit removes everything below it.
# Templates are plain rows: editing them changes FUTURE generation only.


class Timestamps:
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class UpazilaTemplate(Timestamps, Base):
    __tablename__ = "upazila_template"
    __table_args__ = (UniqueConstraint("name", name="uq_upazila_template_name"),)

    key: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    icon: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class UnionTemplate(Timestamps, Base):
    __tablename__ = "union_template"
    __table_args__ = (UniqueConstraint("upazila_template_key", "name", name="uq_union_template_key_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    upazila_template_key: Mapped[str] = mapped_column(
        ForeignKey("upazila_template.key", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class WardTemplate(Timestamps, Base):
    """The default ward set of an Upazila template: every generated Union gets these wards."""

    __tablename__ = "ward_template"
    __table_args__ = (
        UniqueConstraint("upazila_template_key", "number", name="uq_ward_template_key_number"),
        CheckConstraint("number >= 1", name="ck_ward_template_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    upazila_template_key: Mapped[str] = mapped_column(
        ForeignKey("upazila_template.key", ondelete="CASCADE"), nullable=False
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    responsibility: Mapped[str] = mapped_column(String(200), nullable=False, default="")


class Upazila(Timestamps, Base):
    __tablename__ = "upazila"
    __table_args__ = (UniqueConstraint("village_id", "name", name="uq_upazila_village_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    village_id: Mapped[int] = mapped_column(ForeignKey("village.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    icon: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    template_key: Mapped[str | None] = mapped_column(
        ForeignKey("upazila_template.key", ondelete="SET NULL"), nullable=True
    )
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class UnionUnit(Timestamps, Base):
    """A Union. The table is called union_unit because UNION is an SQL keyword."""

    __tablename__ = "union_unit"
    __table_args__ = (UniqueConstraint("upazila_id", "name", name="uq_union_unit_upazila_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    upazila_id: Mapped[int] = mapped_column(ForeignKey("upazila.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Ward(Timestamps, Base):
    __tablename__ = "ward"
    __table_args__ = (
        UniqueConstraint("union_id", "number", name="uq_ward_union_number"),
        CheckConstraint("number >= 1", name="ck_ward_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    union_id: Mapped[int] = mapped_column(ForeignKey("union_unit.id", ondelete="CASCADE"), nullable=False)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    responsibility: Mapped[str] = mapped_column(String(200), nullable=False, default="")

    @property
    def label(self) -> str:
        """"Ward 3: Revision" — but only "Ward 3" for a ward that was never given a name of its
        own (its name is then "Ward 3" too, and "Ward 3: Ward 3" says nothing)."""
        number = f"Ward {self.number}"
        return number if " ".join(self.name.split()).casefold() == number.casefold() else f"{number}: {self.name}"


class Office(Timestamps, Base):
    """One office per ward (kind='ward') plus the single Central Administration (kind='central')."""

    __tablename__ = "office"
    __table_args__ = (
        CheckConstraint(
            "(kind = 'ward' AND ward_id IS NOT NULL) OR (kind = 'central' AND ward_id IS NULL)",
            name="ck_office_kind_ward",
        ),
        UniqueConstraint("ward_id", name="uq_office_ward_id"),
        Index("uq_office_single_central", "kind", unique=True, sqlite_where=text("kind = 'central'")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    ward_id: Mapped[int | None] = mapped_column(ForeignKey("ward.id", ondelete="CASCADE"), nullable=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")


# ---------------------------------------------------------------- agents (M3)
#
# An agent belongs to an office; its Upazila, Union and Ward follow from that office and are
# not stored again. Tools and permissions are enforced by app/tools (check_tool_use) since M4.


class AgentTemplate(Timestamps, Base):
    __tablename__ = "agent_template"
    __table_args__ = (UniqueConstraint("key", name="uq_agent_template_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    role: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    avatar_key: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    default_instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    default_tools: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    default_permissions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)


class Agent(Timestamps, Base):
    __tablename__ = "agent"
    __table_args__ = (
        CheckConstraint("lifecycle IN ('active', 'paused', 'disabled')", name="ck_agent_lifecycle"),
        CheckConstraint("runtime_state IN ('idle', 'working', 'waiting', 'offline')", name="ck_agent_runtime_state"),
        Index("ix_agent_office_id", "office_id"),
        Index(
            "uq_agent_single_central_manager",
            "is_central_manager",
            unique=True,
            sqlite_where=text("is_central_manager = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    avatar_key: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    role: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    template_id: Mapped[int | None] = mapped_column(ForeignKey("agent_template.id", ondelete="SET NULL"), nullable=True)
    # NULL = the agent's office was deleted (the agent is then disabled, its history kept).
    office_id: Mapped[int | None] = mapped_column(ForeignKey("office.id", ondelete="SET NULL"), nullable=True)
    system_instructions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    allowed_tools: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    permissions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="demo")
    memory_config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    working_schedule: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    lifecycle: Mapped[str] = mapped_column(String(16), nullable=False, default="active")
    runtime_state: Mapped[str] = mapped_column(String(16), nullable=False, default="idle")
    is_central_manager: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ---------------------------------------------------------------- tasks + messages (M3)
#
# A task is one row; delegation creates child rows (parent_task_id, depth). Every delegation
# and every result is also written as an agent_message. Statuses and their valid changes live
# in app/task_status.py.


class Task(Timestamps, Base):
    __tablename__ = "task"
    __table_args__ = (
        CheckConstraint(
            "status IN ('QUEUED', 'ASSIGNED', 'RUNNING', 'WAITING_APPROVAL', 'SUCCEEDED', 'FAILED', 'CANCELLED')",
            name="ck_task_status",
        ),
        CheckConstraint("priority IN ('low', 'normal', 'high')", name="ck_task_priority"),
        CheckConstraint("depth >= 0", name="ck_task_depth"),
        Index("ix_task_status", "status"),
        Index("ix_task_parent_task_id", "parent_task_id"),
        Index("ix_task_assigned_agent_id", "assigned_agent_id"),
        Index("ix_task_due_at", "due_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # A username for the Chairman's tasks, "agent:<id>" for tasks an agent delegated.
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)
    assigned_agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id"), nullable=True)
    parent_task_id: Mapped[int | None] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), nullable=True)
    depth: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 0 = sent by the Chairman
    # 'direct' (the Chairman's "@Agent …" in the chat → that agent, not routed; M6 Chat),
    # 'request' (the Chairman → Central Manager), 'delegated' (child task), 'scheduled' (a schedule →
    # one agent, not routed), 'daily_report', 'health_check' (system tasks). See app/task_runner.py.
    kind: Mapped[str] = mapped_column(String(16), nullable=False, default="request", server_default="request")
    priority: Mapped[str] = mapped_column(String(8), nullable=False, default="normal")
    input: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    output: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="QUEUED")
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    # When the task is due (naive UTC; DEV-TASK-01). Set from "remind me … tomorrow at 9am".
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # When the due reminder was shown (DEV-TASK-02); NULL = not yet. Snooze clears it.
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AgentMessage(Base):
    """Structured agent-to-agent communication (docs/SPEC.md §8C)."""

    __tablename__ = "agent_message"
    __table_args__ = (
        CheckConstraint("type IN ('delegation', 'result', 'info_request')", name="ck_agent_message_type"),
        Index("ix_agent_message_task_id", "task_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sender_agent_id: Mapped[int] = mapped_column(ForeignKey("agent.id"), nullable=False)
    receiver_agent_id: Mapped[int] = mapped_column(ForeignKey("agent.id"), nullable=False)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


# ---------------------------------------------------------------- memory (M4)
#
# Three scopes (docs/SPEC.md §8D). Who may read or write which scope is decided in app/memory.py.
# Private customer information never goes into VILLAGE memory: the flag below marks it, and a
# CHECK constraint refuses the combination.


class Memory(Timestamps, Base):
    __tablename__ = "memory"
    __table_args__ = (
        CheckConstraint(
            "(scope = 'VILLAGE' AND upazila_id IS NULL AND agent_id IS NULL) OR "
            "(scope = 'UPAZILA' AND upazila_id IS NOT NULL AND agent_id IS NULL) OR "
            "(scope = 'AGENT' AND agent_id IS NOT NULL AND upazila_id IS NULL)",
            name="ck_memory_scope_owner",
        ),
        CheckConstraint("NOT (scope = 'VILLAGE' AND contains_customer_data)", name="ck_memory_no_customer_data_in_village"),
        Index("ix_memory_scope", "scope"),
        Index("ix_memory_upazila_id", "upazila_id"),
        Index("ix_memory_agent_id", "agent_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scope: Mapped[str] = mapped_column(String(16), nullable=False)
    upazila_id: Mapped[int | None] = mapped_column(ForeignKey("upazila.id", ondelete="CASCADE"), nullable=True)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id", ondelete="CASCADE"), nullable=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    contains_customer_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)  # "chairman:<username>" or "agent:<id>"
    updated_by: Mapped[str] = mapped_column(String(80), nullable=False)


class TaskContext(Timestamps, Base):
    """Temporary working notes of one task. Deleted when the task finishes (task_runner.move_task)."""

    __tablename__ = "task_context"
    __table_args__ = (UniqueConstraint("task_id", "key", name="uq_task_context_task_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), nullable=False)
    agent_id: Mapped[int] = mapped_column(ForeignKey("agent.id", ondelete="CASCADE"), nullable=False)
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)


# ---------------------------------------------------------------- schedules (M4)
#
# A schedule only ever CREATES a task; the task runner does the work. `schedule_run.run_key` is
# unique: one scheduled run can create at most one task, also after a restart.


class Schedule(Timestamps, Base):
    __tablename__ = "schedule"
    __table_args__ = (
        CheckConstraint("kind IN ('builtin', 'custom')", name="ck_schedule_kind"),
        CheckConstraint(
            "(trigger_type = 'interval' AND interval_minutes >= 1) OR (trigger_type = 'daily' AND daily_time IS NOT NULL)",
            name="ck_schedule_trigger",
        ),
        CheckConstraint(
            "(kind = 'builtin' AND builtin_key IS NOT NULL) OR (kind = 'custom' AND builtin_key IS NULL AND agent_id IS NOT NULL)",
            name="ck_schedule_owner",
        ),
        UniqueConstraint("builtin_key", name="uq_schedule_builtin_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    builtin_key: Mapped[str | None] = mapped_column(String(32), nullable=True)  # 'health_check' | 'daily_report'
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id", ondelete="CASCADE"), nullable=True)
    request_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    trigger_type: Mapped[str] = mapped_column(String(16), nullable=False)  # 'interval' | 'daily'
    interval_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    daily_time: Mapped[str | None] = mapped_column(String(5), nullable=True)  # "HH:MM" in the village's timezone
    paused: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    anchor_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)  # interval runs are anchor + k × interval
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # DEV-WORK-03 (0015): 'task' = an agent's task (as before); 'reminder' = a reminder for the owner,
    # held by the Central Manager. A 'daily' trigger with a weekday (0 = Monday) runs once a week.
    action: Mapped[str] = mapped_column(String(16), nullable=False, default="task", server_default="task")
    weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)
    conversation_id: Mapped[int | None] = mapped_column(Integer, nullable=True)  # the chat a reminder posts to


class ScheduleRun(Base):
    __tablename__ = "schedule_run"
    __table_args__ = (
        UniqueConstraint("run_key", name="uq_schedule_run_key"),
        Index("ix_schedule_run_schedule_id", "schedule_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("schedule.id", ondelete="CASCADE"), nullable=False)
    run_key: Mapped[str] = mapped_column(String(80), nullable=False)  # "<schedule id>:<scheduled time, UTC>"
    fired_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)


class SchedulerJob(Base):
    """APScheduler's job store table. Only APScheduler reads and writes it; it is declared here so
    that it is created by a migration and the models match the database."""

    __tablename__ = "apscheduler_jobs"
    __table_args__ = (Index("ix_apscheduler_jobs_next_run_time", "next_run_time"),)

    id: Mapped[str] = mapped_column(Unicode(191), primary_key=True)
    next_run_time: Mapped[float | None] = mapped_column(Float(25), nullable=True)
    job_state: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)


# ---------------------------------------------------------------- approvals (M4)
#
# One row per request of an agent to use a SENSITIVE tool. The task waits (WAITING_APPROVAL)
# until the Chairman approves or rejects. CANCELLED = the task ended before a decision.


class Approval(Base):
    __tablename__ = "approval"
    __table_args__ = (
        CheckConstraint("status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED')", name="ck_approval_status"),
        Index("ix_approval_status", "status"),
        Index("ix_approval_task_id", "task_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # None = the Chairman asked for it himself (deleting a document, M6); no agent is involved.
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id"), nullable=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), nullable=False)
    tool_key: Mapped[str] = mapped_column(String(64), nullable=False)
    args: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    # What the Chairman is shown (docs/SPEC.md §8F), written when the request is made.
    action: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    expected_changes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    risk_info: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    decision_note: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    # The tool requests of the same reply that come after this one; they run after an approval.
    continuation: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # set once the approved call ran
    result: Mapped[str | None] = mapped_column(Text, nullable=True)


# ---------------------------------------------------------------- audit log (M4)
#
# Append-only: the application only inserts (app/audit.py) and the database refuses UPDATE and
# DELETE with triggers. agent_id and task_id are plain numbers, not foreign keys — an audit
# entry must outlive the thing it describes (agent_name keeps the name as it was).


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (
        Index("ix_audit_log_action", "action"),
        Index("ix_audit_log_agent_id", "agent_id"),
        Index("ix_audit_log_task_id", "task_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    # "chairman:<username>", "agent:<id>" or "system"
    actor: Mapped[str] = mapped_column(String(80), nullable=False)
    action: Mapped[str] = mapped_column(String(48), nullable=False)  # "tool.denied", "agent.paused", …
    agent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    agent_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    task_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tool_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decision: Mapped[str | None] = mapped_column(String(16), nullable=True)  # allowed / denied / approved / …
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


# ---------------------------------------------------------------- documents (M6)
#
# One row per uploaded file. The file itself lives under the documents folder at
# `storage_path` (relative, "<yyyy>/<mm>/<uuid>.<ext>"); the user's filename is never a path.
# Organisation links are SET NULL: deleting an Upazila or Office never deletes a file.


class Document(Base):
    __tablename__ = "document"
    __table_args__ = (
        CheckConstraint("extract_status IN ('pending', 'ok', 'empty', 'failed')", name="ck_document_extract_status"),
        CheckConstraint("ext IN ('pdf', 'docx', 'txt', 'md')", name="ck_document_ext"),
        Index("ux_document_sha256", "sha256", unique=True),
        Index("ix_document_upazila_id", "upazila_id"),
        Index("ix_document_office_id", "office_id"),
        Index("ix_document_extract_status", "extract_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime: Mapped[str] = mapped_column(String(120), nullable=False)
    ext: Mapped[str] = mapped_column(String(8), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    upazila_id: Mapped[int | None] = mapped_column(ForeignKey("upazila.id", ondelete="SET NULL"), nullable=True)
    office_id: Mapped[int | None] = mapped_column(ForeignKey("office.id", ondelete="SET NULL"), nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    extract_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    extract_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uploaded_by: Mapped[str] = mapped_column(String(80), nullable=False)  # "chairman:<username>"
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


def get_meta(session: Session, key: str) -> str | None:
    return session.execute(select(AppMeta.value).where(AppMeta.key == key)).scalar_one_or_none()


# ---------------------------------------------------------------- chat (M6 Chat, docs/ASSISTANT.md)
#
# The Chairman's conversations with the Village Assistant. An assistant message names the
# provider that answered it ("demo" today) and, when the message gave work, the task it created
# and the agent it went to. Both links are SET NULL: chat history outlives agents and tasks.


class Conversation(Timestamps, Base):
    __tablename__ = "conversation"
    __table_args__ = (Index("ix_conversation_updated_at", "updated_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_message"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant', 'system')", name="ck_chat_message_role"),
        Index("ix_chat_message_conversation_created", "conversation_id", "created_at"),
        Index("ix_chat_message_task_id", "task_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversation.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)  # the Ollama model (0012)
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id", ondelete="SET NULL"), nullable=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("task.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)


# ---------------------------------------------------------------- feedback (DEV-M9-C, 0016)
#
# 👍/👎 on one assistant answer or one task (one rating each), or a feature idea (no target).
# No foreign keys: feedback outlives what it rates (the export says "(deleted)").


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("target IN ('chat_message', 'task', 'idea')", name="ck_feedback_target"),
        CheckConstraint(
            "(target = 'idea' AND target_id IS NULL AND rating IS NULL) OR "
            "(target != 'idea' AND target_id IS NOT NULL AND rating IN (-1, 1))",
            name="ck_feedback_shape",
        ),
        Index("uq_feedback_target", "target", "target_id", unique=True, sqlite_where=text("target != 'idea'")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    target: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
