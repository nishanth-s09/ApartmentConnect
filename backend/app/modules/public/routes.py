"""Public homepage campus data (STRICTLY zero PII — aggregates only) & health check."""
from __future__ import annotations

from flask import Blueprint, jsonify
from sqlalchemy import text

from app.extensions import db
from app.modules.property.models import Block, Flat, SocietySettings

public_bp = Blueprint("public", __name__, url_prefix="/api/v1")


@public_bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify({"status": "ok", "database": "connected"})
    except Exception:
        return jsonify({"status": "error", "database": "unreachable"}), 503


@public_bp.get("/public/campus")
def public_campus():
    """Returns non-personal aggregate layout info for the public 3D campus scene."""
    settings = db.session.query(SocietySettings).first()
    blocks = db.session.query(Block).order_by(Block.code).all()

    block_cards = []
    total_flats = 0
    for idx, block in enumerate(blocks):
        flat_count = db.session.query(Flat.id).filter_by(block_id=block.id).count()
        total_flats += flat_count
        default_x = (idx - max(len(blocks) - 1, 0) / 2) * 8.2
        meta = block.scene_metadata or {}
        block_cards.append(
            {
                "id": str(block.id),
                "code": block.code,
                "name": block.name,
                "floor_count": block.floor_count,
                "flats_per_floor": block.flats_per_floor,
                "total_flats": flat_count,
                "position": meta.get("position", [round(default_x, 2), 0, 0 if idx == 1 else -1.4]),
                "rotation_y": meta.get("rotation_y", 0),
                "color_tint": meta.get("color_tint", "#F7F7F2"),
            }
        )

    facilities = (
        (settings.facility_summary or {}).get("items", [])
        if settings and settings.facility_summary
        else []
    )
    return jsonify(
        {
            "apartment_name": settings.apartment_name if settings else "Green Meadows Residency",
            "is_demo": bool(settings.is_demo) if settings else False,
            "total_blocks": len(block_cards),
            "total_flats": total_flats,
            "parking_capacity": settings.parking_capacity if settings else 60,
            "facilities": facilities,
            "blocks": block_cards,
        }
    )
