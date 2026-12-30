import os

from flask import Blueprint, jsonify, request, send_file
from extensions import cache
from sqlalchemy import func, or_

from models import (
    Appointment,
    Doctor,
    ExportJob,
    Patient,
    Specialization,
    TreatmentRecord,
    User,
    db,
)
from services.authz import enforce_ownership, enforce_roles

patient_bp = Blueprint("patient_bp", __name__)


@patient_bp.before_request
def _patient_role_guard():
    # Patients may look up any doctor, so doctor_id is not an ownership check here.
    return enforce_roles("patient", "admin") or enforce_ownership(skip=("doctor_id",))


# fetch selected doctor info for patient view
@patient_bp.route("/api/doctor/<int:doctor_id>/info", methods=["GET"])
@cache.cached(timeout=180)
def get_doctor_info(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404
    specialization_name = doc.specialization.name if doc.specialization else None
    return (
        jsonify(
            {
                "id": doc.id,
                "name": doc.user.username if doc.user else None,
                "specialization": specialization_name,
                "consult_fee": str(doc.consult_fee),
                "profile": doc.profile,
                "description": doc.description,
                "active": doc.active,
            }
        ),
        200,
    )


@patient_bp.route("/api/patient/by-user/<int:user_id>", methods=["GET"])
@cache.cached(timeout=180)
def get_patient_profile_by_user(user_id):
    patient = Patient.query.filter_by(user_id=user_id).first()
    if not patient:
        return jsonify({"msg": "patient profile not found for user"}), 404

    return jsonify({"patient_id": patient.id, "user_id": patient.user_id}), 200


@patient_bp.route("/api/patient/departments", methods=["GET"])
@cache.cached(timeout=300)
def get_departments():
    rows = (
        db.session.query(
            Specialization.name,
            func.count(Doctor.id).label("doctor_count"),
        )
        .outerjoin(Doctor, Doctor.specialization_id == Specialization.id)
        .group_by(Specialization.id, Specialization.name)
        .order_by(Specialization.name.asc())
        .all()
    )

    return (
        jsonify(
            [
                {
                    "name": row.name,
                    "doctor_count": int(row.doctor_count or 0),
                }
                for row in rows
            ]
        ),
        200,
    )


@patient_bp.route("/api/patient/doctors/search", methods=["GET"])
@cache.cached(timeout=120, query_string=True)
def search_doctors_for_patients():
    department = (request.args.get("department") or "").strip()
    q = (request.args.get("q") or "").strip()

    query = Doctor.query.join(User, User.id == Doctor.user_id).outerjoin(
        Specialization, Specialization.id == Doctor.specialization_id
    )

    if department:
        query = query.filter(Specialization.name == department)

    if q:
        like_q = f"%{q}%"
        query = query.filter(
            or_(
                User.username.ilike(like_q),
                User.email.ilike(like_q),
                Specialization.name.ilike(like_q),
            )
        )

    rows = query.order_by(User.username.asc()).all()

    return (
        jsonify(
            [
                {
                    "doctor_id": doc.id,
                    "name": doc.user.username if doc.user else None,
                    "email": doc.user.email if doc.user else None,
                    "specialization": doc.specialization.name if doc.specialization else None,
                    "profile": doc.profile,
                    "description": doc.description,
                    "consult_fee": str(doc.consult_fee),
                    "active": bool(doc.active),
                }
                for doc in rows
            ]
        ),
        200,
    )


@patient_bp.route("/api/patient/<int:patient_id>/dashboard/overview", methods=["GET"])
@cache.cached(timeout=90)
def patient_dashboard_overview(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"msg": "patient not found"}), 404

    departments = (
        db.session.query(
            Specialization.name,
            func.count(Doctor.id).label("doctor_count"),
        )
        .outerjoin(Doctor, Doctor.specialization_id == Specialization.id)
        .group_by(Specialization.id, Specialization.name)
        .order_by(Specialization.name.asc())
        .limit(6)
        .all()
    )

    upcoming = (
        Appointment.query.filter(
            Appointment.patient_id == patient_id,
            Appointment.status.in_(["booked", "scheduled"]),
        )
        .order_by(Appointment.date.asc(), Appointment.time_slot.asc())
        .limit(6)
        .all()
    )

    history_rows = (
        db.session.query(Appointment, TreatmentRecord)
        .outerjoin(TreatmentRecord, TreatmentRecord.appointment_id == Appointment.id)
        .filter(Appointment.patient_id == patient_id)
        .order_by(Appointment.date.desc(), Appointment.time_slot.desc())
        .limit(8)
        .all()
    )

    focus_doctor = None
    if upcoming:
        focus_doctor = Doctor.query.get(upcoming[0].doctor_id)
    if not focus_doctor:
        latest_appt = (
            Appointment.query.filter_by(patient_id=patient_id)
            .order_by(Appointment.date.desc(), Appointment.time_slot.desc())
            .first()
        )
        if latest_appt:
            focus_doctor = Doctor.query.get(latest_appt.doctor_id)

    return (
        jsonify(
            {
                "departments": [
                    {"name": row.name, "doctor_count": int(row.doctor_count or 0)}
                    for row in departments
                ],
                "upcoming_appointments": [
                    {
                        "appointment_id": appt.id,
                        "date": appt.date.isoformat() if appt.date else None,
                        "time_slot": appt.time_slot,
                        "status": appt.status,
                        "doctor_name": (
                            appt.doctor.user.username
                            if appt.doctor and appt.doctor.user
                            else None
                        ),
                    }
                    for appt in upcoming
                ],
                "doctor_details": (
                    {
                        "doctor_id": focus_doctor.id,
                        "name": focus_doctor.user.username if focus_doctor.user else None,
                        "specialization": (
                            focus_doctor.specialization.name
                            if focus_doctor.specialization
                            else None
                        ),
                        "profile": focus_doctor.profile,
                        "description": focus_doctor.description,
                    }
                    if focus_doctor
                    else None
                ),
                "history": [
                    {
                        "appointment_id": appt.id,
                        "date": appt.date.isoformat() if appt.date else None,
                        "doctor_name": (
                            appt.doctor.user.username
                            if appt.doctor and appt.doctor.user
                            else None
                        ),
                        "diagnosis": tr.diagnosis if tr else None,
                        "status": appt.status,
                    }
                    for appt, tr in history_rows
                ],
            }
        ),
        200,
    )


