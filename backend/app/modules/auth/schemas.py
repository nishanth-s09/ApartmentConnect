"""Marshmallow schemas for auth & profile endpoints (Marshmallow 4)."""
from __future__ import annotations

from marshmallow import Schema, ValidationError, fields, validate, validates

from app.core.security import validate_password_strength
from app.core.validators import validate_phone


class RegisterSchema(Schema):
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=150))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    phone = fields.Str(load_default=None, allow_none=True, validate=validate_phone)
    password = fields.Str(required=True, load_only=True, validate=validate.Length(min=10, max=128))
    registration_note = fields.Str(load_default=None, allow_none=True, validate=validate.Length(max=400))

    @validates("password")
    def check_password(self, value: str, **_kwargs):
        err = validate_password_strength(value)
        if err:
            raise ValidationError(err)


class LoginSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=255))
    password = fields.Str(required=True, load_only=True, validate=validate.Length(min=1, max=128))


class PasswordResetRequestSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=255))


class PasswordResetConfirmSchema(Schema):
    token = fields.Str(required=True, validate=validate.Length(min=16, max=256))
    new_password = fields.Str(required=True, load_only=True, validate=validate.Length(min=10, max=128))

    @validates("new_password")
    def check_new_password(self, value: str, **_kwargs):
        err = validate_password_strength(value)
        if err:
            raise ValidationError(err)


class ProfileUpdateSchema(Schema):
    full_name = fields.Str(validate=validate.Length(min=2, max=150))
    phone = fields.Str(allow_none=True, validate=validate_phone)


class ChangePasswordSchema(Schema):
    current_password = fields.Str(required=True, load_only=True, validate=validate.Length(min=1, max=128))
    new_password = fields.Str(required=True, load_only=True, validate=validate.Length(min=10, max=128))

    @validates("new_password")
    def check_new_password(self, value: str, **_kwargs):
        err = validate_password_strength(value)
        if err:
            raise ValidationError(err)
