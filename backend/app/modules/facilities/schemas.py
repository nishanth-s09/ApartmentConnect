"""Marshmallow 4 schemas for Facilities & Facility Bookings (Phase 1C)."""
from __future__ import annotations

from marshmallow import Schema, fields, validate


class FacilityCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=2, max=120))
    description = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=1000))
    max_capacity = fields.Int(load_default=1, validate=validate.Range(min=1, max=500))
    slot_duration_minutes = fields.Int(load_default=60, validate=validate.Range(min=15, max=480))
    open_time = fields.Time(required=True)
    close_time = fields.Time(required=True)
    requires_approval = fields.Bool(load_default=False)


class FacilityUpdateSchema(Schema):
    name = fields.String(validate=validate.Length(min=2, max=120))
    description = fields.String(allow_none=True, validate=validate.Length(max=1000))
    max_capacity = fields.Int(validate=validate.Range(min=1, max=500))
    slot_duration_minutes = fields.Int(validate=validate.Range(min=15, max=480))
    open_time = fields.Time()
    close_time = fields.Time()
    requires_approval = fields.Bool()
    is_active = fields.Bool()


class BookingCreateSchema(Schema):
    facility_id = fields.UUID(required=True)
    flat_id = fields.UUID(load_default=None, allow_none=True)
    booking_date = fields.Date(required=True)
    start_time = fields.Time(required=True)
    end_time = fields.Time(required=True)
    guest_count = fields.Int(load_default=1, validate=validate.Range(min=1, max=500))
    purpose = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=255))


class BookingDecisionSchema(Schema):
    decision = fields.String(required=True, validate=validate.OneOf(["approved", "rejected"]))
    note = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=500))
