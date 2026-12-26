"""Marshmallow schemas for SocietySettings, Blocks, Flats, and FlatResidencies."""
from __future__ import annotations

from marshmallow import Schema, fields, validate


class SocietySettingsUpdateSchema(Schema):
    apartment_name = fields.Str(validate=validate.Length(min=2, max=160))
    default_maintenance_paise = fields.Int(validate=validate.Range(min=0, max=100_000_000))
    due_day_of_month = fields.Int(validate=validate.Range(min=1, max=28))
    late_fee_paise = fields.Int(validate=validate.Range(min=0, max=50_000_000))
    late_fee_grace_days = fields.Int(validate=validate.Range(min=0, max=30))
    escalation_low_hours = fields.Int(validate=validate.Range(min=1, max=720))
    escalation_medium_hours = fields.Int(validate=validate.Range(min=1, max=720))
    escalation_high_hours = fields.Int(validate=validate.Range(min=1, max=720))
    escalation_urgent_hours = fields.Int(validate=validate.Range(min=1, max=168))
    parking_capacity = fields.Int(validate=validate.Range(min=0, max=5000))


class BlockCreateSchema(Schema):
    code = fields.Str(required=True, validate=validate.Length(min=1, max=16))
    name = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    floor_count = fields.Int(load_default=4, validate=validate.Range(min=1, max=60))
    flats_per_floor = fields.Int(load_default=4, validate=validate.Range(min=1, max=40))
    scene_metadata = fields.Dict(load_default=None, allow_none=True)


class BlockUpdateSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=100))
    floor_count = fields.Int(validate=validate.Range(min=1, max=60))
    flats_per_floor = fields.Int(validate=validate.Range(min=1, max=40))
    scene_metadata = fields.Dict(allow_none=True)


class FlatCreateSchema(Schema):
    block_id = fields.UUID(required=True)
    floor_number = fields.Int(required=True, validate=validate.Range(min=0, max=60))
    flat_number = fields.Str(required=True, validate=validate.Length(min=1, max=32))


class FlatUpdateSchema(Schema):
    billing_contact_user_id = fields.UUID(allow_none=True)
    reason = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=400))


class ResidencyCreateSchema(Schema):
    user_id = fields.UUID(required=True)
    residency_type = fields.Str(
        required=True,
        validate=validate.OneOf(["owner", "tenant", "family_member"]),
    )
    move_in_date = fields.Date(required=True)
    is_billing_contact = fields.Bool(load_default=False)


class ResidencyMoveOutSchema(Schema):
    move_out_date = fields.Date(required=True)
    reason = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=400))
