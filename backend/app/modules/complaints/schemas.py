"""Marshmallow 4 schemas for Complaints (Phase 1B)."""
from __future__ import annotations

from marshmallow import Schema, fields, validate

COMPLAINT_CATEGORIES = (
    "electrical",
    "plumbing",
    "carpentry",
    "housekeeping",
    "elevator",
    "water",
    "parking",
    "security",
    "noise",
    "other",
)
COMPLAINT_PRIORITIES = ("low", "medium", "high", "urgent")
COMPLAINT_STATUSES = ("open", "in_progress", "resolved", "closed", "reopened")


class ComplaintCreateSchema(Schema):
    title = fields.String(required=True, validate=validate.Length(min=3, max=200))
    description = fields.String(required=True, validate=validate.Length(min=10, max=4000))
    category = fields.String(required=True, validate=validate.OneOf(COMPLAINT_CATEGORIES))
    priority = fields.String(load_default="medium", validate=validate.OneOf(COMPLAINT_PRIORITIES))
    flat_id = fields.UUID(load_default=None, allow_none=True)


class ComplaintAssignSchema(Schema):
    staff_id = fields.UUID(required=True)
    note = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=500))


class ComplaintStatusSchema(Schema):
    status = fields.String(required=True, validate=validate.OneOf(COMPLAINT_STATUSES))
    note = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=1000))


class ComplaintCommentSchema(Schema):
    note = fields.String(required=True, validate=validate.Length(min=2, max=1000))
