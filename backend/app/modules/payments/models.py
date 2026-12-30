"""Billing, Razorpay orders, immutable payments, webhooks, and append-only ledger models."""
from __future__ import annotations

import uuid

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.security import utcnow
from app.extensions import db


class MaintenanceInvoice(db.Model):
    __tablename__ = "maintenance_invoices"
    __table_args__ = (
        UniqueConstraint("flat_id", "billing_period", name="uq_invoice_flat_period"),
        CheckConstraint(
            "status IN ('unpaid', 'paid', 'waived')",
            name="ck_invoices_status",
        ),
        CheckConstraint("base_amount_paise >= 0", name="ck_invoices_base_nonneg"),
        CheckConstraint("late_fee_paise >= 0", name="ck_invoices_late_nonneg"),
        CheckConstraint("total_amount_paise >= 0", name="ck_invoices_total_nonneg"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flat_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    billed_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    billing_period: Mapped[str] = mapped_column(String(7), nullable=False, index=True)  # YYYY-MM
    base_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    late_fee_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    total_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    due_date: Mapped[Date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="unpaid", index=True)
    late_fee_applied: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    waive_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    paid_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class PaymentOrder(db.Model):
    """Mutable checkout order intent kept separate so `payments` stays strictly append-only."""
    __tablename__ = "payment_orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('created', 'paid', 'failed', 'expired')",
            name="ck_payment_orders_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("maintenance_invoices.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    flat_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False
    )
    payer_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False, default="razorpay_test")
    provider_order_id: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="created")
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class Payment(db.Model):
    """Strictly APPEND-ONLY immutable payment record (PG trigger blocks UPDATE/DELETE)."""
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="ck_payments_amount_pos"),
        CheckConstraint("status IN ('verified', 'failed')", name="ck_payments_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("maintenance_invoices.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    flat_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    payer_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    provider: Mapped[str] = mapped_column(String(30), nullable=False, default="razorpay_test")
    razorpay_order_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="verified")
    receipt_number: Mapped[str | None] = mapped_column(String(60), unique=True, nullable=True)
    verified_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class WebhookEvent(db.Model):
    __tablename__ = "webhook_events"
    __table_args__ = (
        UniqueConstraint("provider", "event_id", name="uq_webhook_provider_event"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    event_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    processed_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class LedgerEntry(db.Model):
    """Strictly APPEND-ONLY financial ledger (PG trigger blocks UPDATE/DELETE)."""
    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint("amount_paise > 0", name="ck_ledger_amount_pos"),
        CheckConstraint("entry_type IN ('credit', 'debit', 'adjustment')", name="ck_ledger_type"),
        CheckConstraint("direction IN ('inflow', 'outflow')", name="ck_ledger_direction"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entry_type: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reference_payment_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=True
    )
    adjusted_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ledger_entries.id", ondelete="RESTRICT"), nullable=True
    )
    adjustment_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    entry_date: Mapped[Date] = mapped_column(Date, nullable=False, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
