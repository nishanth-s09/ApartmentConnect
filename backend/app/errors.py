"""Structured JSON errors and request ID helpers."""
from __future__ import annotations

import uuid
from typing import Any

from flask import Flask, g, jsonify
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException


class AppError(Exception):
    """Domain/API error producing a consistent JSON error envelope."""

    def __init__(
        self,
        message: str,
        code: str = "BAD_REQUEST",
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


def error_response(
    message: str,
    code: str,
    status_code: int,
    details: dict[str, Any] | None = None,
):
    payload = {
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "request_id": getattr(g, "request_id", str(uuid.uuid4())),
        }
    }
    return jsonify(payload), status_code


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError):
        return error_response(err.message, err.code, err.status_code, err.details)

    @app.errorhandler(ValidationError)
    def handle_marshmallow_error(err: ValidationError):
        return error_response(
            "Validation failed. Please check the highlighted fields.",
            "VALIDATION_ERROR",
            400,
            err.messages if isinstance(err.messages, dict) else {"_schema": err.messages},
        )

    @app.errorhandler(IntegrityError)
    def handle_integrity_error(_err: IntegrityError):
        from app.extensions import db

        db.session.rollback()
        return error_response(
            "A record with conflicting unique or relational data already exists.",
            "CONFLICT",
            409,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
            409: "CONFLICT",
            413: "PAYLOAD_TOO_LARGE",
            429: "RATE_LIMITED",
        }
        return error_response(
            err.description or "Request failed.",
            code_map.get(err.code or 500, "HTTP_ERROR"),
            err.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled server exception: %s", err)
        return error_response(
            "An unexpected server error occurred.",
            "INTERNAL_ERROR",
            500,
        )
