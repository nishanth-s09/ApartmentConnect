"""Shared Marshmallow validation helpers (Marshmallow 4 compatible)."""
from __future__ import annotations

import re
import uuid

from marshmallow import ValidationError

PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")


def validate_phone(value: str | None) -> None:
    if value and not PHONE_RE.match(value.strip()):
        raise ValidationError("Enter a valid phone number (7–20 digits/symbols).")


def parse_uuid(raw_id: str, field_name: str = "id") -> uuid.UUID:
    try:
        return uuid.UUID(str(raw_id))
    except (ValueError, TypeError):
        raise ValidationError({field_name: ["Invalid identifier format."]})
