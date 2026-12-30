"""Live DB-derived overview KPIs and recent activity (max 4 KPI cards per role)."""
from __future__ import annotations

from flask import Blueprint, g, jsonify
from sqlalchemy import or_

from app.core.authz import require_auth
from app.core.security import utcnow
from app.extensions import db
from app.modules.audit.models import AuditLog, LoginHistory
from app.modules.auth.models import User
from app.modules.complaints.models import Complaint
from app.modules.notices.models import Notice, NoticeRead
from app.modules.notifications.models import Notification
from app.modules.property.models import Block, Flat, FlatResidency, SocietySettings

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/v1/analytics")


def _unread_notices_count(user_id) -> int:
    now = utcnow()
    active_ids = {
        nid
        for (nid,) in db.session.query(Notice.id)
        .filter(
            Notice.is_active.is_(True),
            or_(Notice.expires_at.is_(None), Notice.expires_at > now),
        )
        .all()
    }
    if not active_ids:
        return 0
    read_ids = {
        nid
        for (nid,) in db.session.query(NoticeRead.notice_id)
        .filter(NoticeRead.user_id == user_id, NoticeRead.notice_id.in_(active_ids))
        .all()
    }
    return len(active_ids - read_ids)


@analytics_bp.get("/overview")
@require_auth
def role_overview():
    user = g.current_user
    settings = db.session.query(SocietySettings).first()
    is_demo = bool(settings.is_demo) if settings else False

    if user.role == "management":
        total_flats = db.session.query(Flat.id).count()
        occupied_flats = (
            db.session.query(FlatResidency.flat_id)
            .filter(FlatResidency.is_active.is_(True))
            .distinct()
            .count()
        )
        pending_approvals = (
            db.session.query(User.id)
            .filter_by(role="resident", status="pending")
            .count()
        )
        open_complaints = (
            db.session.query(Complaint.id)
            .filter(Complaint.status.in_(("open", "in_progress", "reopened")))
            .count()
        )
        escalated_complaints = (
            db.session.query(Complaint.id)
            .filter(
                Complaint.status.in_(("open", "in_progress", "reopened")),
                Complaint.is_escalated.is_(True),
            )
            .count()
        )
        total_blocks = db.session.query(Block.id).count()
        suspicious_logins = (
            db.session.query(LoginHistory.id)
            .filter_by(is_suspicious=True)
            .count()
        )
        recent_audit = (
            db.session.query(AuditLog, User.full_name)
            .outerjoin(User, User.id == AuditLog.actor_id)
            .order_by(AuditLog.created_at.desc())
            .limit(8)
            .all()
        )
        occupancy_pct = round((occupied_flats / total_flats) * 100, 1) if total_flats else 0.0
        return jsonify(
            {
                "role": "management",
                "is_demo": is_demo,
                "summary_cards": [
                    {
                        "id": "occupied_flats",
                        "label": "Occupied Flats",
                        "value": f"{occupied_flats} / {total_flats}",
                        "hint": f"{occupancy_pct}% across {total_blocks} blocks",
                    },
                    {
                        "id": "pending_approvals",
                        "label": "Pending Approvals",
                        "value": str(pending_approvals),
                        "hint": "Residents awaiting review",
                    },
                    {
                        "id": "open_complaints",
                        "label": "Open Complaints",
                        "value": str(open_complaints),
                        "hint": f"{escalated_complaints} escalated past SLA",
                    },
                    {
                        "id": "security_alerts",
                        "label": "Suspicious Logins",
                        "value": str(suspicious_logins),
                        "hint": "Review in Audit Logs",
                    },
                ],
                "recent_activity": [
                    {
                        "id": str(log.id),
                        "title": log.action.replace("_", " ").title(),
                        "description": f"{name or 'System'} ({log.actor_role}) · {log.entity_type}",
                        "created_at": log.created_at.isoformat(),
                    }
                    for log, name in recent_audit
                ],
            }
        )

    if user.role == "resident":
        active_links = (
            db.session.query(FlatResidency, Flat, Block)
            .join(Flat, Flat.id == FlatResidency.flat_id)
            .join(Block, Block.id == Flat.block_id)
            .filter(FlatResidency.user_id == user.id, FlatResidency.is_active.is_(True))
            .all()
        )
        flat_label = ", ".join(f"{f.flat_number}" for _, f, _ in active_links) or "Unassigned"
        flat_ids = [f.id for _, f, _ in active_links]
        open_complaints = 0
        if flat_ids:
            open_complaints = (
                db.session.query(Complaint.id)
                .filter(
                    Complaint.flat_id.in_(flat_ids),
                    Complaint.status.in_(("open", "in_progress", "reopened")),
                )
                .count()
            )
        unread_notices = _unread_notices_count(user.id)
        unread_notifs = (
            db.session.query(Notification.id)
            .filter_by(user_id=user.id, is_read=False)
            .count()
        )
        recent_notifs = (
            db.session.query(Notification)
            .filter_by(user_id=user.id)
            .order_by(Notification.created_at.desc())
            .limit(6)
            .all()
        )
        return jsonify(
            {
                "role": "resident",
                "is_demo": is_demo or user.is_demo,
                "summary_cards": [
                    {
                        "id": "my_flat",
                        "label": "Linked Flat",
                        "value": flat_label,
                        "hint": f"{len(active_links)} active residency link(s)",
                    },
                    {
                        "id": "unread_notices",
                        "label": "Unread Notices",
                        "value": str(unread_notices),
                        "hint": "Community notice board",
                    },
                    {
                        "id": "open_complaints",
                        "label": "Open Complaints",
                        "value": str(open_complaints),
                        "hint": "Active flat tickets",
                    },
                    {
                        "id": "unread_alerts",
                        "label": "Unread Alerts",
                        "value": str(unread_notifs),
                        "hint": "Updates from Management",
                    },
                ],
                "recent_activity": [
                    {
                        "id": str(n.id),
                        "title": n.title,
                        "description": n.body,
                        "created_at": n.created_at.isoformat(),
                    }
                    for n in recent_notifs
                ],
            }
        )

    # Security role — strictly non-financial operational gate summary
    total_blocks = db.session.query(Block.id).count()
    total_flats = db.session.query(Flat.id).count()
    unread_notices = _unread_notices_count(user.id)
    unread_notifs = (
        db.session.query(Notification.id)
        .filter_by(user_id=user.id, is_read=False)
        .count()
    )
    recent_notifs = (
        db.session.query(Notification)
        .filter_by(user_id=user.id)
        .order_by(Notification.created_at.desc())
        .limit(6)
        .all()
    )
    return jsonify(
        {
            "role": "security",
            "is_demo": is_demo,
            "summary_cards": [
                {
                    "id": "blocks",
                    "label": "Campus Blocks",
                    "value": str(total_blocks),
                    "hint": "Active apartment blocks",
                },
                {
                    "id": "flats",
                    "label": "Total Flats",
                    "value": str(total_flats),
                    "hint": "Gate directory reference",
                },
                {
                    "id": "unread_notices",
                    "label": "Unread Notices",
                    "value": str(unread_notices),
                    "hint": "Shift & campus notices",
                },
                {
                    "id": "alerts",
                    "label": "Unread Alerts",
                    "value": str(unread_notifs),
                    "hint": "System & gate updates",
                },
            ],
            "recent_activity": [
                {
                    "id": str(n.id),
                    "title": n.title,
                    "description": n.body,
                    "created_at": n.created_at.isoformat(),
                }
                for n in recent_notifs
            ],
        }
    )
