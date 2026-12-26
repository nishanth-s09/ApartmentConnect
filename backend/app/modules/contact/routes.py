"""Public contact form & Management inquiry inbox."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request
from marshmallow import Schema, fields, validate

from app.core.audit import log_audit
from app.core.authz import require_role
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db, limiter
from app.modules.contact.models import ContactInquiry
from app.services.notifications import notify_role

contact_bp = Blueprint("contact", __name__, url_prefix="/api/v1")


class ContactSubmitSchema(Schema):
    name = fields.Str(required=True, validate=validate.Length(min=2, max=120))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    subject = fields.Str(required=True, validate=validate.Length(min=3, max=180))
    message = fields.Str(required=True, validate=validate.Length(min=10, max=2000))


class ContactStatusSchema(Schema):
    status = fields.Str(required=True, validate=validate.OneOf(["new", "read", "resolved"]))


@contact_bp.post("/public/contact")
@limiter.limit("10 per hour")
def submit_contact():
    payload = ContactSubmitSchema().load(request.get_json(silent=True) or {})
    inquiry = ContactInquiry(
        name=payload["name"].strip(),
        email=payload["email"].strip().lower(),
        subject=payload["subject"].strip(),
        message=payload["message"].strip(),
        status="new",
    )
    db.session.add(inquiry)
    db.session.flush()
    notify_role(
        "management",
        "contact_inquiry",
        "New homepage contact inquiry",
        f"{inquiry.name}: {inquiry.subject}",
        "/management/settings",
    )
    db.session.commit()
    return (
        jsonify(
            {
                "message": "Thank you for reaching out. Your inquiry has been received.",
                "id": str(inquiry.id),
            }
        ),
        201,
    )


@contact_bp.get("/contact-inquiries")
@require_role("management")
def list_inquiries():
    items = (
        db.session.query(ContactInquiry)
        .order_by(ContactInquiry.created_at.desc())
        .limit(100)
        .all()
    )
    return jsonify(
        {
            "items": [
                {
                    "id": str(i.id),
                    "name": i.name,
                    "email": i.email,
                    "subject": i.subject,
                    "message": i.message,
                    "status": i.status,
                    "created_at": i.created_at.isoformat(),
                }
                for i in items
            ]
        }
    )


@contact_bp.patch("/contact-inquiries/<raw_id>")
@require_role("management")
def update_inquiry_status(raw_id: str):
    inq_id = parse_uuid(raw_id)
    payload = ContactStatusSchema().load(request.get_json(silent=True) or {})
    inquiry = db.session.get(ContactInquiry, inq_id)
    if inquiry is None:
        raise AppError("Inquiry not found.", "NOT_FOUND", 404)
    inquiry.status = payload["status"]
    log_audit(
        "contact_inquiry_status_updated",
        "contact_inquiry",
        inquiry.id,
        actor=g.current_user,
        after_state={"status": inquiry.status},
    )
    db.session.commit()
    return jsonify({"id": str(inquiry.id), "status": inquiry.status})
