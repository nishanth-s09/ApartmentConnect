"""pytest fixtures for ApartmentConnect Phase 1A.

Uses TEST_DATABASE_URL (PostgreSQL) when reachable; gracefully uses SQLite in-memory
ONLY for pure logic? NO — prompt requires real PostgreSQL rules & constraints, so we
connect to PostgreSQL (`apartment_connect_test`) and skip cleanly if PG is unreachable.
"""
from __future__ import annotations

import os
from datetime import date

import pytest
from sqlalchemy import text

os.environ.setdefault("FLASK_ENV", "testing")

from app import create_app
from app.core.security import hash_password, utcnow
from app.extensions import db
from app.modules.auth.models import User
from app.modules.property.models import Block, Flat, FlatResidency, SocietySettings
from app.modules.property.service import _sync_billing_contact


@pytest.fixture()
def app():
    application = create_app("testing")
    application.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_pre_ping": True,
        "connect_args": {"connect_timeout": 2},
    }
    with application.app_context():
        try:
            db.session.execute(text("SELECT 1"))
        except Exception as exc:
            pytest.skip(f"PostgreSQL test database unavailable (configure TEST_DATABASE_URL in .env): {exc}")

        db.drop_all()
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def get_csrf(client) -> str:
    resp = client.get("/api/v1/auth/csrf")
    assert resp.status_code == 200
    return resp.get_json()["csrf_token"]


def login_as(client, email: str, password: str) -> tuple[dict, str]:
    csrf = get_csrf(client)
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={"X-CSRF-Token": csrf},
    )
    assert resp.status_code == 200, resp.get_json()
    data = resp.get_json()
    return data, data["csrf_token"]


@pytest.fixture()
def seeded_env(app):
    """Create minimal isolated fixture data (never hardcoded prod passwords)."""
    pw = "StrongTestPass#2026"
    with app.app_context():
        settings = SocietySettings(
            apartment_name="Green Meadows Residency",
            default_maintenance_paise=200000,
            due_day_of_month=10,
            late_fee_paise=10000,
            parking_capacity=60,
            is_demo=True,
        )
        db.session.add(settings)

        block_a = Block(code="A", name="Block A", floor_count=4, flats_per_floor=4, is_demo=True)
        block_b = Block(code="B", name="Block B", floor_count=4, flats_per_floor=4, is_demo=True)
        db.session.add_all([block_a, block_b])
        db.session.flush()

        flat_a101 = Flat(block_id=block_a.id, floor_number=1, flat_number="A-101", is_demo=True)
        flat_b202 = Flat(block_id=block_b.id, floor_number=2, flat_number="B-202", is_demo=True)
        db.session.add_all([flat_a101, flat_b202])
        db.session.flush()

        mgmt = User(
            email="mgmt@example.com",
            full_name="Ananya Rao",
            role="management",
            status="active",
            password_hash=hash_password(pw),
            approved_at=utcnow(),
            is_demo=True,
        )
        sec = User(
            email="sec@example.com",
            full_name="Ramesh Kumar",
            role="security",
            status="active",
            password_hash=hash_password(pw),
            approved_at=utcnow(),
            is_demo=True,
        )
        priya = User(
            email="priya@example.com",
            full_name="Priya Sharma",
            role="resident",
            status="active",
            password_hash=hash_password(pw),
            approved_at=utcnow(),
            is_demo=True,
        )
        arjun = User(
            email="arjun@example.com",
            full_name="Arjun Nair",
            role="resident",
            status="active",
            password_hash=hash_password(pw),
            approved_at=utcnow(),
            is_demo=True,
        )
        db.session.add_all([mgmt, sec, priya, arjun])
        db.session.flush()

        db.session.add(
            FlatResidency(
                flat_id=flat_a101.id,
                user_id=priya.id,
                residency_type="owner",
                move_in_date=date(2025, 1, 1),
                is_active=True,
            )
        )
        db.session.add(
            FlatResidency(
                flat_id=flat_b202.id,
                user_id=arjun.id,
                residency_type="tenant",
                move_in_date=date(2025, 2, 1),
                is_active=True,
            )
        )
        db.session.flush()
        _sync_billing_contact(flat_a101)
        _sync_billing_contact(flat_b202)
        db.session.commit()

        return {
            "password": pw,
            "mgmt_id": str(mgmt.id),
            "sec_id": str(sec.id),
            "priya_id": str(priya.id),
            "arjun_id": str(arjun.id),
            "flat_a101_id": str(flat_a101.id),
            "flat_b202_id": str(flat_b202.id),
        }
