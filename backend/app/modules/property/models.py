"""Property models: SocietySettings, Block, Flat, FlatResidency."""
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
    Index,
    Integer,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.security import utcnow
from app.extensions import db


class SocietySettings(db.Model):
    __tablename__ = "society_settings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    apartment_name: Mapped[str] = mapped_column(String(160), nullable=False, default="Green Meadows Residency")
    # Integer paise defaults: ₹2,000 maintenance, due 10th, ₹100 one-time late fee
    default_maintenance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=200000)
    due_day_of_month: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    late_fee_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=10000)
    late_fee_grace_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Escalation SLA stubs (used in Phase 1B)
    escalation_low_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=72)
    escalation_medium_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=48)
    escalation_high_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    escalation_urgent_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    parking_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    facility_summary: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        default=lambda: {"items": ["Clubhouse", "Gym", "Badminton Court"]},
    )
    ai_config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class Block(db.Model):
    __tablename__ = "blocks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    floor_count: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    flats_per_floor: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    scene_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    flats: Mapped[list[Flat]] = relationship(back_populates="block", cascade="all, delete-orphan")


class Flat(db.Model):
    __tablename__ = "flats"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    block_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("blocks.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    floor_number: Mapped[int] = mapped_column(Integer, nullable=False)
    flat_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    billing_contact_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    block: Mapped[Block] = relationship(back_populates="flats")
    residencies: Mapped[list[FlatResidency]] = relationship(back_populates="flat")


class FlatResidency(db.Model):
    __tablename__ = "flat_residencies"
    __table_args__ = (
        CheckConstraint(
            "residency_type IN ('owner', 'tenant', 'family_member')",
            name="ck_flat_residencies_type",
        ),
        Index(
            "uq_active_billing_contact_per_flat",
            "flat_id",
            unique=True,
            postgresql_where=text("is_active = TRUE AND is_billing_contact = TRUE"),
        ),
        Index(
            "ix_flat_residencies_user_active",
            "user_id",
            "is_active",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    flat_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    residency_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_billing_contact: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    move_in_date: Mapped[Date] = mapped_column(Date, nullable=False)
    move_out_date: Mapped[Date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    flat: Mapped[Flat] = relationship(back_populates="residencies")
