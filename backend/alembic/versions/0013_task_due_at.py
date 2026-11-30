"""task.due_at: when a task (a reminder) is due (DEV-TASK-01)

Revision ID: 0013
Revises: 0012

One nullable column, added with op.add_column (the task table is never rebuilt: dropping it would
cascade to messages and approvals). Naive UTC like every timestamp. NULL = no due date.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def _set_schema_version(version: str) -> None:
    op.execute(
        sa.text("UPDATE app_meta SET value = :v, updated_at = CURRENT_TIMESTAMP WHERE key = 'schema_version'").bindparams(
            v=version
        )
    )


def upgrade() -> None:
    op.add_column("task", sa.Column("due_at", sa.DateTime(), nullable=True))
    op.create_index("ix_task_due_at", "task", ["due_at"])
    _set_schema_version("13")


def downgrade() -> None:
    op.drop_index("ix_task_due_at", table_name="task")
    op.execute("ALTER TABLE task DROP COLUMN due_at")
    _set_schema_version("12")
