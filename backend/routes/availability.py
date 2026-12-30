# backend/routes/availability.py
from flask import Blueprint, request, jsonify, current_app
from extensions import cache
from datetime import date
from models import db, Doctor, DoctorAvailability
from services.authz import can_act_for_doctor, enforce_roles

availability_bp = Blueprint("availability_bp", __name__)


@availability_bp.before_request
def _availability_role_guard():
    if request.method == "GET":
        return enforce_roles("patient", "doctor", "admin")
    return enforce_roles("doctor", "admin")


@availability_bp.route(
    "/api/doctor/<int:doctor_id>/availability", methods=["GET", "POST"]
)
def doctor_availability(doctor_id):
    # verify doctor exists once for both methods
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    if request.method == "GET":
        date_str = request.args.get("date")
        if not date_str:
            return jsonify({"msg": "missing date param (YYYY-MM-DD)"}), 400

        try:
            date_obj = date.fromisoformat(date_str)
        except ValueError:
            return jsonify({"error": "invalid date format, expected YYYY-MM-DD"}), 400

        cache_key = f"availability:{doctor_id}:{date_str}"
        cached_payload = cache.get(cache_key)
        if cached_payload is not None:
            return jsonify(cached_payload), 200

        rows = DoctorAvailability.query.filter_by(doctor_id=doctor_id, date=date_obj).all()

        slots = [
            {
                "time_slot": r.time_slot,
                "is_available": r.is_available,
                "is_booked": r.is_booked,
            }
            for r in rows
        ]
        payload = {"doctor_id": doctor_id, "date": date_str, "slots": slots}
        cache.set(cache_key, payload, timeout=90)
        return jsonify(payload), 200

    if not can_act_for_doctor(doctor_id):
        return jsonify({"error": "forbidden"}), 403

    data = request.get_json() or {}
    date_str = data.get("date")
    time_slot = data.get("time_slot")
    is_available = bool(data.get("is_available", True))

    if not date_str or not time_slot:
        return jsonify({"error": "missing date or time_slot in body"}), 400

    try:
        date_obj = date.fromisoformat(date_str)
    except ValueError:
        return jsonify({"error": "invalid date format, expected YYYY-MM-DD"}), 400

    if date_obj < date.today():
        return jsonify({"error": "cannot set availability for past date"}), 400

    row = DoctorAvailability.query.filter_by(
        doctor_id=doctor_id, date=date_obj, time_slot=time_slot
    ).first()
    if row:
        if row.is_booked:
            return (
                jsonify({"msg": "slot already booked, cannot change availability"}),
                400,
            )
        row.is_available = is_available
    else:
        row = DoctorAvailability(
            doctor_id=doctor_id,
            date=date_obj,
            time_slot=time_slot,
            is_available=is_available,
            is_booked=False,
        )
        db.session.add(row)

    db.session.commit()
    cache.clear()
    return (
        jsonify(
            {
                "msg": "availability updated",
                "doctor_id": doctor_id,
                "date": date_str,
                "time_slot": time_slot,
                "is_available": row.is_available,
                "is_booked": row.is_booked,
            }
        ),
        200,
    )
