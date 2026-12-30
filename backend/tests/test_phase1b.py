"""Phase 1B integration tests: Notices RBAC, Complaints, Escalation, and Mandatory Demo Path."""
from __future__ import annotations

from datetime import timedelta

from app.core.security import utcnow
from app.extensions import db
from app.modules.complaints.models import Complaint
from app.modules.complaints.service import escalate_overdue_complaints
from app.modules.notices.models import Notice
from app.modules.staff.models import Staff
from app.services.scheduler import expire_outdated_notices
from tests.conftest import login_as


def _seed_suresh(app) -> str:
    with app.app_context():
        suresh = Staff(
            full_name="Suresh",
            staff_type="electrician",
            employment_type="society_staff",
            phone="+91-00000-00102",
            status="active",
            is_demo=True,
        )
        db.session.add(suresh)
        db.session.commit()
        return str(suresh.id)


def test_notices_rbac_and_read_tracking(client, seeded_env):
    # Resident & Security cannot create notices
    _, res_csrf = login_as(client, "priya@example.com", seeded_env["password"])
    denied_res = client.post(
        "/api/v1/notices",
        json={"title": "Unauthorized Notice", "body": "Should fail with 403."},
        headers={"X-CSRF-Token": res_csrf},
    )
    assert denied_res.status_code == 403
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": res_csrf})

    _, sec_csrf = login_as(client, "sec@example.com", seeded_env["password"])
    denied_sec = client.post(
        "/api/v1/notices",
        json={"title": "Unauthorized Security Notice", "body": "Should fail with 403."},
        headers={"X-CSRF-Token": sec_csrf},
    )
    assert denied_sec.status_code == 403
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": sec_csrf})

    # Management creates notice
    _, mgmt_csrf = login_as(client, "mgmt@example.com", seeded_env["password"])
    created = client.post(
        "/api/v1/notices",
        json={
            "title": "Elevator Maintenance",
            "body": "Block A elevator will be serviced tomorrow from 10 AM to 12 PM.",
            "category": "maintenance",
            "priority": "high",
            "is_pinned": True,
        },
        headers={"X-CSRF-Token": mgmt_csrf},
    )
    assert created.status_code == 201
    notice_id = created.get_json()["notice"]["id"]
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": mgmt_csrf})

    # Resident sees it unread, marks it read
    _, res_csrf = login_as(client, "priya@example.com", seeded_env["password"])
    listed = client.get("/api/v1/notices").get_json()["items"]
    assert len(listed) == 1
    assert listed[0]["is_read"] is False
    marked = client.post(f"/api/v1/notices/{notice_id}/read", headers={"X-CSRF-Token": res_csrf})
    assert marked.status_code == 200
    assert client.get("/api/v1/notices").get_json()["items"][0]["is_read"] is True


def test_notice_expiry_job(app, client, seeded_env):
    with app.app_context():
        expired = Notice(
            title="Past Notice",
            body="This notice already expired yesterday.",
            category="general",
            priority="low",
            is_active=True,
            expires_at=utcnow() - timedelta(hours=2),
        )
        db.session.add(expired)
        db.session.commit()

    res = expire_outdated_notices(app)
    assert res["notices_expired"] == 1
    with app.app_context():
        assert db.session.query(Notice).filter_by(title="Past Notice").first().is_active is False


def test_mandatory_demo_path_priya_ananya_suresh(app, client, seeded_env):
    """Priya raises complaint -> Ananya assigns to Suresh & resolves -> Priya sees it resolved."""
    suresh_id = _seed_suresh(app)

    # 1. Priya raises a complaint
    _, priya_csrf = login_as(client, "priya@example.com", seeded_env["password"])
    created = client.post(
        "/api/v1/complaints",
        json={
            "title": "Hallway switch sparking",
            "description": "The main corridor light switch outside A-101 sparks when toggled.",
            "category": "electrical",
            "priority": "high",
        },
        headers={"X-CSRF-Token": priya_csrf},
    )
    assert created.status_code == 201
    complaint_id = created.get_json()["complaint"]["id"]
    assert created.get_json()["complaint"]["status"] == "open"
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": priya_csrf})

    # Security forbidden from complaints
    _, sec_csrf = login_as(client, "sec@example.com", seeded_env["password"])
    assert client.get("/api/v1/complaints").status_code == 403
    assert client.get(f"/api/v1/complaints/{complaint_id}").status_code == 403
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": sec_csrf})

    # Arjun (different flat) cannot access Priya's complaint
    _, arjun_csrf = login_as(client, "arjun@example.com", seeded_env["password"])
    assert client.get(f"/api/v1/complaints/{complaint_id}").status_code == 403
    assert client.get("/api/v1/complaints").get_json()["items"] == []
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": arjun_csrf})

    # 2. Ananya (Management) assigns to Suresh and resolves it
    _, mgmt_csrf = login_as(client, "mgmt@example.com", seeded_env["password"])
    assigned = client.patch(
        f"/api/v1/complaints/{complaint_id}/assign",
        json={"staff_id": suresh_id, "note": "Suresh dispatched with replacement switch."},
        headers={"X-CSRF-Token": mgmt_csrf},
    )
    assert assigned.status_code == 200
    assert assigned.get_json()["complaint"]["assigned_staff_name"] == "Suresh"
    assert assigned.get_json()["complaint"]["status"] == "in_progress"

    resolved = client.patch(
        f"/api/v1/complaints/{complaint_id}/status",
        json={"status": "resolved", "note": "Switch replaced and tested safely."},
        headers={"X-CSRF-Token": mgmt_csrf},
    )
    assert resolved.status_code == 200
    assert resolved.get_json()["complaint"]["status"] == "resolved"
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": mgmt_csrf})

    # 3. Priya logs back in and sees it resolved with full history
    _, priya_csrf = login_as(client, "priya@example.com", seeded_env["password"])
    detail = client.get(f"/api/v1/complaints/{complaint_id}").get_json()["complaint"]
    assert detail["status"] == "resolved"
    assert detail["assigned_staff_name"] == "Suresh"
    events = [h["event_type"] for h in detail["history"]]
    assert "created" in events and "assigned" in events and "status_change" in events

    # Resident can confirm & close
    closed = client.patch(
        f"/api/v1/complaints/{complaint_id}/status",
        json={"status": "closed", "note": "Confirmed fixed, thank you!"},
        headers={"X-CSRF-Token": priya_csrf},
    )
    assert closed.status_code == 200
    assert closed.get_json()["complaint"]["status"] == "closed"


def test_complaint_escalation_flags_overdue(app, client, seeded_env):
    _, priya_csrf = login_as(client, "priya@example.com", seeded_env["password"])
    created = client.post(
        "/api/v1/complaints",
        json={
            "title": "Water leak in lobby",
            "description": "Continuous dripping from overhead pipe near stairwell.",
            "category": "plumbing",
            "priority": "urgent",
        },
        headers={"X-CSRF-Token": priya_csrf},
    )
    assert created.status_code == 201
    cid = created.get_json()["complaint"]["id"]

    # Force SLA into the past
    with app.app_context():
        row = db.session.get(Complaint, cid)
        row.sla_due_at = utcnow() - timedelta(minutes=10)
        db.session.commit()
        count = escalate_overdue_complaints()
        assert count == 1
        refreshed = db.session.get(Complaint, cid)
        assert refreshed.is_escalated is True
        assert refreshed.escalated_at is not None
