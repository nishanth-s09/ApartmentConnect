"""Complaints service: SLA calculation, state machine, history, and escalation sweep."""
from __future__ import annotations

from datetime import timedelta

from app.core.security import utcnow
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import User
from app.modules.complaints.models import Complaint, ComplaintHistory
from app.modules.files.models import PrivateFile
from app.modules.property.models import Flat
from app.modules.property.service import get_or_create_settings
from app.modules.staff.models import Staff
from app.services.notifications import notify_role, notify_user

ALLOWED_TRANSITIONS_MGMT: dict[str, set[str]] = {
    "open": {"in_progress", "resolved", "closed"},
    "reopened": {"in_progress", "resolved", "closed"},
    "in_progress": {"resolved", "closed"},
    "resolved": {"closed", "reopened", "in_progress"},
    "closed": {"reopened"},
}

ALLOWED_TRANSITIONS_RESIDENT: dict[str, set[str]] = {
    "resolved": {"closed", "reopened"},
    "closed": {"reopened"},
}


def compute_sla_due_at(priority: str, base_time=None):
    settings = get_or_create_settings()
    hours_map = {
        "low": settings.escalation_low_hours,
        "medium": settings.escalation_medium_hours,
        "high": settings.escalation_high_hours,
        "urgent": settings.escalation_urgent_hours,
    }
    now = base_time or utcnow()
    return now + timedelta(hours=int(hours_map.get(priority, settings.escalation_medium_hours)))


def record_history(
    complaint_id,
    event_type: str,
    actor_id=None,
    from_value: str | None = None,
    to_value: str | None = None,
    note: str | None = None,
) -> ComplaintHistory:
    item = ComplaintHistory(
        complaint_id=complaint_id,
        actor_id=actor_id,
        event_type=event_type,
        from_value=from_value,
        to_value=to_value,
        note=note,
    )
    db.session.add(item)
    return item


def serialize_complaint(complaint: Complaint, include_details: bool = False) -> dict:
    flat = db.session.get(Flat, complaint.flat_id)
    creator = db.session.get(User, complaint.created_by)
    staff = db.session.get(Staff, complaint.assigned_staff_id) if complaint.assigned_staff_id else None

    photos = (
        db.session.query(PrivateFile)
        .filter_by(entity_type="complaint", entity_id=complaint.id)
        .order_by(PrivateFile.created_at.asc())
        .all()
    )

    data = {
        "id": str(complaint.id),
        "flat_id": str(complaint.flat_id),
        "flat_number": flat.flat_number if flat else "",
        "created_by": str(complaint.created_by),
        "created_by_name": creator.full_name if creator else "Resident",
        "assigned_staff_id": str(staff.id) if staff else None,
        "assigned_staff_name": staff.full_name if staff else None,
        "assigned_staff_type": staff.staff_type if staff else None,
        "title": complaint.title,
        "description": complaint.description,
        "category": complaint.category,
        "priority": complaint.priority,
        "status": complaint.status,
        "is_escalated": complaint.is_escalated,
        "escalated_at": complaint.escalated_at.isoformat() if complaint.escalated_at else None,
        "sla_due_at": complaint.sla_due_at.isoformat() if complaint.sla_due_at else None,
        "resolved_at": complaint.resolved_at.isoformat() if complaint.resolved_at else None,
        "photos": [
            {
                "id": str(p.id),
                "original_name": p.original_name,
                "mime_type": p.mime_type,
                "url": f"/api/v1/files/{p.id}",
            }
            for p in photos
        ],
        "is_demo": complaint.is_demo,
        "created_at": complaint.created_at.isoformat(),
        "updated_at": complaint.updated_at.isoformat() if complaint.updated_at else complaint.created_at.isoformat(),
    }

    if include_details:
        hist_rows = (
            db.session.query(ComplaintHistory, User.full_name, User.role)
            .outerjoin(User, User.id == ComplaintHistory.actor_id)
            .filter(ComplaintHistory.complaint_id == complaint.id)
            .order_by(ComplaintHistory.created_at.asc())
            .all()
        )
        data["history"] = [
            {
                "id": str(h.id),
                "actor_name": name or "System",
                "actor_role": role or "system",
                "event_type": h.event_type,
                "from_value": h.from_value,
                "to_value": h.to_value,
                "note": h.note,
                "created_at": h.created_at.isoformat(),
            }
            for h, name, role in hist_rows
        ]
    return data


def validate_status_transition(current_status: str, next_status: str, actor_role: str) -> None:
    if current_status == next_status:
        raise AppError(f"Complaint is already {current_status.replace('_', ' ')}.", "INVALID_STATE", 409)
    allowed = (
        ALLOWED_TRANSITIONS_MGMT.get(current_status, set())
        if actor_role == "management"
        else ALLOWED_TRANSITIONS_RESIDENT.get(current_status, set())
    )
    if next_status not in allowed:
        raise AppError(
            f"Cannot transition complaint from '{current_status}' to '{next_status}' as {actor_role}.",
            "INVALID_TRANSITION",
            409,
        )


def escalate_overdue_complaints() -> int:
    """Flag overdue open/reopened/in_progress complaints and notify Management."""
    now = utcnow()
    overdue = (
        db.session.query(Complaint)
        .filter(
            Complaint.status.in_(("open", "in_progress", "reopened")),
            Complaint.is_escalated.is_(False),
            Complaint.sla_due_at <= now,
        )
        .all()
    )
    for c in overdue:
        c.is_escalated = True
        c.escalated_at = now
        flat = db.session.get(Flat, c.flat_id)
        flat_label = flat.flat_number if flat else "Unknown flat"
        record_history(
            complaint_id=c.id,
            event_type="escalated",
            actor_id=None,
            from_value=c.status,
            to_value="escalated",
            note=f"Automatically escalated after SLA deadline ({c.priority} priority).",
        )
        notify_role(
            "management",
            "complaint_escalated",
            f"Escalated complaint: {c.title}",
            f"Flat {flat_label} · {c.priority.title()} priority exceeded SLA time limit.",
            "/management/complaints",
        )
    if overdue:
        db.session.commit()
    return len(overdue)
