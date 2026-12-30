# backend/routes/appointment.py
from flask import Blueprint, request, jsonify, current_app
from extensions import cache
from models import db, Doctor, Patient, DoctorAvailability, Appointment
from sqlalchemy.exc import IntegrityError
from datetime import date
from services.audit import add_audit_log, get_actor_user_id
from services.authz import can_act_for_patient, require_owner, require_roles
from services.notifications import send_email

appointment_bp = Blueprint("appointment_bp", __name__)

#book slot for patient
@appointment_bp.route("/api/appointment/book", methods=["POST"])
@require_roles("patient", "admin")
def book_appointment():
    data = request.get_json() or {} 
    
    for each in ("doctor_id","patient_id", "time_slot", "date"):
        if not data.get(each): #check each field
            return jsonify({"msg": f"missing {each} key"}), 400
        
    doctor_id = int(data["doctor_id"])
    patient_id = int(data["patient_id"])
    try:
        date_obj = date.fromisoformat(data["date"])
    except ValueError:
        return jsonify({"error": "invalid date format, expected YYYY-MM-DD"}), 400
    time_slot = str(data["time_slot"])

    if not can_act_for_patient(patient_id):
        return jsonify({"error": "forbidden"}), 403

    if not Doctor.query.get(doctor_id):
        return jsonify({"msg":"doctor not found"}), 404
    if not Patient.query.get(patient_id):
        return jsonify({"msg":"Patient not found"}), 404
    
    avail = DoctorAvailability.query.filter_by(
        doctor_id=doctor_id, date=date_obj, time_slot=time_slot).first()
    
    if not avail or not avail.is_available:
        return jsonify({"msg":"Slot not available"}), 400
    if avail.is_booked:
        return jsonify({"msg":"Slot is already booked"}), 409
    
    booked_appt = Appointment.query.filter_by(doctor_id=doctor_id, patient_id=patient_id,
                                              date=date_obj, time_slot=time_slot).first()
    
    if booked_appt:
        return jsonify({"msg":"already booked", "appointment_id": booked_appt.id}), 409
    
    appt = Appointment(
        doctor_id = doctor_id,
        patient_id = patient_id,
        date = date_obj,
        time_slot = time_slot
    )

    db.session.add(appt)
    avail.is_booked = True
    db.session.add(avail)
    
    add_audit_log(
        user_id = get_actor_user_id(),
        action = "Booked Appointment",
        entity = "Appointment",
        details = f"doctor id: {doctor_id}, patient id: {patient_id}, date: {date_obj}, timeslot: {time_slot}"
        )
    try: 
        db.session.commit()
        cache.clear()

        # Dev-mode behavior: send immediate reminder for same-day bookings.
        if date_obj == date.today():
            patient_user = appt.patient.user if appt.patient else None
            doctor_user = appt.doctor.user if appt.doctor else None
            recipient = current_app.config.get("ALERT_TEST_EMAIL_TO") or (
                patient_user.email if patient_user else None
            )
            if recipient:
                send_email(
                    subject="HMS Same-Day Booking Alert",
                    html_body=(
                        "<h3>Same-Day Appointment Booked</h3>"
                        f"<p>Patient: <b>{patient_user.username if patient_user else appt.patient_id}</b></p>"
                        f"<p>Date: <b>{date_obj.isoformat()}</b></p>"
                        f"<p>Slot: <b>{time_slot}</b></p>"
                        f"<p>Doctor: <b>{doctor_user.username if doctor_user else doctor_id}</b></p>"
                    ),
                    to_email=recipient,
                )

        return jsonify({"msg": "booked", "appointment_id": appt.id}), 201
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg":"conflict"}), 409
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg":"server error", "error":str(e)}), 500
    
#fetch appointments for doctor dash
@appointment_bp.route("/api/appointment/list/doctor/<int:doctor_id>", methods=["GET"])
@require_roles("doctor", "admin")
@require_owner
@cache.cached(timeout=120)
def list_appointments_for_doc(doctor_id):
    
    appts = Appointment.query.filter_by(doctor_id=doctor_id).order_by(Appointment.date.desc()).all()

    list_of_appts = []

    for appt in appts:
        
        appt_dict = {
            "id": appt.id,
            "doctor_id": appt.doctor_id,
            "patient_id": appt.patient_id,
            "patient_name": appt.patient.user.username if appt.patient and appt.patient.user else None,
            "patient_email": appt.patient.user.email if appt.patient and appt.patient.user else None,
            "date": str(appt.date),
            "time_slot": appt.time_slot,
            "status": appt.status
        }

        list_of_appts.append(appt_dict)
    
    return jsonify(list_of_appts), 200

#fetch appts for patient dash
@appointment_bp.route("/api/appointment/list/patient/<int:patient_id>", methods=["GET"])
@require_roles("patient", "admin")
@require_owner
@cache.cached(timeout=120)
def list_appointments_for_patient(patient_id):

    appts = Appointment.query.filter_by(patient_id=patient_id).order_by(Appointment.date.desc()).all()

    list_of_appts = []

    for appt in appts:
        
        appt_dict = {
            "id": appt.id,
            "doctor_id": appt.doctor_id,
            "patient_id": appt.patient_id,
            "doctor_name": appt.doctor.user.username if appt.doctor and appt.doctor.user else None,
            "doctor_email": appt.doctor.user.email if appt.doctor and appt.doctor.user else None,
            "doctor_specialization": (
                appt.doctor.specialization.name if appt.doctor and appt.doctor.specialization else None
            ),
            "doctor_consult_fee": str(appt.doctor.consult_fee) if appt.doctor else None,
            "date": str(appt.date),
            "time_slot": appt.time_slot,
            "status": appt.status
        }

        list_of_appts.append(appt_dict)
    
    return jsonify(list_of_appts), 200

#delete appointment
@appointment_bp.route("/api/appointment/delete/<int:appointment_id>", methods=["DELETE"])
@require_roles("patient", "admin")
@require_owner
def deleteAppointment(appointment_id):
    appt = Appointment.query.get(appointment_id)

    if not appt:
        return jsonify({"msg": "appointment not found"}), 404

    avail = DoctorAvailability.query.filter_by(doctor_id=appt.doctor_id, date=appt.date, time_slot=appt.time_slot).first()
    
    if avail:
        avail.is_booked = False
        avail.is_available = True

    add_audit_log(
        user_id = get_actor_user_id(),
        action = "Deleted Appointment",
        entity = "Appointment",
        details = f"patient id: {appt.patient_id}, appointment id: {appt.id}"
    )

    try: 
        db.session.delete(appt)
        db.session.commit()
        cache.clear()
        return jsonify({"msg": "deleted"}), 200
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg":"conflict"}), 409
    except Exception as e:
        db.session.rollback()
        return jsonify({"msg":"server error", "error":str(e)}), 500
    