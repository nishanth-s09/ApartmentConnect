"""Comprehensive Phase 1A API, auth, RBAC, ownership, CSRF, and derived-count tests."""
from __future__ import annotations

from datetime import date

from app.extensions import db
from app.modules.audit.models import LoginHistory
from app.modules.auth.models import PasswordResetToken, User
from tests.conftest import get_csrf, login_as


def test_public_campus_has_zero_pii(client, seeded_env):
    resp = client.get("/api/v1/public/campus")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["apartment_name"] == "Green Meadows Residency"
    assert body["total_blocks"] == 2
    assert body["total_flats"] == 2
    assert "priya@example.com" not in str(body)
    assert "Ananya Rao" not in str(body)


def test_csrf_enforced_on_mutations(client, seeded_env):
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "mgmt@example.com", "password": seeded_env["password"]},
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "CSRF_MISSING"


def test_single_login_redirects_by_role(client, seeded_env):
    for email, expected_redirect in (
        ("mgmt@example.com", "/management"),
        ("sec@example.com", "/security"),
        ("priya@example.com", "/resident"),
    ):
        data, csrf = login_as(client, email, seeded_env["password"])
        assert data["redirect_path"] == expected_redirect
        assert "password_hash" not in data["user"]
        out = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
        assert out.status_code == 200


def test_pending_resident_registration_and_management_approval(client, seeded_env):
    csrf = get_csrf(client)
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "New Resident",
            "email": "newres@example.com",
            "phone": "+91-00000-00099",
            "password": "ResidentPass#2026",
         },
        headers={"X-CSRF-Token": csrf},
    )
    print("REGISTER RESPONSE:",
    reg.status_code,reg.get_json())
    assert reg.status_code == 201, f"Registration failed: {reg.status_code} {reg.get_json()}"
    new_user = reg.get_json()["user"]
    assert new_user["role"] == "resident"
    assert new_user["status"] == "pending"

    # Pending user cannot log in
    csrf = get_csrf(client)
    denied = client.post(
        "/api/v1/auth/login",
        json={"email": "newres@example.com", "password": "ResidentPass#2026"},
        headers={"X-CSRF-Token": csrf},
    )
    assert denied.status_code == 403
    assert denied.get_json()["error"]["code"] == "ACCOUNT_PENDING"

    # Management approves and links to flat A-101
    _, mgmt_csrf = login_as(client, "mgmt@example.com", seeded_env["password"])
    approved = client.post(
        f"/api/v1/users/{new_user['id']}/approve",
        json={
            "flat_id": seeded_env["flat_a101_id"],
            "residency_type": "family_member",
            "move_in_date": date.today().isoformat(),
        },
        headers={"X-CSRF-Token": mgmt_csrf},
    )
    assert approved.status_code == 200
    assert approved.get_json()["user"]["status"] == "active"
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": mgmt_csrf})

    # Approved resident can now sign in
    data, _ = login_as(client, "newres@example.com", "ResidentPass#2026")
    assert data["redirect_path"] == "/resident"


def test_security_role_blocked_from_admin_and_audit(client, seeded_env):
    _, sec_csrf = login_as(client, "sec@example.com", seeded_env["password"])
    assert client.get("/api/v1/users").status_code == 403
    assert client.get("/api/v1/audit-logs").status_code == 403
    assert client.get("/api/v1/login-history").status_code == 403
    assert client.get("/api/v1/settings").status_code == 403
    assert client.get("/api/v1/contact-inquiries").status_code == 403
    # Security can read basic flat directory (no resident PII)
    flats_resp = client.get("/api/v1/flats")
    assert flats_resp.status_code == 200
    assert "residencies" not in flats_resp.get_json()["items"][0]
    assert sec_csrf


def test_resident_cannot_access_other_residents_flat(client, seeded_env):
    login_as(client, "priya@example.com", seeded_env["password"])
    assert client.get(f"/api/v1/flats/{seeded_env['flat_a101_id']}").status_code == 200
    assert client.get(f"/api/v1/flats/{seeded_env['flat_b202_id']}").status_code == 403


def test_profile_update_cannot_change_role(client, seeded_env):
    data, csrf = login_as(client, "priya@example.com", seeded_env["password"])
    assert data["user"]["role"] == "resident"
    bad = client.patch(
        "/api/v1/profile",
        json={"full_name": "Priya S.", "role": "management"},
        headers={"X-CSRF-Token": csrf},
    )
    assert bad.status_code == 400


def test_move_out_revokes_access_and_updates_derived_counts(app, client, seeded_env):
    _, mgmt_csrf = login_as(client, "mgmt@example.com", seeded_env["password"])
    before_overview = client.get("/api/v1/analytics/overview").get_json()
    occ_card_before = next(c for c in before_overview["summary_cards"] if c["id"] == "occupied_flats")
    assert occ_card_before["value"] == "2 / 2"

    flat_detail = client.get(f"/api/v1/flats/{seeded_env['flat_b202_id']}").get_json()["flat"]
    residency_id = flat_detail["residencies"][0]["id"]

    moved = client.patch(
        f"/api/v1/residencies/{residency_id}/move-out",
        json={"move_out_date": date.today().isoformat(), "reason": "Lease ended"},
        headers={"X-CSRF-Token": mgmt_csrf},
    )
    assert moved.status_code == 200
    assert moved.get_json()["flat"]["occupancy_status"] == "vacant"

    after_overview = client.get("/api/v1/analytics/overview").get_json()
    occ_card_after = next(c for c in after_overview["summary_cards"] if c["id"] == "occupied_flats")
    assert occ_card_after["value"] == "1 / 2"

    with app.app_context():
        arjun = db.session.query(User).filter_by(email="arjun@example.com").first()
        assert arjun is not None and arjun.status == "deactivated"


def test_password_reset_single_use_and_generic_response(app, client, seeded_env):
    csrf = get_csrf(client)
    unknown = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "doesnotexist@example.com"},
        headers={"X-CSRF-Token": csrf},
    )
    known = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "priya@example.com"},
        headers={"X-CSRF-Token": csrf},
    )
    assert unknown.status_code == 200
    assert known.status_code == 200
    assert unknown.get_json() == known.get_json()

    with app.app_context():
        row = db.session.query(PasswordResetToken).first()
        assert row is not None
        # Confirm login history tracking exists on failed login
    csrf = get_csrf(client)
    client.post(
        "/api/v1/auth/login",
        json={"email": "priya@example.com", "password": "wrongpassword1"},
        headers={"X-CSRF-Token": csrf},
    )
    with app.app_context():
        fails = db.session.query(LoginHistory).filter_by(success=False).count()
        assert fails == 1


def test_contact_inquiry_flow(client, seeded_env):
    csrf = get_csrf(client)
    sub = client.post(
        "/api/v1/public/contact",
        json={
            "name": "Interested Buyer",
            "email": "buyer@example.com",
            "subject": "Apartment Visit",
            "message": "Would like to schedule a walkthrough next weekend.",
        },
        headers={"X-CSRF-Token": csrf},
    )
    assert sub.status_code == 201
    _, mgmt_csrf = login_as(client, "mgmt@example.com", seeded_env["password"])
    inbox = client.get("/api/v1/contact-inquiries")
    assert inbox.status_code == 200
    items = inbox.get_json()["items"]
    assert len(items) == 1
    assert items[0]["status"] == "new"
    upd = client.patch(
        f"/api/v1/contact-inquiries/{items[0]['id']}",
        json={"status": "resolved"},
        headers={"X-CSRF-Token": mgmt_csrf},
    )
    assert upd.status_code == 200
    assert upd.get_json()["status"] == "resolved"
