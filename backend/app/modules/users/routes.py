"""Management-only user administration routes (Security strictly blocked -> 403)."""
from __future__ import annotations

from datetime import date

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from app.core.audit import log_audit
from app.core.authz import require_role
from app.core.pagination import get_pagination_params, paginate_query
from app.core.security import hash_password, utcnow
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import User
from app.modules.auth.service import revoke_all_user_sessions, serialize_user
from app.modules.property.service import link_residency_to_flat
from app.modules.users.schemas import (
    ApproveResidentSchema,
    CreateAdminAccountSchema,
    RejectResidentSchema,
    UpdateUserStatusSchema,
)
from app.services.email import send_email
from app.services.notifications import notify_user

users_bp = Blueprint("users", __name__, url_prefix="/api/v1/users")


@users_bp.get("")
@require_role("management")
def list_users():
    query = db.session.query(User)
    role = request.args.get("role", "").strip()
    if role:
        query = query.filter(User.role == role)
    status = request.args.get("status", "").strip()
    if status:
        query = query.filter(User.status == status)
    search = request.args.get("q", "").strip()
    if search:
        like = f"%{search}%"
        query = query.filter(or_(User.full_name.ilike(like), User.email.ilike(like), User.phone.ilike(like)))

    query = query.order_by(User.created_at.desc())
    page, per_page = get_pagination_params()
    items, meta = paginate_query(query, page, per_page)
    return jsonify(
        {
            "items": [serialize_user(u, include_flats=True) for u in items],
            "meta": meta,
        }
    )


@users_bp.post("")
@require_role("management")
def create_staff_account():
    payload = CreateAdminAccountSchema().load(request.get_json(silent=True) or {})
    email = payload["email"].strip().lower()
    if db.session.query(User.id).filter_by(email=email).first() is not None:
        raise AppError("An account with this email already exists.", "EMAIL_EXISTS", 409)

    user = User(
        email=email,
        password_hash=hash_password(payload["password"]),
        full_name=payload["full_name"].strip(),
        phone=(payload.get("phone") or "").strip() or None,
        role=payload["role"],
        status="active",
        approved_at=utcnow(),
        approved_by=g.current_user.id,
        is_demo=False,
    )
    db.session.add(user)
    db.session.flush()

    log_audit(
        action="staff_account_created",
        entity_type="user",
        entity_id=user.id,
        actor=g.current_user,
        after_state={"email": user.email, "role": user.role, "status": user.status},
    )
    db.session.commit()
    return jsonify({"user": serialize_user(user)}), 201


@users_bp.post("/<raw_id>/approve")
@require_role("management")
def approve_resident(raw_id: str):
    user_id = parse_uuid(raw_id)
    payload = ApproveResidentSchema().load(request.get_json(silent=True) or {})
    user = db.session.get(User, user_id)
    if user is None:
        raise AppError("User not found.", "NOT_FOUND", 404)
    if user.role != "resident" or user.status != "pending":
        raise AppError("Only pending resident registrations can be approved.", "INVALID_STATE", 409)

    user.status = "active"
    user.approved_at = utcnow()
    user.approved_by = g.current_user.id
    user.rejection_reason = None

    linked_flat_msg = ""
    if payload.get("flat_id"):
        residency, flat = link_residency_to_flat(
            flat_id=payload["flat_id"],
            user_id=user.id,
            residency_type=payload["residency_type"],
            move_in_date=payload.get("move_in_date") or date.today(),
            is_billing_contact=payload.get("is_billing_contact", False),
            actor=g.current_user,
            commit=False,
        )
        linked_flat_msg = f" Linked to flat {flat.flat_number} ({residency.residency_type})."

    notify_user(
        user.id,
        "account_approved",
        "Welcome! Your ApartmentConnect account is approved",
        f"Management approved your registration.{linked_flat_msg}",
        "/resident",
    )
    log_audit(
        action="resident_approved",
        entity_type="user",
        entity_id=user.id,
        actor=g.current_user,
        after_state={"status": "active", "linked_flat": bool(payload.get("flat_id"))},
    )
    db.session.commit()

    send_email(
        user.email,
        "ApartmentConnect Account Approved",
        f"Hello {user.full_name},\n\nYour resident account has been approved.{linked_flat_msg}\nYou can now sign in at your portal.",
    )
    return jsonify({"user": serialize_user(user, include_flats=True)})


@users_bp.post("/<raw_id>/reject")
@require_role("management")
def reject_resident(raw_id: str):
    user_id = parse_uuid(raw_id)
    payload = RejectResidentSchema().load(request.get_json(silent=True) or {})
    user = db.session.get(User, user_id)
    if user is None:
        raise AppError("User not found.", "NOT_FOUND", 404)
    if user.role != "resident" or user.status != "pending":
        raise AppError("Only pending resident registrations can be rejected.", "INVALID_STATE", 409)

    user.status = "rejected"
    user.rejection_reason = payload["reason"].strip()
    log_audit(
        action="resident_rejected",
        entity_type="user",
        entity_id=user.id,
        actor=g.current_user,
        after_state={"status": "rejected"},
        reason=user.rejection_reason,
    )
    db.session.commit()

    send_email(
        user.email,
        "ApartmentConnect Registration Update",
        f"Hello {user.full_name},\n\nYour registration could not be approved.\nReason: {user.rejection_reason}",
    )
    return jsonify({"user": serialize_user(user)})


@users_bp.patch("/<raw_id>/status")
@require_role("management")
def update_user_status(raw_id: str):
    user_id = parse_uuid(raw_id)
    payload = UpdateUserStatusSchema().load(request.get_json(silent=True) or {})
    user = db.session.get(User, user_id)
    if user is None:
        raise AppError("User not found.", "NOT_FOUND", 404)
    if user.id == g.current_user.id and payload["status"] != "active":
        raise AppError("You cannot deactivate your own active Management account.", "SELF_LOCKOUT", 409)

    before_status = user.status
    user.status = payload["status"]
    if user.status != "active":
        revoke_all_user_sessions(user.id)

    log_audit(
        action="user_status_changed",
        entity_type="user",
        entity_id=user.id,
        actor=g.current_user,
        before_state={"status": before_status},
        after_state={"status": user.status},
        reason=payload.get("reason"),
    )
    db.session.commit()
    return jsonify({"user": serialize_user(user, include_flats=True)})
