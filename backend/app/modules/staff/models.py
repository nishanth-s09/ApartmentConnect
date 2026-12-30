"""Staff model (minimal Phase 1B stub for complaint assignment; full CRUD in Phase 4)."""
from __future__ import annotations

import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.security import utcnow
from app.extensions import db

STAFF_TYPES = ("security", "maid", "cleaner", "maintenance", "electrician", "plumber", "other")
EMPLOYMENT_TYPES = ("society_staff", "domestic_help")
STAFF_STATUSES = ("active", "inactive", "archived")


class Staff(db.Model):
    __tablename__ = "staff"
    __table_args__ = (
        CheckConstraint(
            "staff_type IN ('security', 'maid', 'cleaner', 'maintenance', 'electrician', 'plumber', 'other')",
            name="ck_staff_type",
        ),
        CheckConstraint(
            "employment_type IN ('society_staff', 'domestic_help')",
            name="ck_staff_employment_type",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'archived')",
            name="ck_staff_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    staff_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    employment_type: Mapped[str] = mapped_column(String(30), nullable=False, default="society_staff", index=True)
    monthly_salary_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    duty_shift: Mapped[str | None] = mapped_column(String(60), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active", index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
