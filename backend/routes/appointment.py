# backend/routes/appointment.py
from flask import Blueprint, request, jsonify
from models import db, Doctor, Patient, DoctorAvailability, Appointment
from sqlalchemy.exc import IntegrityError
from datetime import date
from services.audit import add_audit_log, get_actor_user_id

appointment_bp = Blueprint("appointment_bp", __name__)


@appointment_bp.route("/api/appointment/book", methods=["POST"])
def book_appointment():
    """
    POST /api/appointment/book
    Body JSON: { doctor_id, patient_id, date(YYYY-MM-DD), time_slot }
    """
    data = request.get_json() or {}
    for k in ("doctor_id", "patient_id", "date", "time_slot"):
        if not data.get(k):
            return jsonify({"msg": f"missing {k}"}), 400

    doctor_id = int(data["doctor_id"])
    patient_id = int(data["patient_id"])
    date_obj = date.fromisoformat(data["date"])
    time_slot = str(data["time_slot"])

    # validations
    if not Doctor.query.get(doctor_id):
        return jsonify({"msg": "doctor not found"}), 404
    if not Patient.query.get(patient_id):
        return jsonify({"msg": "patient not found"}), 404

    avail = DoctorAvailability.query.filter_by(
        doctor_id=doctor_id, date=date_obj, time_slot=time_slot
    ).first()
    if not avail or not avail.is_available:
        return jsonify({"msg": "time slot not available"}), 400
    if avail.is_booked:
        return jsonify({"msg": "time slot already booked"}), 409

    # check availability row exists and not already booked
    booked_appt = Appointment.query.filter_by(
        doctor_id=doctor_id, patient_id=patient_id, date=date_obj, time_slot=time_slot
    ).first()
    if booked_appt:
        return jsonify({"msg": "already booked", "appointment_id": booked_appt.id}), 409

    # create appointment
    appt = Appointment(
        doctor_id=doctor_id,
        patient_id=patient_id,
        date=date_obj,
        time_slot=time_slot,
        status="booked",
    )
    db.session.add(appt)
    avail.is_booked = True
    db.session.add(avail)
    add_audit_log(
        user_id=get_actor_user_id(default_user_id=patient_id),
        action="book_appointment",
        entity="Appointment",
        details=f"doctor_id={doctor_id}, patient_id={patient_id}, date={date_obj.isoformat()}, slot={time_slot}",
    )
    try:
        db.session.commit()
        return jsonify({"msg": "booked", "appointment_id": appt.id}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg": "conflict"}), 409
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg": "server error", "error": str(e)}), 500


# fetch appointments for doctor
@appointment_bp.route("/api/appointment/list/doctor/<int:doctor_id>", methods=["GET"])
def list_doctor_appointments(doctor_id):

    appts = (
        Appointment.query.filter_by(doctor_id=doctor_id)
        .order_by(Appointment.date.desc())
        .all()
    )
    out = [
        {
            "id": a.id,
            "doctor_id": a.doctor_id,
            "patient_id": a.patient_id,
            "date": str(a.date),
            "time_slot": a.time_slot,
            "status": a.status,
        }
        for a in appts
    ]
    return jsonify(out), 200


# fetch appointments for patient
@appointment_bp.route("/api/appointment/list/patient/<int:patient_id>", methods=["GET"])
def list_patient_appointments(patient_id):
    appts = (
        Appointment.query.filter_by(patient_id=patient_id)
        .order_by(Appointment.date.desc())
        .all()
    )
    out = [
        {
            "id": a.id,
            "doctor_id": a.doctor_id,
            "patient_id": a.patient_id,
            "date": str(a.date),
            "time_slot": a.time_slot,
            "status": a.status,
        }
        for a in appts
    ]
    return jsonify(out), 200


@appointment_bp.route(
    "/api/appointment/delete/<int:appointment_id>", methods=["GET", "DELETE"]
)
def delete_appointment(appointment_id):

    appt = Appointment.query.get(appointment_id)
    if not appt:
        return jsonify({"msg": "appointment not found"}), 404

    avail = DoctorAvailability.query.filter_by(
        doctor_id=appt.doctor_id, date=appt.date, time_slot=appt.time_slot
    ).first()
    if avail:
        avail.is_booked = False
        # Keep this slot visible for future bookings after cancellation.
        avail.is_available = True

    add_audit_log(
        user_id=get_actor_user_id(default_user_id=appt.patient_id),
        action="delete_appointment",
        entity="Appointment",
        details=f"appointment_id={appt.id}, doctor_id={appt.doctor_id}, patient_id={appt.patient_id}, date={appt.date.isoformat()}, slot={appt.time_slot}",
    )

    db.session.delete(appt)
    db.session.commit()
    return jsonify({"msg": "deleted"}), 200
