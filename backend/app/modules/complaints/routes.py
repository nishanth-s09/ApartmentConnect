"""Complaints REST routes under /api/v1/complaints (strict ownership & role checks)."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from app.core.audit import log_audit
from app.core.authz import require_management, require_role, user_has_active_flat
from app.core.security import utcnow
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.complaints.models import Complaint
from app.modules.complaints.schemas import (
    ComplaintAssignSchema,
    ComplaintCommentSchema,
    ComplaintCreateSchema,
    ComplaintStatusSchema,
)
from app.modules.complaints.service import (
    compute_sla_due_at,
    record_history,
    serialize_complaint,
    validate_status_transition,
)
from app.modules.files.models import PrivateFile
from app.modules.property.models import Flat, FlatResidency
from app.modules.staff.models import Staff
from app.services.notifications import notify_role, notify_user
from app.services.storage import validate_and_store_image

complaints_bp = Blueprint("complaints", __name__, url_prefix="/api/v1/complaints")


def _active_flat_ids_for_user(user_id):
    return [
        fid
        for (fid,) in db.session.query(FlatResidency.flat_id)
        .filter_by(user_id=user_id, is_active=True)
        .all()
    ]


def _get_accessible_complaint(raw_id: str) -> Complaint:
    cid = parse_uuid(raw_id)
    complaint = db.session.get(Complaint, cid)
    if complaint is None:
        raise AppError("Complaint not found.", "NOT_FOUND", 404)
    if g.current_user.role == "management":
        return complaint
    if g.current_user.role == "resident" and user_has_active_flat(g.current_user.id, complaint.flat_id):
        return complaint
    raise AppError("You do not have permission to view this complaint.", "FORBIDDEN", 403)


@complaints_bp.get("/staff-options")
@require_management
def list_assignable_staff():
    staff_rows = (
        db.session.query(Staff)
        .filter_by(status="active")
        .order_by(Staff.full_name.asc())
        .all()
    )
    return jsonify(
        {
            "items": [
                {
                    "id": str(s.id),
                    "full_name": s.full_name,
                    "staff_type": s.staff_type,
                    "employment_type": s.employment_type,
                }
                for s in staff_rows
            ]
        }
    )


@complaints_bp.get("")
@require_role("management", "resident")
def list_complaints():
    query = db.session.query(Complaint)
    if g.current_user.role == "resident":
        flat_ids = _active_flat_ids_for_user(g.current_user.id)
        if not flat_ids:
            return jsonify({"items": []})
        query = query.filter(Complaint.flat_id.in_(flat_ids))

    status = request.args.get("status", "").strip().lower()
    if status:
        query = query.filter(Complaint.status == status)
    priority = request.args.get("priority", "").strip().lower()
    if priority:
        query = query.filter(Complaint.priority == priority)
    category = request.args.get("category", "").strip().lower()
    if category:
        query = query.filter(Complaint.category == category)
    if request.args.get("escalated", "").lower() == "true":
        query = query.filter(Complaint.is_escalated.is_(True))
    search = request.args.get("q", "").strip()
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Complaint.title.ilike(like), Complaint.description.ilike(like)))

    items = query.order_by(Complaint.is_escalated.desc(), Complaint.created_at.desc()).all()
    return jsonify({"items": [serialize_complaint(c, include_details=False) for c in items]})


@complaints_bp.post("")
@require_role("resident")
def create_complaint():
    # Support both JSON and multipart/form-data (for optional photo attachment)
    photo_file = None
    if request.content_type and "multipart/form-data" in request.content_type:
        raw_data = {
            "title": request.form.get("title", ""),
            "description": request.form.get("description", ""),
            "category": request.form.get("category", ""),
            "priority": request.form.get("priority", "medium"),
        }
        if request.form.get("flat_id"):
            raw_data["flat_id"] = request.form.get("flat_id")
        photo_file = request.files.get("photo")
    else:
        raw_data = request.get_json(silent=True) or {}

    payload = ComplaintCreateSchema().load(raw_data)

    flat_ids = _active_flat_ids_for_user(g.current_user.id)
    if not flat_ids:
        raise AppError(
            "You must be linked to an active flat before raising a complaint.",
            "NO_ACTIVE_FLAT",
            400,
        )

    target_flat_id = payload.get("flat_id") or flat_ids[0]
    if target_flat_id not in flat_ids:
        raise AppError("You can only raise complaints for your own active flat.", "FORBIDDEN", 403)

    flat = db.session.get(Flat, target_flat_id)
    now = utcnow()
    complaint = Complaint(
        flat_id=target_flat_id,
        created_by=g.current_user.id,
        title=payload["title"].strip(),
        description=payload["description"].strip(),
        category=payload["category"],
        priority=payload["priority"],
        status="open",
        is_escalated=False,
        sla_due_at=compute_sla_due_at(payload["priority"], now),
        is_demo=False,
    )
    db.session.add(complaint)
    db.session.flush()

    record_history(
        complaint_id=complaint.id,
        event_type="created",
        actor_id=g.current_user.id,
        to_value="open",
        note=f"Submitted for flat {flat.flat_number if flat else ''} ({complaint.category}, {complaint.priority}).",
    )

    if photo_file and photo_file.filename:
        meta = validate_and_store_image(photo_file.stream, photo_file.filename, "complaints")
        db.session.add(
            PrivateFile(
                storage_key=str(meta["storage_key"]),
                original_name=str(meta["original_name"]),
                mime_type=str(meta["mime_type"]),
                size_bytes=int(meta["size_bytes"]),
                entity_type="complaint",
                entity_id=complaint.id,
                uploaded_by=g.current_user.id,
            )
        )
        record_history(
            complaint_id=complaint.id,
            event_type="photo_added",
            actor_id=g.current_user.id,
            note=f"Attached photo: {meta['original_name']}",
        )

    notify_role(
        "management",
        "complaint_created",
        f"New complaint: {complaint.title}",
        f"Flat {flat.flat_number if flat else ''} · {complaint.category.title()} ({complaint.priority})",
        "/management/complaints",
    )
    log_audit(
        action="complaint_created",
        entity_type="complaint",
        entity_id=complaint.id,
        actor=g.current_user,
        after_state={"title": complaint.title, "category": complaint.category, "priority": complaint.priority},
    )
    db.session.commit()
    return jsonify({"complaint": serialize_complaint(complaint, include_details=True)}), 201


@complaints_bp.get("/<raw_id>")
@require_role("management", "resident")
def get_complaint(raw_id: str):
    complaint = _get_accessible_complaint(raw_id)
    return jsonify({"complaint": serialize_complaint(complaint, include_details=True)})


@complaints_bp.patch("/<raw_id>/assign")
@require_management
def assign_complaint(raw_id: str):
    complaint = _get_accessible_complaint(raw_id)
    payload = ComplaintAssignSchema().load(request.get_json(silent=True) or {})

    staff = db.session.get(Staff, payload["staff_id"])
    if staff is None or staff.status != "active":
        raise AppError("Selected staff member is not active or not found.", "NOT_FOUND", 404)

    prev_staff = db.session.get(Staff, complaint.assigned_staff_id) if complaint.assigned_staff_id else None
    complaint.assigned_staff_id = staff.id
    if complaint.status in ("open", "reopened"):
        old_status = complaint.status
        complaint.status = "in_progress"
        record_history(
            complaint_id=complaint.id,
            event_type="status_change",
            actor_id=g.current_user.id,
            from_value=old_status,
            to_value="in_progress",
            note="Automatically moved to In progress upon staff assignment.",
        )

    record_history(
        complaint_id=complaint.id,
        event_type="assigned",
        actor_id=g.current_user.id,
        from_value=prev_staff.full_name if prev_staff else None,
        to_value=staff.full_name,
        note=(payload.get("note") or f"Assigned to {staff.full_name} ({staff.staff_type}).").strip(),
    )

    notify_user(
        complaint.created_by,
        "complaint_assigned",
        f"Complaint assigned: {complaint.title}",
        f"Assigned to {staff.full_name} ({staff.staff_type}). Status: {complaint.status.replace('_', ' ')}.",
        "/resident/complaints",
    )
    log_audit(
        action="complaint_assigned",
        entity_type="complaint",
        entity_id=complaint.id,
        actor=g.current_user,
        after_state={"assigned_staff": staff.full_name, "status": complaint.status},
    )
    db.session.commit()
    return jsonify({"complaint": serialize_complaint(complaint, include_details=True)})


@complaints_bp.patch("/<raw_id>/status")
@require_role("management", "resident")
def update_complaint_status(raw_id: str):
    complaint = _get_accessible_complaint(raw_id)
    payload = ComplaintStatusSchema().load(request.get_json(silent=True) or {})
    next_status = payload["status"]

    validate_status_transition(complaint.status, next_status, g.current_user.role)
    old_status = complaint.status
    complaint.status = next_status
    if next_status == "resolved":
        complaint.resolved_at = utcnow()
        complaint.is_escalated = False
    elif next_status == "reopened":
        complaint.resolved_at = None
        complaint.sla_due_at = compute_sla_due_at(complaint.priority)

    record_history(
        complaint_id=complaint.id,
        event_type="status_change",
        actor_id=g.current_user.id,
        from_value=old_status,
        to_value=next_status,
        note=(payload.get("note") or "").strip() or None,
    )

    if g.current_user.role == "management":
        notify_user(
            complaint.created_by,
            "complaint_status",
            f"Complaint {next_status.replace('_', ' ')}: {complaint.title}",
            payload.get("note") or f"Status updated from {old_status.replace('_', ' ')} to {next_status.replace('_', ' ')}.",
            "/resident/complaints",
        )
    else:
        notify_role(
            "management",
            "complaint_status",
            f"Resident {next_status.replace('_', ' ')}: {complaint.title}",
            payload.get("note") or f"Status changed to {next_status.replace('_', ' ')}.",
            "/management/complaints",
        )

    log_audit(
        action="complaint_status_changed",
        entity_type="complaint",
        entity_id=complaint.id,
        actor=g.current_user,
        before_state={"status": old_status},
        after_state={"status": next_status},
        reason=payload.get("note"),
    )
    db.session.commit()
    return jsonify({"complaint": serialize_complaint(complaint, include_details=True)})


@complaints_bp.post("/<raw_id>/comments")
@require_role("management", "resident")
def add_complaint_comment(raw_id: str):
    complaint = _get_accessible_complaint(raw_id)
    payload = ComplaintCommentSchema().load(request.get_json(silent=True) or {})
    record_history(
        complaint_id=complaint.id,
        event_type="comment",
        actor_id=g.current_user.id,
        note=payload["note"].strip(),
    )
    if g.current_user.role == "management":
        notify_user(
            complaint.created_by,
            "complaint_comment",
            f"New comment on: {complaint.title}",
            payload["note"].strip()[:160],
            "/resident/complaints",
        )
    else:
        notify_role(
            "management",
            "complaint_comment",
            f"Resident comment on: {complaint.title}",
            payload["note"].strip()[:160],
            "/management/complaints",
        )
    db.session.commit()
    return jsonify({"complaint": serialize_complaint(complaint, include_details=True)}), 201


@complaints_bp.post("/<raw_id>/photos")
@require_role("management", "resident")
def add_complaint_photo(raw_id: str):
    complaint = _get_accessible_complaint(raw_id)
    photo_file = request.files.get("photo")
    if not photo_file or not photo_file.filename:
        raise AppError("Please attach an image file under the 'photo' field.", "MISSING_FILE", 400)

    meta = validate_and_store_image(photo_file.stream, photo_file.filename, "complaints")
    db.session.add(
        PrivateFile(
            storage_key=str(meta["storage_key"]),
            original_name=str(meta["original_name"]),
            mime_type=str(meta["mime_type"]),
            size_bytes=int(meta["size_bytes"]),
            entity_type="complaint",
            entity_id=complaint.id,
            uploaded_by=g.current_user.id,
        )
    )
    record_history(
        complaint_id=complaint.id,
        event_type="photo_added",
        actor_id=g.current_user.id,
        note=f"Attached photo: {meta['original_name']}",
    )
    db.session.commit()
    return jsonify({"complaint": serialize_complaint(complaint, include_details=True)}), 201
