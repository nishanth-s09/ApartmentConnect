"""Notices REST routes under /api/v1/notices with strict role enforcement."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from app.core.audit import log_audit
from app.core.authz import require_auth, require_management
from app.core.security import utcnow
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import User
from app.modules.notices.models import Notice, NoticeRead
from app.modules.notices.schemas import NoticeCreateSchema, NoticeUpdateSchema
from app.services.notifications import notify_role

notices_bp = Blueprint("notices", __name__, url_prefix="/api/v1/notices")


def _serialize_notice(notice: Notice, is_read: bool, author_name: str | None = None, read_count: int | None = None) -> dict:
    now = utcnow()
    expires = notice.expires_at
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=now.tzinfo)
    is_expired = bool(expires is not None and expires <= now)
    data = {
        "id": str(notice.id),
        "title": notice.title,
        "body": notice.body,
        "category": notice.category,
        "priority": notice.priority,
        "is_pinned": notice.is_pinned,
        "is_active": notice.is_active,
        "is_expired": is_expired,
        "is_read": is_read,
        "expires_at": notice.expires_at.isoformat() if notice.expires_at else None,
        "author_name": author_name or "Management",
        "is_demo": notice.is_demo,
        "created_at": notice.created_at.isoformat(),
        "updated_at": notice.updated_at.isoformat() if notice.updated_at else notice.created_at.isoformat(),
    }
    if read_count is not None:
        data["read_count"] = read_count
    return data


@notices_bp.get("")
@require_auth
def list_notices():
    now = utcnow()
    is_mgmt = g.current_user.role == "management"
    include_expired = is_mgmt and request.args.get("include_expired", "").lower() == "true"

    query = db.session.query(Notice, User.full_name).outerjoin(User, User.id == Notice.created_by)
    if not include_expired:
        query = query.filter(
            Notice.is_active.is_(True),
            or_(Notice.expires_at.is_(None), Notice.expires_at > now),
        )

    category = request.args.get("category", "").strip().lower()
    if category:
        query = query.filter(Notice.category == category)

    priority = request.args.get("priority", "").strip().lower()
    if priority:
        query = query.filter(Notice.priority == priority)

    search = request.args.get("q", "").strip()
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Notice.title.ilike(like), Notice.body.ilike(like)))

    rows = query.order_by(Notice.is_pinned.desc(), Notice.created_at.desc()).all()

    read_ids = {
        nid
        for (nid,) in db.session.query(NoticeRead.notice_id)
        .filter_by(user_id=g.current_user.id)
        .all()
    }

    read_counts: dict = {}
    if is_mgmt and rows:
        notice_ids = [n.id for n, _ in rows]
        for nid in notice_ids:
            read_counts[nid] = (
                db.session.query(NoticeRead.user_id).filter_by(notice_id=nid).count()
            )

    return jsonify(
        {
            "items": [
                _serialize_notice(
                    n,
                    is_read=n.id in read_ids,
                    author_name=author,
                    read_count=read_counts.get(n.id) if is_mgmt else None,
                )
                for n, author in rows
            ]
        }
    )


@notices_bp.post("")
@require_management
def create_notice():
    payload = NoticeCreateSchema().load(request.get_json(silent=True) or {})
    notice = Notice(
        title=payload["title"].strip(),
        body=payload["body"].strip(),
        category=payload["category"],
        priority=payload["priority"],
        is_pinned=payload["is_pinned"],
        expires_at=payload.get("expires_at"),
        is_active=True,
        created_by=g.current_user.id,
        is_demo=False,
    )
    db.session.add(notice)
    db.session.flush()

    notify_role(
        "resident",
        "notice_posted",
        f"New notice: {notice.title}",
        f"{notice.category.title()} ({notice.priority})",
        "/resident/notices",
    )
    notify_role(
        "security",
        "notice_posted",
        f"New notice: {notice.title}",
        f"{notice.category.title()} ({notice.priority})",
        "/security/notices",
    )
    log_audit(
        action="notice_created",
        entity_type="notice",
        entity_id=notice.id,
        actor=g.current_user,
        after_state={"title": notice.title, "category": notice.category, "priority": notice.priority, "is_pinned": notice.is_pinned},
    )
    db.session.commit()
    return jsonify({"notice": _serialize_notice(notice, is_read=False, author_name=g.current_user.full_name, read_count=0)}), 201


@notices_bp.patch("/<raw_id>")
@require_management
def update_notice(raw_id: str):
    notice_id = parse_uuid(raw_id)
    notice = db.session.get(Notice, notice_id)
    if notice is None:
        raise AppError("Notice not found.", "NOT_FOUND", 404)

    payload = NoticeUpdateSchema().load(request.get_json(silent=True) or {})
    before = {
        "title": notice.title,
        "category": notice.category,
        "priority": notice.priority,
        "is_pinned": notice.is_pinned,
        "is_active": notice.is_active,
    }
    for key, value in payload.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(notice, key, value)

    log_audit(
        action="notice_updated",
        entity_type="notice",
        entity_id=notice.id,
        actor=g.current_user,
        before_state=before,
        after_state={"title": notice.title, "category": notice.category, "priority": notice.priority, "is_pinned": notice.is_pinned, "is_active": notice.is_active},
    )
    db.session.commit()

    rc = db.session.query(NoticeRead.user_id).filter_by(notice_id=notice.id).count()
    return jsonify({"notice": _serialize_notice(notice, is_read=True, read_count=rc)})


@notices_bp.delete("/<raw_id>")
@require_management
def archive_notice(raw_id: str):
    notice_id = parse_uuid(raw_id)
    notice = db.session.get(Notice, notice_id)
    if notice is None:
        raise AppError("Notice not found.", "NOT_FOUND", 404)

    notice.is_active = False
    log_audit(
        action="notice_archived",
        entity_type="notice",
        entity_id=notice.id,
        actor=g.current_user,
        after_state={"is_active": False},
    )
    db.session.commit()
    return jsonify({"message": "Notice archived."})


@notices_bp.post("/<raw_id>/read")
@require_auth
def mark_notice_read(raw_id: str):
    notice_id = parse_uuid(raw_id)
    notice = db.session.get(Notice, notice_id)
    if notice is None:
        raise AppError("Notice not found.", "NOT_FOUND", 404)

    existing = db.session.query(NoticeRead).filter_by(
        notice_id=notice.id, user_id=g.current_user.id
    ).first()
    if existing is None:
        db.session.add(NoticeRead(notice_id=notice.id, user_id=g.current_user.id))
        db.session.commit()
    return jsonify({"notice_id": str(notice.id), "is_read": True})
