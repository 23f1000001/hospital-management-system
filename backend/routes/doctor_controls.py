# backend/routes/doctor.py
from flask import Blueprint, request, jsonify
from extensions import cache
from datetime import date
from decimal import Decimal
from sqlalchemy import String, func, or_

from models import (
    db,
    Appointment,
    Doctor,
    DoctorAvailability,
    Patient,
    TreatmentRecord,
    User,
)
from services.audit import add_audit_log, get_actor_user_id
from services.authz import enforce_ownership, enforce_roles

doctor_bp = Blueprint("doctor_bp", __name__)


@doctor_bp.before_request
def _doctor_role_guard():
    return enforce_roles("doctor", "admin") or enforce_ownership()


def month_start_from_param(month_str):
    if not month_str:
        today = date.today()
        return date(today.year, today.month, 1)

    parts = month_str.split("-")
    if len(parts) != 2:
        raise ValueError("invalid month format")

    year = int(parts[0])
    month = int(parts[1])
    if month < 1 or month > 12:
        raise ValueError("invalid month value")

    return date(year, month, 1)


def next_month_start(month_start):
    if month_start.month == 12:
        return date(month_start.year + 1, 1, 1)
    return date(month_start.year, month_start.month + 1, 1)


@doctor_bp.route("/api/doctor/by-user/<int:user_id>", methods=["GET"])
@cache.cached(timeout=180)
def get_doctor_profile_by_user(user_id):
    doc = Doctor.query.filter_by(user_id=user_id).first()
    if not doc:
        return jsonify({"msg": "doctor profile not found for user"}), 404

    return (
        jsonify(
            {
                "doctor_id": doc.id,
                "user_id": doc.user_id,
                "name": doc.user.username if doc.user else None,
                "specialization": (
                    doc.specialization.name if doc.specialization else None
                ),
                "consult_fee": str(doc.consult_fee),
            }
        ),
        200,
    )


@doctor_bp.route("/api/doctor/<int:doctor_id>/assigned-patients", methods=["GET"])
@cache.cached(timeout=120, query_string=True)
def doctor_assigned_patients(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    search = (request.args.get("q") or "").strip()

    rows = (
        db.session.query(
            Patient.id.label("patient_id"),
            User.username.label("patient_name"),
            User.email.label("patient_email"),
            Patient.dob.label("dob"),
            func.count(Appointment.id).label("total_appointments"),
            func.max(Appointment.date).label("last_visit_date"),
            func.count(TreatmentRecord.id).label("treatment_records"),
        )
        .join(Appointment, Appointment.patient_id == Patient.id)
        .join(User, User.id == Patient.user_id)
        .outerjoin(TreatmentRecord, TreatmentRecord.appointment_id == Appointment.id)
        .filter(Appointment.doctor_id == doctor_id)
    )

    if search:
        like_q = f"%{search}%"
        rows = rows.filter(
            or_(
                User.username.ilike(like_q),
                User.email.ilike(like_q),
                func.cast(Patient.id, String).ilike(like_q),
            )
        )

    rows = (
        rows.group_by(Patient.id, User.username, User.email, Patient.dob)
        .order_by(func.max(Appointment.date).desc(), User.username.asc())
        .all()
    )

    return (
        jsonify(
            [
                {
                    "patient_id": int(row.patient_id),
                    "patient_name": row.patient_name,
                    "patient_email": row.patient_email,
                    "dob": row.dob.isoformat() if row.dob else None,
                    "total_appointments": int(row.total_appointments or 0),
                    "treatment_records": int(row.treatment_records or 0),
                    "last_visit_date": (
                        row.last_visit_date.isoformat() if row.last_visit_date else None
                    ),
                }
                for row in rows
            ]
        ),
        200,
    )


@doctor_bp.route("/api/doctor/<int:doctor_id>/dashboard/overview", methods=["GET"])
@cache.cached(timeout=90)
def doctor_dashboard_overview(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    upcoming = (
        Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.status.in_(["booked", "scheduled"]),
        )
        .order_by(Appointment.date.asc(), Appointment.time_slot.asc())
        .limit(6)
        .all()
    )

    recent_history = (
        db.session.query(Appointment, TreatmentRecord)
        .outerjoin(TreatmentRecord, TreatmentRecord.appointment_id == Appointment.id)
        .filter(Appointment.doctor_id == doctor_id)
        .order_by(Appointment.date.desc(), Appointment.time_slot.desc())
        .limit(6)
        .all()
    )

    assigned = (
        db.session.query(
            Patient.id.label("patient_id"),
            User.username.label("patient_name"),
            func.count(Appointment.id).label("visit_count"),
        )
        .join(Appointment, Appointment.patient_id == Patient.id)
        .join(User, User.id == Patient.user_id)
        .filter(Appointment.doctor_id == doctor_id)
        .group_by(Patient.id, User.username)
        .order_by(func.count(Appointment.id).desc(), User.username.asc())
        .limit(6)
        .all()
    )

    availability_rows = (
        DoctorAvailability.query.filter(
            DoctorAvailability.doctor_id == doctor_id,
            DoctorAvailability.is_available.is_(True),
            DoctorAvailability.is_booked.is_(False),
        )
        .order_by(DoctorAvailability.date.asc(), DoctorAvailability.time_slot.asc())
        .limit(6)
        .all()
    )

    return (
        jsonify(
            {
                "doctor": {
                    "doctor_id": doc.id,
                    "name": doc.user.username if doc.user else None,
                    "specialization": (
                        doc.specialization.name if doc.specialization else None
                    ),
                },
                "upcoming_appointments": [
                    {
                        "appointment_id": a.id,
                        "date": a.date.isoformat() if a.date else None,
                        "time_slot": a.time_slot,
                        "status": a.status,
                        "patient_name": (
                            a.patient.user.username if a.patient and a.patient.user else None
                        ),
                    }
                    for a in upcoming
                ],
                "assigned_records": [
                    {
                        "patient_id": int(row.patient_id),
                        "patient_name": row.patient_name,
                        "visit_count": int(row.visit_count or 0),
                    }
                    for row in assigned
                ],
                "recent_history": [
                    {
                        "appointment_id": a.id,
                        "date": a.date.isoformat() if a.date else None,
                        "patient_name": (
                            a.patient.user.username if a.patient and a.patient.user else None
                        ),
                        "status": a.status,
                        "diagnosis": tr.diagnosis if tr else None,
                        "prescriptions": tr.prescriptions if tr else None,
                    }
                    for a, tr in recent_history
                ],
                "availability": [
                    {
                        "date": row.date.isoformat() if row.date else None,
                        "time_slot": row.time_slot,
                    }
                    for row in availability_rows
                ],
            }
        ),
        200,
    )

@doctor_bp.route("/api/doctor/<int:doctor_id>/payments/overview", methods=["GET"])
@cache.cached(timeout=120, query_string=True)
def doctor_payments_overview(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    month_str = request.args.get("month")
    try:
        month_start = month_start_from_param(month_str)
    except ValueError:
        return jsonify({"error": "month must be in YYYY-MM format"}), 400

    month_end = next_month_start(month_start)

    completed_count = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status == "completed",
        Appointment.date >= month_start,
        Appointment.date < month_end,
    ).count()

    booked_count = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status.in_(["booked", "scheduled"]),
        Appointment.date >= month_start,
        Appointment.date < month_end,
    ).count()

    cancelled_count = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status == "cancelled",
        Appointment.date >= month_start,
        Appointment.date < month_end,
    ).count()

    consult_fee = Decimal(str(doc.consult_fee or 0))
    estimated_revenue = consult_fee * Decimal(completed_count)

    return (
        jsonify(
            {
                "doctor_id": doc.id,
                "doctor_name": doc.user.username if doc.user else None,
                "specialization": (
                    doc.specialization.name if doc.specialization else None
                ),
                "month": month_start.strftime("%Y-%m"),
                "consult_fee": str(consult_fee),
                "completed_appointments": completed_count,
                "booked_appointments": booked_count,
                "cancelled_appointments": cancelled_count,
                "estimated_revenue": str(estimated_revenue),
            }
        ),
        200,
    )


