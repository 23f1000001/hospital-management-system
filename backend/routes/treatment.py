# backend/routes/treatment.py
from flask import Blueprint, request, jsonify
from extensions import cache
from models import db, Appointment, TreatmentRecord, Doctor
from sqlalchemy.exc import IntegrityError
from services.audit import add_audit_log, get_actor_user_id
from services.authz import require_roles

treatment_bp = Blueprint("treatment_bp", __name__)


@treatment_bp.route(
    "/api/treatment/view_treatment/<int:appointment_id>", methods=["GET"]
)
@require_roles("doctor", "patient", "admin")
@cache.cached(timeout=120)
def view_treatment_record(appointment_id):
    tr = TreatmentRecord.query.filter_by(appointment_id=appointment_id).first()
    if not tr:
        return jsonify({"msg": "treatment record not found"}), 404

    resp = {
        "treatment_id": tr.id,
        "appointment_id": tr.appointment_id,
        "doctor_id": tr.doctor_id,
        "diagnosis": tr.diagnosis,
        "prescriptions": tr.prescriptions,
        "notes": tr.notes,
    }
    return (
        jsonify(
            resp,
        ),
        200,
    )


@treatment_bp.route("/api/treatment/create/<int:appointment_id>", methods=["POST"])
@require_roles("doctor", "admin")
def create_treatment_for_appointment(appointment_id):

    appt = Appointment.query.get(appointment_id)
    if not appt:
        return jsonify({"msg": "appointment not found"}), 404

    if getattr(appt, "status", None) != "completed":
        return jsonify({"msg": "appointment not completed yet"}), 400

    data = request.get_json() or {}
    doctor_id = appt.doctor_id
    diagnosis = data.get("diagnosis")
    prescriptions = data.get("prescriptions")
    notes = data.get("notes")
    existing_tr = TreatmentRecord.query.filter_by(appointment_id=appointment_id).first()
    if existing_tr:
        return jsonify({"msg": "treatment record already exists"}), 400
    tr = TreatmentRecord(
        appointment_id=appointment_id,
        doctor_id=doctor_id,
        diagnosis=diagnosis,
        prescriptions=prescriptions,
        notes=notes,
    )
    db.session.add(tr)
    add_audit_log(
        user_id=get_actor_user_id(default_user_id=doctor_id),
        action="create_treatment",
        entity="TreatmentRecord",
        details=f"appointment_id={appointment_id}, doctor_id={doctor_id}",
    )
    try:
        db.session.commit()
        cache.clear()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg": "constraint conflict while creating treatment"}), 409
    return jsonify({"msg": "treatment recorded", "treatment_id": tr.id}), 201


@treatment_bp.route("/api/treatment/prescription/<int:appointment_id>", methods=["PUT"])
@require_roles("doctor", "admin")
def upsert_prescription_for_completed_appointment(appointment_id):
    appt = Appointment.query.get(appointment_id)
    if not appt:
        return jsonify({"msg": "appointment not found"}), 404

    if getattr(appt, "status", None) != "completed":
        return jsonify({"msg": "appointment not completed yet"}), 400

    data = request.get_json() or {}
    prescriptions = data.get("prescriptions")
    notes = data.get("notes")

    if not prescriptions:
        return jsonify({"msg": "prescriptions is required"}), 400

    tr = TreatmentRecord.query.filter_by(appointment_id=appointment_id).first()
    if tr:
        tr.prescriptions = prescriptions
        if notes is not None:
            tr.notes = notes
        add_audit_log(
            user_id=get_actor_user_id(default_user_id=appt.doctor_id),
            action="update_prescription",
            entity="TreatmentRecord",
            details=f"appointment_id={appointment_id}, treatment_id={tr.id}",
        )
        db.session.commit()
        cache.clear()
        return jsonify({"msg": "prescription updated", "treatment_id": tr.id}), 200

    tr = TreatmentRecord(
        appointment_id=appointment_id,
        doctor_id=appt.doctor_id,
        diagnosis=None,
        prescriptions=prescriptions,
        notes=notes,
    )
    db.session.add(tr)
    add_audit_log(
        user_id=get_actor_user_id(default_user_id=appt.doctor_id),
        action="add_prescription",
        entity="TreatmentRecord",
        details=f"appointment_id={appointment_id}, doctor_id={appt.doctor_id}",
    )
    try:
        db.session.commit()
        cache.clear()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"msg": "constraint conflict while saving prescription"}), 409

    return jsonify({"msg": "prescription added", "treatment_id": tr.id}), 201
