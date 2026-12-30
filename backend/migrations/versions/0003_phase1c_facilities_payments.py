"""Phase 1C schema: facilities, bookings, invoices, payment_orders, immutable payments, webhooks, ledger.

Revision ID: 0003_phase1c_facilities_payments
Revises: 0002_phase1b_notices_complaints
Create Date: 2026-12-30
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0003_phase1c_facilities_payments"
down_revision = "0002_phase1b_notices_complaints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "facilities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("max_capacity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("slot_duration_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("open_time", sa.Time(), nullable=False),
        sa.Column("close_time", sa.Time(), nullable=False),
        sa.Column("requires_approval", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index("ix_facilities_is_active", "facilities", ["is_active"])

    op.create_table(
        "facility_bookings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("facility_id", sa.Uuid(), nullable=False),
        sa.Column("flat_id", sa.Uuid(), nullable=False),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column("booking_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("guest_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("decided_by", sa.Uuid(), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("purpose", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled', 'completed')",
            name="ck_facility_bookings_status",
        ),
        sa.CheckConstraint("guest_count >= 1", name="ck_facility_bookings_guest_count"),
        sa.CheckConstraint("end_time > start_time", name="ck_facility_bookings_time_order"),
        sa.ForeignKeyConstraint(["decided_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["facility_id"], ["facilities.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["flat_id"], ["flats.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["requested_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_facility_bookings_facility_id", "facility_bookings", ["facility_id"])
    op.create_index("ix_facility_bookings_flat_id", "facility_bookings", ["flat_id"])
    op.create_index("ix_facility_bookings_requested_by", "facility_bookings", ["requested_by"])
    op.create_index("ix_facility_bookings_booking_date", "facility_bookings", ["booking_date"])
    op.create_index("ix_facility_bookings_status", "facility_bookings", ["status"])

    op.create_table(
        "maintenance_invoices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("flat_id", sa.Uuid(), nullable=False),
        sa.Column("billed_user_id", sa.Uuid(), nullable=True),
        sa.Column("billing_period", sa.String(length=7), nullable=False),
        sa.Column("base_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("late_fee_paise", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("total_amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="unpaid"),
        sa.Column("late_fee_applied", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("waive_reason", sa.Text(), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('unpaid', 'paid', 'waived')", name="ck_invoices_status"),
        sa.CheckConstraint("base_amount_paise >= 0", name="ck_invoices_base_nonneg"),
        sa.CheckConstraint("late_fee_paise >= 0", name="ck_invoices_late_nonneg"),
        sa.CheckConstraint("total_amount_paise >= 0", name="ck_invoices_total_nonneg"),
        sa.ForeignKeyConstraint(["billed_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["flat_id"], ["flats.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("flat_id", "billing_period", name="uq_invoice_flat_period"),
    )
    op.create_index("ix_maintenance_invoices_flat_id", "maintenance_invoices", ["flat_id"])
    op.create_index("ix_maintenance_invoices_billing_period", "maintenance_invoices", ["billing_period"])
    op.create_index("ix_maintenance_invoices_due_date", "maintenance_invoices", ["due_date"])
    op.create_index("ix_maintenance_invoices_status", "maintenance_invoices", ["status"])

    op.create_table(
        "payment_orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("invoice_id", sa.Uuid(), nullable=False),
        sa.Column("flat_id", sa.Uuid(), nullable=False),
        sa.Column("payer_user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("provider_order_id", sa.String(length=120), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('created', 'paid', 'failed', 'expired')",
            name="ck_payment_orders_status",
        ),
        sa.ForeignKeyConstraint(["flat_id"], ["flats.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["invoice_id"], ["maintenance_invoices.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["payer_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_order_id"),
    )
    op.create_index("ix_payment_orders_invoice_id", "payment_orders", ["invoice_id"])
    op.create_index("ix_payment_orders_provider_order_id", "payment_orders", ["provider_order_id"], unique=True)

    op.create_table(
        "payments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("invoice_id", sa.Uuid(), nullable=False),
        sa.Column("flat_id", sa.Uuid(), nullable=False),
        sa.Column("payer_user_id", sa.Uuid(), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=10), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("razorpay_order_id", sa.String(length=120), nullable=True),
        sa.Column("razorpay_payment_id", sa.String(length=120), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("receipt_number", sa.String(length=60), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_paise > 0", name="ck_payments_amount_pos"),
        sa.CheckConstraint("status IN ('verified', 'failed')", name="ck_payments_status"),
        sa.ForeignKeyConstraint(["flat_id"], ["flats.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["invoice_id"], ["maintenance_invoices.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["payer_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("razorpay_payment_id"),
        sa.UniqueConstraint("receipt_number"),
    )
    op.create_index("ix_payments_invoice_id", "payments", ["invoice_id"])
    op.create_index("ix_payments_flat_id", "payments", ["flat_id"])

    op.create_table(
        "webhook_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("event_id", sa.String(length=160), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("signature_valid", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "event_id", name="uq_webhook_provider_event"),
    )
    op.create_index("ix_webhook_events_event_id", "webhook_events", ["event_id"])

    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entry_type", sa.String(length=20), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("amount_paise", sa.BigInteger(), nullable=False),
        sa.Column("direction", sa.String(length=10), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("reference_payment_id", sa.Uuid(), nullable=True),
        sa.Column("adjusted_entry_id", sa.Uuid(), nullable=True),
        sa.Column("adjustment_reason", sa.Text(), nullable=True),
        sa.Column("recorded_by", sa.Uuid(), nullable=True),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_paise > 0", name="ck_ledger_amount_pos"),
        sa.CheckConstraint("entry_type IN ('credit', 'debit', 'adjustment')", name="ck_ledger_type"),
        sa.CheckConstraint("direction IN ('inflow', 'outflow')", name="ck_ledger_direction"),
        sa.ForeignKeyConstraint(["adjusted_entry_id"], ["ledger_entries.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["recorded_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reference_payment_id"], ["payments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ledger_entries_category", "ledger_entries", ["category"])
    op.create_index("ix_ledger_entries_entry_date", "ledger_entries", ["entry_date"])

    # Database-level immutability triggers on payments and ledger_entries
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_immutable_mutation()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'Table % is append-only; UPDATE and DELETE are forbidden. Use adjustment entries instead.', TG_TABLE_NAME;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_payments_immutable
        BEFORE UPDATE OR DELETE ON payments
        FOR EACH ROW EXECUTE FUNCTION prevent_immutable_mutation();
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_ledger_entries_immutable
        BEFORE UPDATE OR DELETE ON ledger_entries
        FOR EACH ROW EXECUTE FUNCTION prevent_immutable_mutation();
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_ledger_entries_immutable ON ledger_entries;")
    op.execute("DROP TRIGGER IF EXISTS trg_payments_immutable ON payments;")
    op.execute("DROP FUNCTION IF EXISTS prevent_immutable_mutation();")
    op.drop_table("ledger_entries")
    op.drop_table("webhook_events")
    op.drop_table("payments")
    op.drop_table("payment_orders")
    op.drop_table("maintenance_invoices")
    op.drop_table("facility_bookings")
    op.drop_table("facilities")
