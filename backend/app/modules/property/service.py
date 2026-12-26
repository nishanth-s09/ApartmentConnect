"""Property services: derived occupancy, billing contact rule, move-in/move-out."""
from __future__ import annotations

from datetime import date

from app.core.audit import log_audit
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import User
from app.modules.auth.service import revoke_all_user_sessions
from app.modules.property.models import Block, Flat, FlatResidency, SocietySettings


def get_or_create_settings() -> SocietySettings:
    settings = db.session.query(SocietySettings).first()
    if settings is None:
        settings = SocietySettings(apartment_name="Green Meadows Residency", is_demo=False)
        db.session.add(settings)
        db.session.commit()
    return settings


def serialize_settings(settings: SocietySettings) -> dict:
    return {
        "id": str(settings.id),
        "apartment_name": settings.apartment_name,
        "default_maintenance_paise": int(settings.default_maintenance_paise),
        "due_day_of_month": settings.due_day_of_month,
        "late_fee_paise": int(settings.late_fee_paise),
        "late_fee_grace_days": settings.late_fee_grace_days,
        "escalation_low_hours": settings.escalation_low_hours,
        "escalation_medium_hours": settings.escalation_medium_hours,
        "escalation_high_hours": settings.escalation_high_hours,
        "escalation_urgent_hours": settings.escalation_urgent_hours,
        "parking_capacity": settings.parking_capacity,
        "facility_summary": settings.facility_summary or {"items": []},
        "is_demo": settings.is_demo,
        "updated_at": settings.updated_at.isoformat() if settings.updated_at else None,
    }


def compute_flat_occupancy(flat_id) -> str:
    active_types = {
        r_type
        for (r_type,) in db.session.query(FlatResidency.residency_type)
        .filter_by(flat_id=flat_id, is_active=True)
        .all()
    }
    if not active_types:
        return "vacant"
    if "tenant" in active_types:
        return "tenant_occupied"
    return "owner_occupied"


def _sync_billing_contact(flat: Flat) -> None:
    """Enforce single billing contact rule: tenant if rented, else owner, unless overridden."""
    active_rows = (
        db.session.query(FlatResidency)
        .filter_by(flat_id=flat.id, is_active=True)
        .order_by(FlatResidency.move_in_date.asc(), FlatResidency.created_at.asc())
        .all()
    )
    if not active_rows:
        flat.billing_contact_user_id = None
        return

    chosen = None
    if flat.billing_contact_user_id:
        for row in active_rows:
            if row.user_id == flat.billing_contact_user_id:
                chosen = row
                break
    if chosen is None:
        tenants = [r for r in active_rows if r.residency_type == "tenant"]
        owners = [r for r in active_rows if r.residency_type == "owner"]
        chosen = tenants[0] if tenants else (owners[0] if owners else active_rows[0])

    # Clear flag first to satisfy partial unique index uq_active_billing_contact_per_flat
    for row in active_rows:
        row.is_billing_contact = False
    db.session.flush()
    chosen.is_billing_contact = True
    flat.billing_contact_user_id = chosen.user_id


def link_residency_to_flat(
    flat_id,
    user_id,
    residency_type: str,
    move_in_date: date,
    is_billing_contact: bool,
    actor,
    commit: bool = True,
) -> tuple[FlatResidency, Flat]:
    flat = db.session.get(Flat, flat_id)
    if flat is None:
        raise AppError("Flat not found.", "NOT_FOUND", 404)
    user = db.session.get(User, user_id)
    if user is None:
        raise AppError("User not found.", "NOT_FOUND", 404)
    if user.role != "resident":
        raise AppError("Only resident accounts can be linked to flat residencies.", "INVALID_ROLE", 400)

    existing = (
        db.session.query(FlatResidency)
        .filter_by(flat_id=flat_id, user_id=user_id, is_active=True)
        .first()
    )
    if existing is not None:
        raise AppError("This resident is already actively linked to this flat.", "CONFLICT", 409)

    residency = FlatResidency(
        flat_id=flat.id,
        user_id=user.id,
        residency_type=residency_type,
        is_billing_contact=False,
        move_in_date=move_in_date,
        is_active=True,
    )
    db.session.add(residency)
    db.session.flush()

    if is_billing_contact:
        flat.billing_contact_user_id = user.id
    _sync_billing_contact(flat)

    log_audit(
        action="residency_created",
        entity_type="flat_residency",
        entity_id=residency.id,
        actor=actor,
        after_state={
            "flat_number": flat.flat_number,
            "user_email": user.email,
            "residency_type": residency_type,
            "move_in_date": move_in_date.isoformat(),
        },
    )
    if commit:
        db.session.commit()
    return residency, flat


