"""Authenticated private file serving endpoint with entity-scoped ownership checks."""
from __future__ import annotations

from flask import Blueprint, g, send_file

from app.core.authz import require_auth, user_has_active_flat
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.files.models import PrivateFile
from app.services.storage import resolve_private_path

files_bp = Blueprint("files", __name__, url_prefix="/api/v1/files")


def _can_access_file(record: PrivateFile) -> bool:
    user = g.current_user
    if user.role == "management":
        return True
    if record.uploaded_by == user.id:
        return True
    if record.entity_type == "complaint" and record.entity_id is not None and user.role == "resident":
        from app.modules.complaints.models import Complaint

        complaint = db.session.get(Complaint, record.entity_id)
        if complaint is not None and user_has_active_flat(user.id, complaint.flat_id):
            return True
    return False


@files_bp.get("/<raw_id>")
@require_auth
def download_private_file(raw_id: str):
    file_id = parse_uuid(raw_id)
    record = db.session.get(PrivateFile, file_id)
    if record is None:
        raise AppError("File not found.", "NOT_FOUND", 404)

    if not _can_access_file(record):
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