@doctor_bp.route("/api/doctor/<int:doctor_id>/payments/performance", methods=["GET"])
@cache.cached(timeout=120, query_string=True)
def doctor_payments_performance(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    try:
        months = int(request.args.get("months", 6))
    except ValueError:
        return jsonify({"error": "months must be an integer"}), 400

    months = max(1, min(months, 24))

    today = date.today()
    current_month = date(today.year, today.month, 1)
    consult_fee = Decimal(str(doc.consult_fee or 0))

    series = []
    for i in range(months - 1, -1, -1):
        year = current_month.year
        month = current_month.month - i
        while month <= 0:
            year -= 1
            month += 12

        start = date(year, month, 1)
        end = next_month_start(start)

        completed_count = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.status == "completed",
            Appointment.date >= start,
            Appointment.date < end,
        ).count()

        revenue = consult_fee * Decimal(completed_count)
        series.append(
            {
                "month": start.strftime("%Y-%m"),
                "completed_appointments": completed_count,
                "estimated_revenue": str(revenue),
            }
        )

    return (
        jsonify(
            {
                "doctor_id": doctor_id,
                "doctor_name": doc.user.username if doc.user else None,
                "series": series,
            }
        ),
        200,
    )



@doctor_bp.route("/api/appointment/<int:appointment_id>/view_status", methods=["GET"])
@cache.cached(timeout=90)
def view_appointment_status(appointment_id):
    appt = Appointment.query.get(appointment_id)
    if not appt:
        return jsonify({"msg": "appointment not found"}), 404
    return jsonify({"appointment_id": appointment_id, "status": appt.status}), 200


@doctor_bp.route(
    "/api/appointment/<int:appointment_id>/update_status", methods=["PATCH"]
)
def update_appointment_status(appointment_id):
    """
    PATCH /api/appointment/<id>/status
    Body: { "status": "completed" }  (allowed: completed, cancelled)
    """
    data = request.get_json() or {}
    new_status = data.get("status")
    if new_status not in ("completed", "cancelled", "booked"):
        return jsonify({"msg": "invalid status"}), 400

    appt = Appointment.query.get(appointment_id)
    if not appt:
        return jsonify({"msg": "appointment not found"}), 404

    appt.status = new_status
    db.session.add(appt)
    add_audit_log(
        user_id=get_actor_user_id(),
        action="update_appointment_status",
        entity="Appointment",
        details=f"appointment_id={appt.id}, doctor_id={appt.doctor_id}, patient_id={appt.patient_id}, status={new_status}",
    )
    db.session.commit()
    cache.clear()
    return (
        jsonify(
            {"msg": "updated", "appointment_id": appointment_id, "status": new_status}
        ),
        200,
    )