def move_out_residency(residency_id, move_out_date: date, reason: str | None, actor) -> FlatResidency:
    residency = db.session.get(FlatResidency, residency_id)
    if residency is None:
        raise AppError("Residency record not found.", "NOT_FOUND", 404)
    if not residency.is_active:
        raise AppError("This resident has already moved out of this flat.", "INVALID_STATE", 409)
    if move_out_date < residency.move_in_date:
        raise AppError("Move-out date cannot be before move-in date.", "VALIDATION_ERROR", 400)

    flat = db.session.get(Flat, residency.flat_id)
    residency.move_out_date = move_out_date
    residency.is_active = False
    residency.is_billing_contact = False
    db.session.flush()

    if flat is not None:
        if flat.billing_contact_user_id == residency.user_id:
            flat.billing_contact_user_id = None
        _sync_billing_contact(flat)

    # Check if resident has any remaining active flats; if not, revoke dashboard access
    remaining_active = (
        db.session.query(FlatResidency.id)
        .filter_by(user_id=residency.user_id, is_active=True)
        .count()
    )
    access_revoked = False
    if remaining_active == 0:
        user = db.session.get(User, residency.user_id)
        if user is not None and user.status == "active":
            user.status = "deactivated"
            revoke_all_user_sessions(user.id)
            access_revoked = True

    log_audit(
        action="residency_moved_out",
        entity_type="flat_residency",
        entity_id=residency.id,
        actor=actor,
        after_state={
            "move_out_date": move_out_date.isoformat(),
            "access_revoked": access_revoked,
        },
        reason=reason,
    )
    db.session.commit()
    return residency


def serialize_block(block: Block) -> dict:
    flats = db.session.query(Flat.id).filter_by(block_id=block.id).all()
    total_flats = len(flats)
    occupied_flats = 0
    for (fid,) in flats:
        if compute_flat_occupancy(fid) != "vacant":
            occupied_flats += 1
    occupancy_pct = round((occupied_flats / total_flats) * 100, 1) if total_flats else 0.0
    return {
        "id": str(block.id),
        "code": block.code,
        "name": block.name,
        "floor_count": block.floor_count,
        "flats_per_floor": block.flats_per_floor,
        "total_flats": total_flats,
        "occupied_flats": occupied_flats,
        "vacant_flats": total_flats - occupied_flats,
        "occupancy_percent": occupancy_pct,
        "scene_metadata": block.scene_metadata or {},
        "is_demo": block.is_demo,
    }


def serialize_flat(flat: Flat, include_residents: bool = False, basic_only: bool = False) -> dict:
    block = db.session.get(Block, flat.block_id)
    if basic_only:
        return {
            "id": str(flat.id),
            "flat_number": flat.flat_number,
            "floor_number": flat.floor_number,
            "block_id": str(flat.block_id),
            "block_code": block.code if block else "",
            "block_name": block.name if block else "",
        }

    occupancy = compute_flat_occupancy(flat.id)
    data = {
        "id": str(flat.id),
        "block_id": str(flat.block_id),
        "block_code": block.code if block else "",
        "block_name": block.name if block else "",
        "floor_number": flat.floor_number,
        "flat_number": flat.flat_number,
        "occupancy_status": occupancy,
        "billing_contact_user_id": str(flat.billing_contact_user_id) if flat.billing_contact_user_id else None,
        "is_demo": flat.is_demo,
    }

    if include_residents:
        rows = (
            db.session.query(FlatResidency, User)
            .join(User, User.id == FlatResidency.user_id)
            .filter(FlatResidency.flat_id == flat.id)
            .order_by(FlatResidency.is_active.desc(), FlatResidency.move_in_date.desc())
            .all()
        )
        data["residencies"] = [
            {
                "id": str(res.id),
                "user_id": str(user.id),
                "full_name": user.full_name,
                "email": user.email,
                "phone": user.phone,
                "user_status": user.status,
                "residency_type": res.residency_type,
                "is_billing_contact": res.is_billing_contact,
                "move_in_date": res.move_in_date.isoformat(),
                "move_out_date": res.move_out_date.isoformat() if res.move_out_date else None,
                "is_active": res.is_active,
            }
            for res, user in rows
        ]
    return data
