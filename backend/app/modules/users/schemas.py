"""Marshmallow schemas for Management user administration."""
from __future__ import annotations

from marshmallow import Schema, ValidationError, fields, validate, validates

from app.core.security import validate_password_strength
from app.core.validators import validate_phone


class CreateAdminAccountSchema(Schema):
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=150))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    phone = fields.Str(load_default=None, allow_none=True, validate=validate_phone)
    role = fields.Str(required=True, validate=validate.OneOf(["management", "security"]))
    password = fields.Str(required=True, load_only=True, validate=validate.Length(min=10, max=128))

    @validates("password")
    def check_password(self, value: str, **_kwargs):
        err = validate_password_strength(value)
        if err:
            raise ValidationError(err)


class ApproveResidentSchema(Schema):
    flat_id = fields.UUID(load_default=None, allow_none=True)
    residency_type = fields.Str(
        load_default="owner",
        validate=validate.OneOf(["owner", "tenant", "family_member"]),
    )
    move_in_date = fields.Date(load_default=None, allow_none=True)
    is_billing_contact = fields.Bool(load_default=False)


class RejectResidentSchema(Schema):
    reason = fields.Str(required=True, validate=validate.Length(min=3, max=400))


class UpdateUserStatusSchema(Schema):
    status = fields.Str(
        required=True,
        validate=validate.OneOf(["active", "deactivated", "archived"]),
    )
    reason = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=400))
