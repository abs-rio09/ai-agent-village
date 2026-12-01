"""schedule.action / weekday / conversation_id: recurring reminders (DEV-WORK-03)

Revision ID: 0015
Revises: 0014

Three columns, added with op.add_column (no table rebuild):
  action           'task' (an agent's task, as before) or 'reminder' (a reminder for the owner);
                   NOT NULL, server default 'task', so every existing schedule stays a task schedule.
  weekday          0 = Monday … 6 = Sunday: a 'daily' trigger with a weekday runs once a week.
                   NULL = every day (as before).
  conversation_id  the chat a reminder schedule posts its reminders to; NULL = none. No foreign
                   key: a deleted chat simply gets no message (app.reminders checks it exists).
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def _set_schema_version(version: str) -> None:
    op.execute(
        sa.text("UPDATE app_meta SET value = :v, updated_at = CURRENT_TIMESTAMP WHERE key = 'schema_version'").bindparams(
            v=version
        )
    )


def upgrade() -> None:
    op.add_column("schedule", sa.Column("action", sa.String(length=16), nullable=False, server_default="task"))
    op.add_column("schedule", sa.Column("weekday", sa.Integer(), nullable=True))
    op.add_column("schedule", sa.Column("conversation_id", sa.Integer(), nullable=True))
    _set_schema_version("15")


def downgrade() -> None:
    # Reminder schedules cannot exist without the column: they are removed (their tasks are kept).
    op.execute("DELETE FROM schedule WHERE action = 'reminder'")
    op.execute("ALTER TABLE schedule DROP COLUMN conversation_id")
    op.execute("ALTER TABLE schedule DROP COLUMN weekday")
    op.execute("ALTER TABLE schedule DROP COLUMN action")
    _set_schema_version("14")
