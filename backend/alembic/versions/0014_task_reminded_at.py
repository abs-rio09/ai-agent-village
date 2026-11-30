"""task.reminded_at: when the due reminder was shown (DEV-TASK-02)

Revision ID: 0014
Revises: 0013

One nullable column, added with op.add_column (the task table is never rebuilt: dropping it would
cascade to messages and approvals). Naive UTC. NULL = not shown yet. The reminder check sets it with
a conditional UPDATE (… WHERE reminded_at IS NULL), so a reminder fires once — also after a
restart; Snooze clears it again.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def _set_schema_version(version: str) -> None:
    op.execute(
        sa.text("UPDATE app_meta SET value = :v, updated_at = CURRENT_TIMESTAMP WHERE key = 'schema_version'").bindparams(
            v=version
        )
    )


def upgrade() -> None:
    op.add_column("task", sa.Column("reminded_at", sa.DateTime(), nullable=True))
    _set_schema_version("14")


def downgrade() -> None:
    op.execute("ALTER TABLE task DROP COLUMN reminded_at")
    _set_schema_version("13")
