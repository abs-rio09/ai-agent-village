"""documents (M6 Part A)

Revision ID: 0010
Revises: 0009

- `document`: one row per uploaded file (docs/SPEC.md §12). The file lives under the documents
  folder at `storage_path` ("<yyyy>/<mm>/<uuid>.<ext>", relative); the user's filename is only
  stored as text. `sha256` is UNIQUE: the same file cannot be stored twice. Upazila / Office are
  SET NULL on delete, so removing part of the structure never removes a file.
- `approval.agent_id` becomes NULLABLE: deleting a document is a sensitive action the Chairman
  asks for himself, so its approval has no requesting agent. SQLite cannot change a column's
  NULL rule in place, so the `approval` table is rebuilt (nothing references it; its rows,
  indexes and CHECK are kept). The `task` table is NOT touched.

Downgrade removes the document-delete tasks (and with them their approvals), restores NOT NULL
and drops `document`. Files under the documents folder are left on disk.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def _set_schema_version(version: str) -> None:
    op.execute(
        sa.text("UPDATE app_meta SET value = :v, updated_at = CURRENT_TIMESTAMP WHERE key = 'schema_version'").bindparams(
            v=version
        )
    )


def _approval_table(agent_nullable: bool) -> sa.Table:
    """The approval table as migration 0008 created it (only agent_id's NULL rule differs)."""
    return sa.Table(
        "approval",
        sa.MetaData(),
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("agent_id", sa.Integer, sa.ForeignKey("agent.id"), nullable=agent_nullable),
        sa.Column("task_id", sa.Integer, sa.ForeignKey("task.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tool_key", sa.String(64), nullable=False),
        sa.Column("args", sa.JSON, nullable=False),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column("expected_changes", sa.Text, nullable=False),
        sa.Column("risk_info", sa.Text, nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("decided_at", sa.DateTime, nullable=True),
        sa.Column("decided_by", sa.String(80), nullable=True),
        sa.Column("decision_note", sa.Text, nullable=False, server_default=""),
        sa.Column("continuation", sa.JSON, nullable=False),
        sa.Column("executed_at", sa.DateTime, nullable=True),
        sa.Column("result", sa.Text, nullable=True),
        sa.CheckConstraint("status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED')", name="ck_approval_status"),
        sa.Index("ix_approval_status", "status"),
        sa.Index("ix_approval_task_id", "task_id"),
    )


def _set_agent_nullable(nullable: bool) -> None:
    with op.batch_alter_table("approval", recreate="always", copy_from=_approval_table(not nullable)) as batch:
        batch.alter_column("agent_id", existing_type=sa.Integer, nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "document",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("mime", sa.String(120), nullable=False),
        sa.Column("ext", sa.String(8), nullable=False),
        sa.Column("size_bytes", sa.Integer, nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("storage_path", sa.String(255), nullable=False, unique=True),
        sa.Column("upazila_id", sa.Integer, sa.ForeignKey("upazila.id", ondelete="SET NULL"), nullable=True),
        sa.Column("office_id", sa.Integer, sa.ForeignKey("office.id", ondelete="SET NULL"), nullable=True),
        sa.Column("extracted_text", sa.Text, nullable=True),
        sa.Column("extract_status", sa.String(16), nullable=False),
        sa.Column("extract_error", sa.Text, nullable=True),
        sa.Column("page_count", sa.Integer, nullable=True),
        sa.Column("uploaded_by", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.CheckConstraint("extract_status IN ('pending', 'ok', 'empty', 'failed')", name="ck_document_extract_status"),
        sa.CheckConstraint("ext IN ('pdf', 'docx', 'txt', 'md')", name="ck_document_ext"),
    )
    op.create_index("ux_document_sha256", "document", ["sha256"], unique=True)
    op.create_index("ix_document_upazila_id", "document", ["upazila_id"])
    op.create_index("ix_document_office_id", "document", ["office_id"])
    op.create_index("ix_document_extract_status", "document", ["extract_status"])
    _set_agent_nullable(True)
    _set_schema_version("10")


def downgrade() -> None:
    # Deleting these tasks cascades to their approvals (the only ones without an agent).
    op.execute("DELETE FROM task WHERE kind = 'document_delete'")
    op.execute("DELETE FROM approval WHERE agent_id IS NULL")
    _set_agent_nullable(False)
    op.drop_index("ix_document_extract_status", table_name="document")
    op.drop_index("ix_document_office_id", table_name="document")
    op.drop_index("ix_document_upazila_id", table_name="document")
    op.drop_index("ux_document_sha256", table_name="document")
    op.drop_table("document")
    _set_schema_version("9")
