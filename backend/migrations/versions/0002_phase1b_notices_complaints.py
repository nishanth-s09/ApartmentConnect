"""Phase 1B schema: notices, notice_reads, staff (minimal stub), complaints, complaint_history.

Revision ID: 0002_phase1b_notices_complaints
Revises: 0001_phase1a_initial
Create Date: 2026-12-30
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_phase1b_notices_complaints"
down_revision = "0001_phase1a_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "notices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False, server_default="general"),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="normal"),
        sa.Column("is_pinned", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("priority IN ('low', 'normal', 'high', 'urgent')", name="ck_notices_priority"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notices_category", "notices", ["category"])
    op.create_index("ix_notices_priority", "notices", ["priority"])
    op.create_index("ix_notices_is_pinned", "notices", ["is_pinned"])
    op.create_index("ix_notices_is_active", "notices", ["is_active"])
    op.create_index("ix_notices_expires_at", "notices", ["expires_at"])
    op.create_index("ix_notices_created_at", "notices", ["created_at"])

    op.create_table(
        "notice_reads",
        sa.Column("notice_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["notice_id"], ["notices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("notice_id", "user_id"),
    )

    op.create_table(
        "staff",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("staff_type", sa.String(length=30), nullable=False),
        sa.Column("employment_type", sa.String(length=30), nullable=False, server_default="society_staff"),
        sa.Column("monthly_salary_paise", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("duty_shift", sa.String(length=60), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "staff_type IN ('security', 'maid', 'cleaner', 'maintenance', 'electrician', 'plumber', 'other')",
            name="ck_staff_type",
        ),
        sa.CheckConstraint(
            "employment_type IN ('society_staff', 'domestic_help')",
            name="ck_staff_employment_type",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'inactive', 'archived')",
            name="ck_staff_status",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_staff_type", "staff", ["staff_type"])
    op.create_index("ix_staff_employment_type", "staff", ["employment_type"])
    op.create_index("ix_staff_status", "staff", ["status"])

    op.create_table(
        "complaints",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("flat_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("assigned_staff_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("is_escalated", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sla_due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("priority IN ('low', 'medium', 'high', 'urgent')", name="ck_complaints_priority"),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'resolved', 'closed', 'reopened')",
            name="ck_complaints_status",
        ),
        sa.ForeignKeyConstraint(["assigned_staff_id"], ["staff.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["flat_id"], ["flats.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_complaints_flat_id", "complaints", ["flat_id"])
    op.create_index("ix_complaints_created_by", "complaints", ["created_by"])
    op.create_index("ix_complaints_assigned_staff_id", "complaints", ["assigned_staff_id"])
    op.create_index("ix_complaints_category", "complaints", ["category"])
    op.create_index("ix_complaints_priority", "complaints", ["priority"])
    op.create_index("ix_complaints_status", "complaints", ["status"])
    op.create_index("ix_complaints_is_escalated", "complaints", ["is_escalated"])
    op.create_index("ix_complaints_sla_due_at", "complaints", ["sla_due_at"])
    op.create_index("ix_complaints_created_at", "complaints", ["created_at"])

    op.create_table(
        "complaint_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("complaint_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("from_value", sa.String(length=120), nullable=True),
        sa.Column("to_value", sa.String(length=120), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["complaint_id"], ["complaints.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_complaint_history_complaint_id", "complaint_history", ["complaint_id"])
    op.create_index("ix_complaint_history_created_at", "complaint_history", ["created_at"])


def downgrade() -> None:
    op.drop_table("complaint_history")
    op.drop_table("complaints")
    op.drop_table("staff")
    op.drop_table("notice_reads")
    op.drop_table("notices")
