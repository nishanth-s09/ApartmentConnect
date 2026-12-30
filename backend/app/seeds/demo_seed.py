"""Idempotent fictional demo seed script: Green Meadows Residency (Phases 1A + 1B).

Passwords are read strictly from environment variables:
  DEMO_MANAGEMENT_PASSWORD
  DEMO_SECURITY_PASSWORD
  DEMO_RESIDENT_PASSWORD
Never hardcodes real credentials or personal data.
"""
from __future__ import annotations

import os
from datetime import date, time, timedelta

from app.core.security import hash_password, utcnow, validate_password_strength
from app.extensions import db
from app.modules.auth.models import User
from app.modules.complaints.models import Complaint, ComplaintHistory
from app.modules.contact.models import ContactInquiry
from app.modules.facilities.models import Facility
from app.modules.notices.models import Notice
from app.modules.notifications.models import Notification
from app.modules.payments.service import generate_monthly_dues
from app.modules.property.models import Block, Flat, FlatResidency, SocietySettings
from app.modules.property.service import _sync_billing_contact
from app.modules.staff.models import Staff

BLOCK_DEFS = [
    ("A", "Block A — Banyan Wing", [-9.2, 0, -1.6], 0.08, "#F7F7F2"),
    ("B", "Block B — Gulmohar Wing", [0.0, 0, 1.2], 0.0, "#F2F3EC"),
    ("C", "Block C — Neem Wing", [9.2, 0, -1.6], -0.08, "#EFEFE8"),
]


def _require_env_password(env_name: str) -> str:
    value = os.environ.get(env_name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing required environment variable '{env_name}' for demo seeding. "
            "Set it in your local .env file (never commit .env)."
        )
    err = validate_password_strength(value)
    if err:
        raise RuntimeError(f"Environment variable '{env_name}' is too weak: {err}")
    return value


def _upsert_demo_user(
    email: str,
    full_name: str,
    phone: str,
    role: str,
    password: str,
    approved_by=None,
) -> User:
    user = db.session.query(User).filter_by(email=email.lower()).first()
    if user is None:
        user = User(
            email=email.lower(),
            full_name=full_name,
            phone=phone,
            role=role,
            status="active",
            password_hash=hash_password(password),
            approved_at=utcnow(),
            approved_by=approved_by,
            is_demo=True,
        )
        db.session.add(user)
        db.session.flush()
    return user


def _upsert_demo_staff(full_name: str, staff_type: str, employment_type: str, phone: str) -> Staff:
    row = db.session.query(Staff).filter_by(full_name=full_name, staff_type=staff_type).first()
    if row is None:
        row = Staff(
            full_name=full_name,
            staff_type=staff_type,
            employment_type=employment_type,
            phone=phone,
            status="active",
            is_demo=True,
        )
        db.session.add(row)
        db.session.flush()
    return row


