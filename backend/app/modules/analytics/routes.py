"""Live DB-derived overview KPIs and recent activity (max 4 KPI cards per role)."""
from __future__ import annotations

from flask import Blueprint, g, jsonify

from app.core.authz import require_auth
from app.extensions import db
from app.modules.audit.models import AuditLog, LoginHistory
from app.modules.auth.models import User
from app.modules.contact.models import ContactInquiry
from app.modules.notifications.models import Notification
from app.modules.property.models import Block, Flat, FlatResidency, SocietySettings

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/v1/analytics")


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
        active_residents = (
            db.session.query(FlatResidency.user_id)
            .filter(FlatResidency.is_active.is_(True))
            .distinct()
            .count()
        )
        pending_approvals = (
            db.session.query(User.id)
            .filter_by(role="resident", status="pending")
            .count()
        )
        total_blocks = db.session.query(Block.id).count()
        suspicious_logins = (
            db.session.query(LoginHistory.id)
            .filter_by(is_suspicious=True)
            .count()
        )
        open_inquiries = (
            db.session.query(ContactInquiry.id)
            .filter_by(status="new")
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
                        "id": "active_residents",
                        "label": "Active Residents",
                        "value": str(active_residents),
                        "hint": "Calculated from active flat links",
                    },
                    {
                        "id": "pending_approvals",
                        "label": "Pending Approvals",
                        "value": str(pending_approvals),
                        "hint": "Residents awaiting review",
                    },
                    {
                        "id": "security_alerts",
                        "label": "Suspicious Logins",
                        "value": str(suspicious_logins),
                        "hint": f"{open_inquiries} new contact inquiries",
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
        unread_notifs = (
            db.session.query(Notification.id)
            .filter_by(user_id=user.id, is_read=False)
            .count()
        )
        co_residents = 0
        billing_role = "—"
        if active_links:
            flat_ids = [f.id for _, f, _ in active_links]
            co_residents = (
                db.session.query(FlatResidency.user_id)
                .filter(FlatResidency.flat_id.in_(flat_ids), FlatResidency.is_active.is_(True))
                .distinct()
                .count()
            )
            billing_role = "Primary" if any(r.is_billing_contact for r, _, _ in active_links) else "Member"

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
                        "id": "household",
                        "label": "Household Members",
                        "value": str(co_residents),
                        "hint": "Active residents in your flat",
                    },
                    {
                        "id": "billing_contact",
                        "label": "Billing Contact",
                        "value": billing_role,
                        "hint": "Maintenance billing starts in Phase 1C",
                    },
                    {
                        "id": "unread_alerts",
                        "label": "Unread Notifications",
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
    unread_notifs = (
        db.session.query(Notification.id)
        .filter_by(user_id=user.id, is_read=False)
        .count()
    )
    recent_logins = (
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
                    "id": "gate_ops",
                    "label": "Visitors & Parcels",
                    "value": "Phase 5",
                    "hint": "Live gate logs coming in Phase 5",
                },
                {
                    "id": "alerts",
                    "label": "Unread Alerts",
                    "value": str(unread_notifs),
                    "hint": "Shift & system updates",
                },
            ],
            "recent_activity": [
                {
                    "id": str(n.id),
                    "title": n.title,
                    "description": n.body,
                    "created_at": n.created_at.isoformat(),
                }
                for n in recent_logins
            ],
        }
    )
