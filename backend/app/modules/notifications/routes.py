"""In-app notifications endpoints (strictly scoped to current_user)."""
from __future__ import annotations

from flask import Blueprint, g, jsonify

from app.core.authz import require_auth
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.notifications.models import Notification

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/v1/notifications")


@notifications_bp.get("")
@require_auth
def list_notifications():
    items = (
        db.session.query(Notification)
        .filter_by(user_id=g.current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = (
        db.session.query(Notification.id)
        .filter_by(user_id=g.current_user.id, is_read=False)
        .count()
    )
    return jsonify(
        {
            "unread_count": unread_count,
            "items": [
                {
                    "id": str(n.id),
                    "type": n.type,
                    "title": n.title,
                    "body": n.body,
                    "link_url": n.link_url,
                    "is_read": n.is_read,
                    "created_at": n.created_at.isoformat(),
                }
                for n in items
            ],
        }
    )


@notifications_bp.patch("/<raw_id>/read")
@require_auth
def mark_read(raw_id: str):
    notif_id = parse_uuid(raw_id)
    item = db.session.get(Notification, notif_id)
    if item is None or item.user_id != g.current_user.id:
        raise AppError("Notification not found.", "NOT_FOUND", 404)
    item.is_read = True
    db.session.commit()
    return jsonify({"id": str(item.id), "is_read": True})


@notifications_bp.post("/read-all")
@require_auth
def mark_all_read():
    db.session.query(Notification).filter_by(
        user_id=g.current_user.id, is_read=False
    ).update({"is_read": True}, synchronize_session=False)
    db.session.commit()
    return jsonify({"message": "All notifications marked as read."})