def seed_green_meadows() -> dict[str, int]:
    mgmt_pw = _require_env_password("DEMO_MANAGEMENT_PASSWORD")
    sec_pw = _require_env_password("DEMO_SECURITY_PASSWORD")
    res_pw = _require_env_password("DEMO_RESIDENT_PASSWORD")

    created_blocks = 0
    created_flats = 0

    settings = db.session.query(SocietySettings).first()
    if settings is None:
        settings = SocietySettings(
            apartment_name="Green Meadows Residency",
            default_maintenance_paise=200000,
            due_day_of_month=10,
            late_fee_paise=10000,
            late_fee_grace_days=0,
            parking_capacity=60,
            facility_summary={"items": ["Clubhouse", "Gym", "Badminton Court"]},
            is_demo=True,
        )
        db.session.add(settings)
        db.session.flush()

    blocks_by_code: dict[str, Block] = {}
    for code, name, pos, rot_y, tint in BLOCK_DEFS:
        block = db.session.query(Block).filter_by(code=code).first()
        if block is None:
            block = Block(
                code=code,
                name=name,
                floor_count=4,
                flats_per_floor=4,
                scene_metadata={"position": pos, "rotation_y": rot_y, "color_tint": tint},
                is_demo=True,
            )
            db.session.add(block)
            db.session.flush()
            created_blocks += 1
        blocks_by_code[code] = block

    flats_by_no: dict[str, Flat] = {}
    for code, block in blocks_by_code.items():
        for floor in range(1, block.floor_count + 1):
            for unit in range(1, block.flats_per_floor + 1):
                flat_number = f"{code}-{floor}0{unit}"
                flat = db.session.query(Flat).filter_by(flat_number=flat_number).first()
                if flat is None:
                    flat = Flat(
                        block_id=block.id,
                        floor_number=floor,
                        flat_number=flat_number,
                        is_demo=True,
                    )
                    db.session.add(flat)
                    db.session.flush()
                    created_flats += 1
                flats_by_no[flat_number] = flat

    ananya = _upsert_demo_user("ananya.rao@example.com", "Ananya Rao", "+91-00000-00001", "management", mgmt_pw)
    _upsert_demo_user("ramesh.kumar@example.com", "Ramesh Kumar", "+91-00000-00002", "security", sec_pw, ananya.id)
    priya = _upsert_demo_user("priya.sharma@example.com", "Priya Sharma", "+91-00000-00011", "resident", res_pw, ananya.id)
    arjun = _upsert_demo_user("arjun.nair@example.com", "Arjun Nair", "+91-00000-00012", "resident", res_pw, ananya.id)
    meera = _upsert_demo_user("meera.iyer@example.com", "Meera Iyer", "+91-00000-00013", "resident", res_pw, ananya.id)

    for user, flat_no, res_type, move_in in [
        (priya, "A-101", "owner", date(2025, 1, 15)),
        (arjun, "B-202", "tenant", date(2025, 4, 1)),
        (meera, "C-303", "owner", date(2024, 11, 10)),
    ]:
        flat = flats_by_no[flat_no]
        existing = (
            db.session.query(FlatResidency)
            .filter_by(flat_id=flat.id, user_id=user.id, is_active=True)
            .first()
        )
        if existing is None:
            db.session.add(
                FlatResidency(
                    flat_id=flat.id,
                    user_id=user.id,
                    residency_type=res_type,
                    is_billing_contact=False,
                    move_in_date=move_in,
                    is_active=True,
                )
            )
            db.session.flush()
            _sync_billing_contact(flat)

    # Minimal demo staff for Phase 1B complaint assignment (full CRUD in Phase 4)
    _upsert_demo_staff("Lakshmi", "maid", "domestic_help", "+91-00000-00101")
    suresh = _upsert_demo_staff("Suresh", "electrician", "society_staff", "+91-00000-00102")
    _upsert_demo_staff("Manju", "plumber", "society_staff", "+91-00000-00103")

    # Seed default facilities (Clubhouse, Gym, Badminton Court)
    for name, desc, cap, dur, open_t, close_t, needs_app in [
        ("Clubhouse", "Multi-purpose community hall for gatherings and celebrations.", 1, 120, time(8, 0), time(22, 0), True),
        ("Gym", "Air-conditioned fitness room with cardio and strength zones.", 10, 60, time(6, 0), time(22, 0), False),
        ("Badminton Court", "Indoor court reserved per flat session.", 1, 60, time(6, 0), time(21, 0), False),
    ]:
        if db.session.query(Facility.id).filter_by(name=name).first() is None:
            db.session.add(
                Facility(
                    name=name,
                    description=desc,
                    max_capacity=cap,
                    slot_duration_minutes=dur,
                    open_time=open_t,
                    close_time=close_t,
                    requires_approval=needs_app,
                    is_active=True,
                    is_demo=True,
                )
            )
    db.session.flush()

    # Generate current-month demo invoices idempotently
    generate_monthly_dues(is_demo=True)

    # Sample demo notices
    if db.session.query(Notice.id).count() == 0:
        now = utcnow()
        db.session.add_all(
            [
                Notice(
                    title="Scheduled Water Tank Cleaning — Block A & B",
                    body="Overhead tanks for Blocks A and B will undergo routine cleaning this Saturday from 10:00 AM to 2:00 PM IST. Please store water accordingly.",
                    category="maintenance",
                    priority="high",
                    is_pinned=True,
                    expires_at=now + timedelta(days=30),
                    created_by=ananya.id,
                    is_demo=True,
                ),
                Notice(
                    title="Monthly Maintenance Due Reminder",
                    body="Reminder: standard monthly maintenance is due on the 10th of each month. Online Razorpay test checkout launches in Phase 1C.",
                    category="billing",
                    priority="normal",
                    is_pinned=False,
                    expires_at=now + timedelta(days=30),
                    created_by=ananya.id,
                    is_demo=True,
                ),
            ]
        )

    # Sample demo complaint (Priya A-101)
    if db.session.query(Complaint.id).count() == 0:
        now = utcnow()
        sample_c = Complaint(
            flat_id=flats_by_no["A-101"].id,
            created_by=priya.id,
            assigned_staff_id=suresh.id,
            title="Corridor light flickering outside A-101",
            description="The warm LED ceiling light in the Block A first-floor corridor flickers intermittently after 7 PM.",
            category="electrical",
            priority="medium",
            status="in_progress",
            sla_due_at=now + timedelta(hours=36),
            is_demo=True,
        )
        db.session.add(sample_c)
        db.session.flush()
        db.session.add_all(
            [
                ComplaintHistory(
                    complaint_id=sample_c.id,
                    actor_id=priya.id,
                    event_type="created",
                    to_value="open",
                    note="Submitted for flat A-101 (electrical, medium).",
                ),
                ComplaintHistory(
                    complaint_id=sample_c.id,
                    actor_id=ananya.id,
                    event_type="assigned",
                    to_value="Suresh",
                    note="Assigned to Suresh (electrician) for inspection.",
                ),
            ]
        )

    for demo_user in (ananya, priya, arjun, meera):
        if db.session.query(Notification.id).filter_by(user_id=demo_user.id).first() is None:
            db.session.add(
                Notification(
                    user_id=demo_user.id,
                    type="welcome",
                    title="Welcome to Green Meadows Residency (Demo data)",
                    body="Notices, complaints, and automated SLA escalation are now active.",
                    link_url="/management" if demo_user.role == "management" else "/resident",
                    is_read=False,
                )
            )

    if db.session.query(ContactInquiry.id).first() is None:
        db.session.add(
            ContactInquiry(
                name="Demo Visitor",
                email="visitor@example.com",
                subject="Tour of Clubhouse Facilities",
                message="Sample homepage inquiry created by the demo seed script.",
                status="new",
            )
        )

    db.session.commit()
    return {
        "blocks_created": created_blocks,
        "flats_created": created_flats,
        "total_blocks": db.session.query(Block.id).count(),
        "total_flats": db.session.query(Flat.id).count(),
        "total_users": db.session.query(User.id).count(),
        "total_staff": db.session.query(Staff.id).count(),
        "total_notices": db.session.query(Notice.id).count(),
        "total_complaints": db.session.query(Complaint.id).count(),
    }
