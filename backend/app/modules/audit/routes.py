"""Audit log & login history endpoints (Management ONLY)."""
from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.core.authz import require_role
from app.core.pagination import get_pagination_params, paginate_query
from app.extensions import db
from app.modules.audit.models import AuditLog, LoginHistory
from app.modules.auth.models import User

audit_bp = Blueprint("audit", __name__, url_prefix="/api/v1")


@audit_bp.get("/audit-logs")
@require_role("management")
def list_audit_logs():
    query = db.session.query(AuditLog, User.full_name, User.email).outerjoin(
        User, User.id == AuditLog.actor_id
    )
    action = request.args.get("action", "").strip()
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    entity_type = request.args.get("entity_type", "").strip()
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)

    query = query.order_by(AuditLog.created_at.desc())
    page, per_page = get_pagination_params()
    rows, meta = paginate_query(query, page, per_page)
    return jsonify(
        {
            "items": [
                {
                    "id": str(log.id),
                    "actor_id": str(log.actor_id) if log.actor_id else None,
                    "actor_name": name or "System",
                    "actor_email": email,
                    "actor_role": log.actor_role,
                    "action": log.action,
                    "entity_type": log.entity_type,
                    "entity_id": str(log.entity_id) if log.entity_id else None,
                    "before_state": log.before_state,
                    "after_state": log.after_state,
                    "reason": log.reason,
                    "ip_address": log.ip_address,
                    "created_at": log.created_at.isoformat(),
                }
                for log, name, email in rows
            ],
            "meta": meta,
        }
    )


@audit_bp.get("/login-history")
@require_role("management")
def list_login_history():
    query = db.session.query(LoginHistory, User.full_name, User.role).outerjoin(
        User, User.id == LoginHistory.user_id
    )
    if request.args.get("suspicious_only", "").lower() == "true":
        query = query.filter(LoginHistory.is_suspicious.is_(True))
    email = request.args.get("q", "").strip()
    if email:
        query = query.filter(LoginHistory.email_attempted.ilike(f"%{email}%"))

    query = query.order_by(LoginHistory.created_at.desc())
    page, per_page = get_pagination_params()
    rows, meta = paginate_query(query, page, per_page)
    return jsonify(
        {
            "items": [
                {
                    "id": str(entry.id),
                    "user_id": str(entry.user_id) if entry.user_id else None,
                    "user_name": full_name,
                    "user_role": role,
                    "email_attempted": entry.email_attempted,
                    "success": entry.success,
                    "failure_reason": entry.failure_reason,
                    "ip_address": entry.ip_address,
                    "user_agent": entry.user_agent,
                    "is_suspicious": entry.is_suspicious,
                    "suspicious_reason": entry.suspicious_reason,
                    "created_at": entry.created_at.isoformat(),
                }
                for entry, full_name, role in rows
            ],
            "meta": meta,
        }
    )