@patient_bp.route("/api/patient/<int:patient_id>/exports/treatments", methods=["POST"])
def trigger_treatment_export(patient_id):
    from tasks.export_tasks import export_patient_treatment_csv

    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"msg": "patient not found"}), 404

    job = ExportJob(user_id=patient.user_id, job_type="patient_treatment_csv", status="pending")
    db.session.add(job)
    db.session.commit()

    task = export_patient_treatment_csv.delay(job.id, patient_id)

    return (
        jsonify(
            {
                "msg": "export queued",
                "job_id": job.id,
                "task_id": task.id,
                "status": job.status,
            }
        ),
        202,
    )


@patient_bp.route("/api/exports/<int:job_id>", methods=["GET"])
def get_export_status(job_id):
    job = ExportJob.query.get(job_id)
    if not job:
        return jsonify({"msg": "export job not found"}), 404

    return (
        jsonify(
            {
                "job_id": job.id,
                "job_type": job.job_type,
                "status": job.status,
                "error": job.error,
                "finished_at": job.finished_at.isoformat() if job.finished_at else None,
                "download_url": f"/api/exports/{job.id}/download"
                if job.status == "completed"
                else None,
            }
        ),
        200,
    )


@patient_bp.route("/api/exports/<int:job_id>/download", methods=["GET"])
def download_export(job_id):
    job = ExportJob.query.get(job_id)
    if not job:
        return jsonify({"msg": "export job not found"}), 404

    if job.status != "completed":
        return jsonify({"msg": f"job is not completed (current status: {job.status})"}), 400

    if not job.file_path or not os.path.exists(job.file_path):
        return jsonify({"msg": "export file not found on server"}), 404

    return send_file(job.file_path, as_attachment=True, download_name=os.path.basename(job.file_path))
