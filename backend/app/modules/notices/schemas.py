"""Marshmallow 4 schemas for Notices (Phase 1B)."""
from __future__ import annotations

from marshmallow import Schema, fields, validate

NOTICE_CATEGORIES = ("general", "maintenance", "security", "event", "billing", "emergency")
NOTICE_PRIORITIES = ("low", "normal", "high", "urgent")


class NoticeCreateSchema(Schema):
    title = fields.String(required=True, validate=validate.Length(min=3, max=200))
    body = fields.String(required=True, validate=validate.Length(min=5, max=5000))
    category = fields.String(load_default="general", validate=validate.OneOf(NOTICE_CATEGORIES))
    priority = fields.String(load_default="normal", validate=validate.OneOf(NOTICE_PRIORITIES))
    is_pinned = fields.Boolean(load_default=False)
    expires_at = fields.DateTime(load_default=None, allow_none=True)


class NoticeUpdateSchema(Schema):
    title = fields.String(validate=validate.Length(min=3, max=200))
    body = fields.String(validate=validate.Length(min=5, max=5000))
    category = fields.String(validate=validate.OneOf(NOTICE_CATEGORIES))
    priority = fields.String(validate=validate.OneOf(NOTICE_PRIORITIES))
    is_pinned = fields.Boolean()
    is_active = fields.Boolean()
    expires_at = fields.DateTime(allow_none=True)
