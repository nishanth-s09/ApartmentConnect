"""Property routes: SocietySettings, Blocks, Flats, and FlatResidencies."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request

from app.core.audit import log_audit
from app.core.authz import require_auth, require_role, user_has_active_flat
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.property.models import Block, Flat, FlatResidency
from app.modules.property.schemas import (
    BlockCreateSchema,
    BlockUpdateSchema,
    FlatCreateSchema,
    FlatUpdateSchema,
    ResidencyCreateSchema,
    ResidencyMoveOutSchema,
    SocietySettingsUpdateSchema,
)
from app.modules.property.service import (
    get_or_create_settings,
    link_residency_to_flat,
    move_out_residency,
    serialize_block,
    serialize_flat,
    serialize_settings,
    _sync_billing_contact,
)

property_bp = Blueprint("property", __name__, url_prefix="/api/v1")


@property_bp.get("/settings")
@require_role("management")
def get_settings():
    return jsonify({"settings": serialize_settings(get_or_create_settings())})


@property_bp.patch("/settings")
@require_role("management")
def update_settings():
    payload = SocietySettingsUpdateSchema().load(request.get_json(silent=True) or {})
    settings = get_or_create_settings()
    before = serialize_settings(settings)
    for key, value in payload.items():
        setattr(settings, key, value)
    settings.updated_by = g.current_user.id
    log_audit(
        action="settings_updated",
        entity_type="society_settings",
        entity_id=settings.id,
        actor=g.current_user,
        before_state=before,
        after_state=payload,
    )
    db.session.commit()
    return jsonify({"settings": serialize_settings(settings)})


@property_bp.get("/blocks")
@require_auth
def list_blocks():
    blocks = db.session.query(Block).order_by(Block.code).all()
    if g.current_user.role == "security":
        return jsonify(
            {
                "items": [
                    {
                        "id": str(b.id),
                        "code": b.code,
                        "name": b.name,
                        "floor_count": b.floor_count,
                        "flats_per_floor": b.flats_per_floor,
                    }
                    for b in blocks
                ]
            }
        )
    return jsonify({"items": [serialize_block(b) for b in blocks]})


@property_bp.post("/blocks")
@require_role("management")
def create_block():
    payload = BlockCreateSchema().load(request.get_json(silent=True) or {})
    code = payload["code"].strip().upper()
    if db.session.query(Block.id).filter_by(code=code).first() is not None:
        raise AppError(f"Block {code} already exists.", "CONFLICT", 409)
    block = Block(
        code=code,
        name=payload["name"].strip(),
        floor_count=payload["floor_count"],
        flats_per_floor=payload["flats_per_floor"],
        scene_metadata=payload.get("scene_metadata"),
        is_demo=False,
    )
    db.session.add(block)
    db.session.flush()
    log_audit("block_created", "block", block.id, actor=g.current_user, after_state={"code": code, "name": block.name})
    db.session.commit()
    return jsonify({"block": serialize_block(block)}), 201


@property_bp.patch("/blocks/<raw_id>")
@require_role("management")
def update_block(raw_id: str):
    block_id = parse_uuid(raw_id)
    payload = BlockUpdateSchema().load(request.get_json(silent=True) or {})
    block = db.session.get(Block, block_id)
    if block is None:
        raise AppError("Block not found.", "NOT_FOUND", 404)
    for k, v in payload.items():
        setattr(block, k, v)
    log_audit("block_updated", "block", block.id, actor=g.current_user, after_state=payload)
    db.session.commit()
    return jsonify({"block": serialize_block(block)})


@property_bp.get("/flats")
@require_role("management", "security")
def list_flats():
    query = db.session.query(Flat)
    block_id = request.args.get("block_id", "").strip()
    if block_id:
        query = query.filter(Flat.block_id == parse_uuid(block_id, "block_id"))
    search = request.args.get("q", "").strip()
    if search:
        query = query.filter(Flat.flat_number.ilike(f"%{search}%"))
    flats = query.order_by(Flat.flat_number).all()

    if g.current_user.role == "security":
        return jsonify({"items": [serialize_flat(f, basic_only=True) for f in flats]})

    occ_filter = request.args.get("occupancy_status", "").strip()
    include_residents = request.args.get("include_residents", "false").lower() == "true"
    items = [serialize_flat(f, include_residents=include_residents) for f in flats]
    if occ_filter:
        items = [i for i in items if i["occupancy_status"] == occ_filter]
    return jsonify({"items": items})


@property_bp.post("/flats")
@require_role("management")
def create_flat():
    payload = FlatCreateSchema().load(request.get_json(silent=True) or {})
    block = db.session.get(Block, payload["block_id"])
    if block is None:
        raise AppError("Block not found.", "NOT_FOUND", 404)
    flat_number = payload["flat_number"].strip().upper()
    if db.session.query(Flat.id).filter_by(flat_number=flat_number).first() is not None:
        raise AppError(f"Flat {flat_number} already exists.", "CONFLICT", 409)
    flat = Flat(
        block_id=block.id,
        floor_number=payload["floor_number"],
        flat_number=flat_number,
        is_demo=False,
    )
    db.session.add(flat)
    db.session.flush()
    log_audit("flat_created", "flat", flat.id, actor=g.current_user, after_state={"flat_number": flat_number})
    db.session.commit()
    return jsonify({"flat": serialize_flat(flat, include_residents=True)}), 201


@property_bp.get("/flats/<raw_id>")
@require_role("management", "resident")
def get_flat(raw_id: str):
    flat_id = parse_uuid(raw_id)
    flat = db.session.get(Flat, flat_id)
    if flat is None:
        raise AppError("Flat not found.", "NOT_FOUND", 404)
    if g.current_user.role == "resident" and not user_has_active_flat(g.current_user.id, flat.id):
        raise AppError("You do not have access to this flat.", "FORBIDDEN", 403)
    return jsonify({"flat": serialize_flat(flat, include_residents=True)})


@property_bp.patch("/flats/<raw_id>")
@require_role("management")
def update_flat(raw_id: str):
    flat_id = parse_uuid(raw_id)
    payload = FlatUpdateSchema().load(request.get_json(silent=True) or {})
    flat = db.session.get(Flat, flat_id)
    if flat is None:
        raise AppError("Flat not found.", "NOT_FOUND", 404)

    before_contact = str(flat.billing_contact_user_id) if flat.billing_contact_user_id else None
    if "billing_contact_user_id" in payload:
        target_uid = payload["billing_contact_user_id"]
        if target_uid is not None:
            active_res = (
                db.session.query(FlatResidency)
                .filter_by(flat_id=flat.id, user_id=target_uid, is_active=True)
                .first()
            )
            if active_res is None:
                raise AppError(
                    "Billing contact must be an active resident of this flat.",
                    "INVALID_BILLING_CONTACT",
                    400,
                )
        flat.billing_contact_user_id = target_uid
        _sync_billing_contact(flat)

    log_audit(
        action="flat_billing_contact_updated",
        entity_type="flat",
        entity_id=flat.id,
        actor=g.current_user,
        before_state={"billing_contact_user_id": before_contact},
        after_state={"billing_contact_user_id": str(flat.billing_contact_user_id) if flat.billing_contact_user_id else None},
        reason=payload.get("reason"),
    )
    db.session.commit()
    return jsonify({"flat": serialize_flat(flat, include_residents=True)})


@property_bp.post("/flats/<raw_id>/residencies")
@require_role("management")
def add_residency(raw_id: str):
    flat_id = parse_uuid(raw_id)
    payload = ResidencyCreateSchema().load(request.get_json(silent=True) or {})
    residency, flat = link_residency_to_flat(
        flat_id=flat_id,
        user_id=payload["user_id"],
        residency_type=payload["residency_type"],
        move_in_date=payload["move_in_date"],
        is_billing_contact=payload.get("is_billing_contact", False),
        actor=g.current_user,
    )
    return jsonify({"residency_id": str(residency.id), "flat": serialize_flat(flat, include_residents=True)}), 201


@property_bp.patch("/residencies/<raw_id>/move-out")
@require_role("management")
def mark_move_out(raw_id: str):
    residency_id = parse_uuid(raw_id)
    payload = ResidencyMoveOutSchema().load(request.get_json(silent=True) or {})
    residency = move_out_residency(
        residency_id=residency_id,
        move_out_date=payload["move_out_date"],
        reason=payload.get("reason"),
        actor=g.current_user,
    )
    flat = db.session.get(Flat, residency.flat_id)
    return jsonify({"flat": serialize_flat(flat, include_residents=True)})
