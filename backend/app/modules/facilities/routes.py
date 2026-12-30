"""Facilities & DB-locked booking routes under /api/v1."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from flask import Blueprint, g, jsonify, request
from sqlalchemy import func

from app.core.audit import log_audit
from app.core.authz import require_management, require_role, user_has_active_flat
from app.core.validators import parse_uuid
from app.errors import AppError
from app.extensions import db
from app.modules.auth.models import User
from app.modules.facilities.models import Facility, FacilityBooking
from app.modules.facilities.schemas import (
    BookingCreateSchema,
    BookingDecisionSchema,
    FacilityCreateSchema,
    FacilityUpdateSchema,
)
from app.modules.property.models import Flat, FlatResidency
from app.services.notifications import notify_role, notify_user

facilities_bp = Blueprint("facilities", __name__, url_prefix="/api/v1")


def _serialize_facility(f: Facility) -> dict:
    return {
        "id": str(f.id),
        "name": f.name,
        "description": f.description,
        "max_capacity": f.max_capacity,
        "slot_duration_minutes": f.slot_duration_minutes,
        "open_time": f.open_time.strftime("%H:%M"),
        "close_time": f.close_time.strftime("%H:%M"),
        "requires_approval": f.requires_approval,
        "is_active": f.is_active,
        "is_demo": f.is_demo,
    }


def _serialize_booking(b: FacilityBooking) -> dict:
    fac = db.session.get(Facility, b.facility_id)
    flat = db.session.get(Flat, b.flat_id)
    req_user = db.session.get(User, b.requested_by)
    return {
        "id": str(b.id),
        "facility_id": str(b.facility_id),
        "facility_name": fac.name if fac else "",
        "flat_id": str(b.flat_id),
        "flat_number": flat.flat_number if flat else "",
        "requested_by": str(b.requested_by),
        "requested_by_name": req_user.full_name if req_user else "Resident",
        "booking_date": b.booking_date.isoformat(),
        "start_time": b.start_time.strftime("%H:%M"),
        "end_time": b.end_time.strftime("%H:%M"),
        "guest_count": b.guest_count,
        "status": b.status,
        "decision_note": b.decision_note,
        "purpose": b.purpose,
        "created_at": b.created_at.isoformat(),
    }


def _active_overlapping_guests(facility_id, booking_date: date, start_t: time, end_t: time) -> int:
    total = (
        db.session.query(func.coalesce(func.sum(FacilityBooking.guest_count), 0))
        .filter(
            FacilityBooking.facility_id == facility_id,
            FacilityBooking.booking_date == booking_date,
            FacilityBooking.status.in_(("pending", "approved")),
            FacilityBooking.start_time < end_t,
            FacilityBooking.end_time > start_t,
        )
        .scalar()
    )
    return int(total or 0)


@facilities_bp.get("/facilities")
@require_role("management", "resident")
def list_facilities():
    query = db.session.query(Facility)
    if g.current_user.role != "management":
        query = query.filter(Facility.is_active.is_(True))
    items = query.order_by(Facility.name.asc()).all()
    return jsonify({"items": [_serialize_facility(f) for f in items]})


@facilities_bp.post("/facilities")
@require_management
def create_facility():
    payload = FacilityCreateSchema().load(request.get_json(silent=True) or {})
    if payload["close_time"] <= payload["open_time"]:
        raise AppError("Close time must be after open time.", "VALIDATION_ERROR", 400)
    if db.session.query(Facility.id).filter_by(name=payload["name"].strip()).first():
        raise AppError("A facility with this name already exists.", "CONFLICT", 409)
    fac = Facility(
        name=payload["name"].strip(),
        description=payload.get("description"),
        max_capacity=payload["max_capacity"],
        slot_duration_minutes=payload["slot_duration_minutes"],
        open_time=payload["open_time"],
        close_time=payload["close_time"],
        requires_approval=payload["requires_approval"],
        is_active=True,
        is_demo=False,
    )
    db.session.add(fac)
    db.session.flush()
    log_audit("facility_created", "facility", fac.id, actor=g.current_user, after_state={"name": fac.name, "max_capacity": fac.max_capacity})
    db.session.commit()
    return jsonify({"facility": _serialize_facility(fac)}), 201


@facilities_bp.patch("/facilities/<raw_id>")
@require_management
def update_facility(raw_id: str):
    fac_id = parse_uuid(raw_id)
    fac = db.session.get(Facility, fac_id)
    if fac is None:
        raise AppError("Facility not found.", "NOT_FOUND", 404)
    payload = FacilityUpdateSchema().load(request.get_json(silent=True) or {})
    for k, v in payload.items():
        setattr(fac, k, v)
    if fac.close_time <= fac.open_time:
        db.session.rollback()
        raise AppError("Close time must be after open time.", "VALIDATION_ERROR", 400)
    log_audit("facility_updated", "facility", fac.id, actor=g.current_user, after_state={k: str(v) for k, v in payload.items()})
    db.session.commit()
    return jsonify({"facility": _serialize_facility(fac)})


@facilities_bp.get("/facilities/<raw_id>/availability")
@require_role("management", "resident")
def facility_availability(raw_id: str):
    fac_id = parse_uuid(raw_id)
    fac = db.session.get(Facility, fac_id)
    if fac is None or (not fac.is_active and g.current_user.role != "management"):
        raise AppError("Facility not found.", "NOT_FOUND", 404)

    date_str = request.args.get("date", date.today().isoformat())
    try:
        target_date = date.fromisoformat(date_str)
    except ValueError:
        raise AppError("Invalid date format (expected YYYY-MM-DD).", "VALIDATION_ERROR", 400)

    slots = []
    cur = datetime.combine(target_date, fac.open_time)
    end_dt = datetime.combine(target_date, fac.close_time)
    step = timedelta(minutes=fac.slot_duration_minutes)

    while cur + step <= end_dt:
        s_t = cur.time()
        e_t = (cur + step).time()
        booked = _active_overlapping_guests(fac.id, target_date, s_t, e_t)
        slots.append(
            {
                "start_time": s_t.strftime("%H:%M"),
                "end_time": e_t.strftime("%H:%M"),
                "booked_guests": booked,
                "remaining_capacity": max(0, fac.max_capacity - booked),
                "is_available": booked < fac.max_capacity,
            }
        )
        cur += step

    return jsonify({"facility": _serialize_facility(fac), "date": target_date.isoformat(), "slots": slots})


@facilities_bp.get("/facility-bookings")
@require_role("management", "resident")
def list_bookings():
    query = db.session.query(FacilityBooking)
    if g.current_user.role == "resident":
        flat_ids = [
            fid
            for (fid,) in db.session.query(FlatResidency.flat_id)
            .filter_by(user_id=g.current_user.id, is_active=True)
            .all()
        ]
        if not flat_ids:
            return jsonify({"items": []})
        query = query.filter(FacilityBooking.flat_id.in_(flat_ids))

    status = request.args.get("status", "").strip().lower()
    if status:
        query = query.filter(FacilityBooking.status == status)
    fac_id = request.args.get("facility_id", "").strip()
    if fac_id:
        query = query.filter(FacilityBooking.facility_id == parse_uuid(fac_id, "facility_id"))

    items = query.order_by(FacilityBooking.booking_date.desc(), FacilityBooking.start_time.asc()).all()
    return jsonify({"items": [_serialize_booking(b) for b in items]})


@facilities_bp.post("/facility-bookings")
@require_role("resident")
def create_booking():
    payload = BookingCreateSchema().load(request.get_json(silent=True) or {})
    if payload["end_time"] <= payload["start_time"]:
        raise AppError("End time must be after start time.", "VALIDATION_ERROR", 400)

    flat_ids = [
        fid
        for (fid,) in db.session.query(FlatResidency.flat_id)
        .filter_by(user_id=g.current_user.id, is_active=True)
        .all()
    ]
    if not flat_ids:
        raise AppError("You must be linked to an active flat to book facilities.", "NO_ACTIVE_FLAT", 400)
    flat_id = payload.get("flat_id") or flat_ids[0]
    if flat_id not in flat_ids:
        raise AppError("You can only book facilities for your own flat.", "FORBIDDEN", 403)

    # Row-level lock on the Facility row serializes concurrent bookings and prevents overbooking
    fac = (
        db.session.query(Facility)
        .filter(Facility.id == payload["facility_id"])
        .with_for_update()
        .first()
    )
    if fac is None or not fac.is_active:
        raise AppError("Facility not found or inactive.", "NOT_FOUND", 404)

    if payload["start_time"] < fac.open_time or payload["end_time"] > fac.close_time:
        raise AppError(
            f"Booking must be within operating hours ({fac.open_time.strftime('%H:%M')}–{fac.close_time.strftime('%H:%M')}).",
            "OUTSIDE_HOURS",
            400,
        )

    booked_guests = _active_overlapping_guests(
        fac.id, payload["booking_date"], payload["start_time"], payload["end_time"]
    )
    if booked_guests + payload["guest_count"] > fac.max_capacity:
        raise AppError(
            f"Slot is fully booked or exceeds remaining capacity ({max(0, fac.max_capacity - booked_guests)} left).",
            "OVERBOOKING_PREVENTED",
            409,
        )

    initial_status = "pending" if fac.requires_approval else "approved"
    booking = FacilityBooking(
        facility_id=fac.id,
        flat_id=flat_id,
        requested_by=g.current_user.id,
        booking_date=payload["booking_date"],
        start_time=payload["start_time"],
        end_time=payload["end_time"],
        guest_count=payload["guest_count"],
        status=initial_status,
        purpose=(payload.get("purpose") or "").strip() or None,
    )
    db.session.add(booking)
    db.session.flush()

    if initial_status == "pending":
        notify_role(
            "management",
            "booking_pending",
            f"Facility booking pending: {fac.name}",
            f"{payload['booking_date']} {payload['start_time'].strftime('%H:%M')}–{payload['end_time'].strftime('%H:%M')}",
            "/management/facilities",
        )
    log_audit(
        "facility_booking_created",
        "facility_booking",
        booking.id,
        actor=g.current_user,
        after_state={"facility": fac.name, "date": payload["booking_date"].isoformat(), "status": initial_status},
    )
    db.session.commit()
    return jsonify({"booking": _serialize_booking(booking)}), 201


@facilities_bp.patch("/facility-bookings/<raw_id>/decision")
@require_management
def decide_booking(raw_id: str):
    booking_id = parse_uuid(raw_id)
    payload = BookingDecisionSchema().load(request.get_json(silent=True) or {})
    booking = db.session.get(FacilityBooking, booking_id)
    if booking is None:
        raise AppError("Booking not found.", "NOT_FOUND", 404)
    if booking.status != "pending":
        raise AppError("Only pending bookings can be approved or rejected.", "INVALID_STATE", 409)

    booking.status = payload["decision"]
    booking.decided_by = g.current_user.id
    booking.decision_note = (payload.get("note") or "").strip() or None

    fac = db.session.get(Facility, booking.facility_id)
    notify_user(
        booking.requested_by,
        "booking_decision",
        f"Booking {booking.status}: {fac.name if fac else 'Facility'}",
        booking.decision_note or f"Your booking for {booking.booking_date} was {booking.status}.",
        "/resident/bookings",
    )
    log_audit(
        "facility_booking_decided",
        "facility_booking",
        booking.id,
        actor=g.current_user,
        after_state={"status": booking.status},
        reason=booking.decision_note,
    )
    db.session.commit()
    return jsonify({"booking": _serialize_booking(booking)})


@facilities_bp.post("/facility-bookings/<raw_id>/cancel")
@require_role("management", "resident")
def cancel_booking(raw_id: str):
    booking_id = parse_uuid(raw_id)
    booking = db.session.get(FacilityBooking, booking_id)
    if booking is None:
        raise AppError("Booking not found.", "NOT_FOUND", 404)
    if g.current_user.role == "resident" and not user_has_active_flat(g.current_user.id, booking.flat_id):
        raise AppError("You cannot cancel another flat's booking.", "FORBIDDEN", 403)
    if booking.status not in ("pending", "approved"):
        raise AppError("This booking cannot be cancelled in its current state.", "INVALID_STATE", 409)

    booking.status = "cancelled"
    log_audit("facility_booking_cancelled", "facility_booking", booking.id, actor=g.current_user)
    db.session.commit()
    return jsonify({"booking": _serialize_booking(booking)})
