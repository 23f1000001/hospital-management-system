# backend/routes/availability.py
from flask import Blueprint, request, jsonify, current_app
from datetime import date
from models import db, Doctor, DoctorAvailability

availability_bp = Blueprint("availability_bp", __name__)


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

        rows = DoctorAvailability.query.filter_by(
            doctor_id=doctor_id, date=date_obj
        ).all()

        slots = [
            {
                "time_slot": r.time_slot,
                "is_available": r.is_available,
                "is_booked": r.is_booked,
            }
            for r in rows
        ]
        return jsonify({"doctor_id": doctor_id, "date": date_str, "slots": slots}), 200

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
