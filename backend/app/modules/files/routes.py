"""Authenticated private file serving endpoint (ready for Phase 1B uploads)."""
from __future__ import annotations

from flask import Blueprint, g, send_file

from app.core.authz import require_auth
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.files.models import PrivateFile
from app.services.storage import resolve_private_path

files_bp = Blueprint("files", __name__, url_prefix="/api/v1/files")


@files_bp.get("/<raw_id>")
@require_auth
def download_private_file(raw_id: str):
    file_id = parse_uuid(raw_id)
    record = db.session.get(PrivateFile, file_id)
    if record is None:
        raise AppError("File not found.", "NOT_FOUND", 404)

    # Management or uploader can access; entity-scoped checks plug in per module (1B+)
    if g.current_user.role != "management" and record.uploaded_by != g.current_user.id:
        raise AppError("You do not have permission to view this file.", "FORBIDDEN", 403)

    path = resolve_private_path(record.storage_key)
    response = send_file(
        path,
        mimetype=record.mime_type,
        as_attachment=False,
        download_name=record.original_name,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
