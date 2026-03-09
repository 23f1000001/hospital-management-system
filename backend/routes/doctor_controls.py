# backend/routes/doctor.py
from flask import Blueprint, request, jsonify
from datetime import date
from decimal import Decimal
from models import db, Appointment, Doctor, DoctorReport
from services.audit import add_audit_log, get_actor_user_id

doctor_bp = Blueprint("doctor_bp", __name__)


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


@doctor_bp.route("/api/doctor/<int:doctor_id>/payments/overview", methods=["GET"])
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
        Appointment.status == "booked",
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

    latest_report = (
        DoctorReport.query.filter(
            DoctorReport.doctor_id == doctor_id, DoctorReport.month == month_start
        )
        .order_by(DoctorReport.created_at.desc())
        .first()
    )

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
                "latest_saved_report": (
                    {
                        "report_id": latest_report.id,
                        "total_appointments": latest_report.total_appointments,
                        "total_revenue": str(latest_report.total_revenue),
                        "created_at": (
                            latest_report.created_at.isoformat()
                            if latest_report.created_at
                            else None
                        ),
                    }
                    if latest_report
                    else None
                ),
            }
        ),
        200,
    )


@doctor_bp.route("/api/doctor/<int:doctor_id>/payments/history", methods=["GET"])
def doctor_payments_history(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    reports = (
        DoctorReport.query.filter_by(doctor_id=doctor_id)
        .order_by(DoctorReport.month.desc())
        .all()
    )

    out = []
    for r in reports:
        out.append(
            {
                "report_id": r.id,
                "month": r.month.strftime("%Y-%m") if r.month else None,
                "total_appointments": r.total_appointments,
                "total_revenue": str(r.total_revenue),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )

    return jsonify(out), 200


@doctor_bp.route("/api/doctor/<int:doctor_id>/payments/performance", methods=["GET"])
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


@doctor_bp.route("/api/doctor/<int:doctor_id>/payments/generate", methods=["POST"])
def doctor_generate_payment_snapshot(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    data = request.get_json() or {}
    month_str = data.get("month")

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

    consult_fee = Decimal(str(doc.consult_fee or 0))
    total_revenue = consult_fee * Decimal(completed_count)

    report = DoctorReport.query.filter_by(
        doctor_id=doctor_id, month=month_start
    ).first()
    if report:
        report.total_appointments = completed_count
        report.total_revenue = total_revenue
    else:
        report = DoctorReport(
            doctor_id=doctor_id,
            month=month_start,
            total_appointments=completed_count,
            total_revenue=total_revenue,
            generated_path=None,
        )
        db.session.add(report)

    add_audit_log(
        user_id=get_actor_user_id(default_user_id=doc.user_id),
        action="doctor_generate_payment_snapshot",
        entity="DoctorReport",
        details=f"doctor_id={doctor_id}, month={month_start.strftime('%Y-%m')}, completed={completed_count}, total_revenue={total_revenue}",
    )
    db.session.commit()

    return (
        jsonify(
            {
                "msg": "payment snapshot saved",
                "report": {
                    "report_id": report.id,
                    "month": report.month.strftime("%Y-%m"),
                    "total_appointments": report.total_appointments,
                    "total_revenue": str(report.total_revenue),
                },
            }
        ),
        200,
    )


@doctor_bp.route("/api/appointment/<int:appointment_id>/view_status", methods=["GET"])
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
        user_id=get_actor_user_id(default_user_id=appt.doctor_id),
        action="update_appointment_status",
        entity="Appointment",
        details=f"appointment_id={appt.id}, doctor_id={appt.doctor_id}, patient_id={appt.patient_id}, status={new_status}",
    )
    db.session.commit()
    return (
        jsonify(
            {"msg": "updated", "appointment_id": appointment_id, "status": new_status}
        ),
        200,
    )
