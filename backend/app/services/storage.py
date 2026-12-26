"""Private file storage abstraction (Phase 1A defaults #4–#5).

Files are stored strictly outside the public static directory and validated by
extension, size, and image magic bytes / Pillow decode check before saving.
"""
from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import BinaryIO

from flask import current_app
from PIL import Image, UnidentifiedImageError

from app.errors import AppError

MIME_BY_FORMAT = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}


def storage_root() -> Path:
    root = Path(current_app.config["PRIVATE_STORAGE_DIR"]).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def validate_and_store_image(
    file_stream: BinaryIO,
    original_filename: str,
    category_folder: str,
) -> dict[str, str | int]:
    """Validate an uploaded image and persist it privately with a UUID storage key."""
    max_bytes = current_app.config["MAX_UPLOAD_MB"] * 1024 * 1024
    allowed_exts = set(current_app.config["ALLOWED_IMAGE_EXTENSIONS"])

    ext = Path(original_filename or "").suffix.lower().lstrip(".")
    if ext not in allowed_exts:
        raise AppError(
            f"Unsupported file type. Allowed image formats: {', '.join(sorted(allowed_exts))}.",
            "INVALID_FILE_TYPE",
            400,
        )

    raw_bytes = file_stream.read(max_bytes + 1)
    if not raw_bytes:
        raise AppError("Uploaded file is empty.", "EMPTY_FILE", 400)
    if len(raw_bytes) > max_bytes:
        raise AppError(
            f"File exceeds maximum size of {current_app.config['MAX_UPLOAD_MB']} MB.",
            "FILE_TOO_LARGE",
            413,
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            fmt = (img.format or "").upper()
    except (UnidentifiedImageError, OSError):
        raise AppError(
            "Uploaded file is not a valid image.",
            "INVALID_IMAGE",
            400,
        )

    if fmt not in MIME_BY_FORMAT:
        raise AppError(
            "Unsupported image content format.",
            "INVALID_FILE_TYPE",
            400,
        )

    mime_type, safe_ext = MIME_BY_FORMAT[fmt]
    safe_folder = "".join(ch for ch in category_folder if ch.isalnum() or ch in {"_", "-"}) or "misc"
    storage_key = f"{safe_folder}/{uuid.uuid4().hex}.{safe_ext}"
    dest = (storage_root() / storage_key).resolve()
    if not str(dest).startswith(str(storage_root())):
        raise AppError("Invalid storage destination.", "INVALID_PATH", 400)

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw_bytes)

    return {
        "storage_key": storage_key,
        "original_name": Path(original_filename or f"upload.{safe_ext}").name[:200],
        "mime_type": mime_type,
        "size_bytes": len(raw_bytes),
    }


def resolve_private_path(storage_key: str) -> Path:
    root = storage_root()
    target = (root / storage_key).resolve()
    if not str(target).startswith(str(root)):
        raise AppError("Invalid file path.", "FORBIDDEN", 403)
    if not target.is_file():
        raise AppError("Stored file not found.", "NOT_FOUND", 404)
    return target
