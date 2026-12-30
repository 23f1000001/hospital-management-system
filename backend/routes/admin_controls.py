from flask import Blueprint, request, jsonify, current_app
from extensions import cache
from sqlalchemy import func, or_
from models import *
import secrets
import uuid
from decimal import Decimal, InvalidOperation
from datetime import date
from flask_security.utils import hash_password
from services.audit import add_audit_log, get_actor_user_id
from services.authz import enforce_roles, require_roles
from services.notifications import send_email


admin_controls_bp = Blueprint("admin_controls_bp", __name__)


@admin_controls_bp.before_request
def _admin_role_guard():
    return enforce_roles("admin")


# get doctors
@admin_controls_bp.route("/api/admin/doctorinfo", methods=["GET"])
@require_roles("admin")
@cache.cached(timeout=180)
def get_doctors():
    doctors = Doctor.query.all()
    doctor_list = []
    for doc in doctors:
        specialization_name = doc.specialization.name if doc.specialization else None
        doctor_list.append(
            {
                "doctor_id": doc.id,
                "username": doc.user.username if doc.user else None,
                "name": doc.user.username if doc.user else None,
                "email": doc.user.email if doc.user else None,
                "specialization": specialization_name,
                "profile": doc.profile,
                "description": doc.description,
                "consult_fee": str(doc.consult_fee),
                "active": doc.active,
            }
        )
    return jsonify(doctor_list), 200


# add doctor
@admin_controls_bp.route("/api/admin/doctorinfo/add", methods=["POST"])
@require_roles("admin")
def add_doctor():
    data = request.get_json() or {}

    username = (data.get("name") or data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    specialization_name = (data.get("specialization") or "").strip()
    consult_fee_value = data.get("consult_fee")
    profile = (data.get("profile") or "").strip() or None
    description = (data.get("description") or "").strip() or None

    if (
        not username
        or not email
        or not specialization_name
        or consult_fee_value is None
    ):
        return (
            jsonify(
                {
                    "error": "name, email, specialization and consult_fee are required"
                }
            ),
            400,
        )

    if "@" not in email:
        return jsonify({"error": "email must be valid"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already exists"}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email already exists"}), 409

    try:
        consult_fee = Decimal(str(consult_fee_value))
    except (InvalidOperation, ValueError):
        return jsonify({"error": "consult_fee must be a valid number"}), 400

    if consult_fee < 0:
        return jsonify({"error": "consult_fee cannot be negative"}), 400

    specialization = Specialization.query.filter_by(name=specialization_name).first()
    if not specialization:
        specialization = Specialization(name=specialization_name)
        db.session.add(specialization)
        db.session.flush()

    # Shown to the admin once in the response; only the hash is stored.
    temporary_password = secrets.token_urlsafe(9)
    user = User(
        username=username,
        email=email,
        password=hash_password(temporary_password),
        fs_uniquifier=str(uuid.uuid4()),
    )

    doctor_role = Role.query.filter_by(name="doctor").first()
    if doctor_role:
        user.roles.append(doctor_role)

    db.session.add(user)
    db.session.flush()

    doctor = Doctor(
        user_id=user.id,
        specialization_id=specialization.id,
        profile=profile,
        description=description,
        consult_fee=consult_fee,
        active=True,
    )
    db.session.add(doctor)
    db.session.flush()

    add_audit_log(
        user_id=get_actor_user_id(),
        action="add_doctor",
        entity="Doctor",
        details=f"doctor_id={doctor.id}, user_id={user.id}, email={user.email}",
    )
    db.session.commit()
    cache.clear()

    return (
        jsonify(
            {
                "msg": "doctor added",
                "temporary_password": temporary_password,
                "doctor": {
                    "doctor_id": doctor.id,
                    "name": user.username,
                    "email": user.email,
                    "specialization": specialization.name,
                    "profile": doctor.profile,
                    "description": doctor.description,
                    "consult_fee": str(doctor.consult_fee),
                },
            }
        ),
        201,
    )


# delete doctor
@admin_controls_bp.route("/api/admin/doctorinfo/<int:doctor_id>", methods=["DELETE"])
@require_roles("admin")
def delete_doctor(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"msg": "doctor not found"}), 404

    add_audit_log(
        user_id=get_actor_user_id(),
        action="delete_doctor",
        entity="Doctor",
        details=f"doctor_id={doc.id}, user_id={doc.user_id}",
    )
    db.session.delete(doc)
    db.session.commit()
    cache.clear()
    return jsonify({"msg": "doctor deleted"}), 200


# update doctor details
@admin_controls_bp.route("/api/admin/doctorinfo/<int:doctor_id>", methods=["PUT"])
@require_roles("admin")
def update_doctor(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"error": "doctor not found"}), 404

    data = request.get_json() or {}

    # Name maps to the related User.username in this data model.
    name = data.get("name")
    email = data.get("email")
    consult_fee = data.get("consult_fee")
    specialization_name = data.get("specialization")
    profile = data.get("profile")
    description = data.get("description")

    if doc.user and name:
        next_name = str(name).strip()
        if not next_name:
            return jsonify({"error": "name cannot be empty"}), 400
        name_conflict = User.query.filter(
            User.username == next_name,
            User.id != doc.user_id,
        ).first()
        if name_conflict:
            return jsonify({"error": "username already exists"}), 409
        doc.user.username = next_name

    if doc.user and email:
        next_email = str(email).strip().lower()
        if "@" not in next_email:
            return jsonify({"error": "email must be valid"}), 400
        email_conflict = User.query.filter(
            User.email == next_email,
            User.id != doc.user_id,
        ).first()
        if email_conflict:
            return jsonify({"error": "email already exists"}), 409
        doc.user.email = next_email

    if consult_fee is not None:
        try:
            parsed_fee = Decimal(str(consult_fee))
        except (InvalidOperation, ValueError):
            return jsonify({"error": "consult_fee must be a valid number"}), 400
        if parsed_fee < 0:
            return jsonify({"error": "consult_fee cannot be negative"}), 400
        doc.consult_fee = parsed_fee

    if profile is not None:
        doc.profile = str(profile).strip() or None

    if description is not None:
        doc.description = str(description).strip() or None

    if specialization_name is not None:
        normalized_specialization = str(specialization_name).strip()
        if not normalized_specialization:
            return jsonify({"error": "specialization cannot be empty"}), 400
        specialization = Specialization.query.filter_by(
            name=normalized_specialization
        ).first()
        if not specialization:
            specialization = Specialization(name=normalized_specialization)
            db.session.add(specialization)
            db.session.flush()
        doc.specialization_id = specialization.id

    add_audit_log(
        user_id=get_actor_user_id(),
        action="update_doctor",
        entity="Doctor",
        details=f"doctor_id={doc.id}, name={doc.user.username if doc.user else None}, email={doc.user.email if doc.user else None}",
    )
    db.session.commit()
    cache.clear()
    return jsonify({"msg": "doctor updated"}), 200


# get users
@admin_controls_bp.route("/api/admin/userinfo", methods=["GET"])
@require_roles("admin")
@cache.cached(timeout=180)
def get_users():
    users = User.query.all()
    user_list = []
    for user in users:
        patient = Patient.query.filter_by(user_id=user.id).first()
        role_names = [r.name for r in (user.roles or [])]
        user_list.append(
            {
                "user_id": user.id,
                "username": user.username if user else None,
                "email": user.email if user else None,
                "role": role_names[0] if role_names else None,
                "roles": role_names,
                "patient_id": patient.id if patient else None,
                "contact_number": patient.contact_number if patient else None,
                "address": patient.address if patient else None,
                "gender": patient.gender if patient else None,
                "dob": patient.dob.isoformat() if patient and patient.dob else None,
            }
        )
    return jsonify(user_list), 200


# add user
@admin_controls_bp.route("/api/admin/userinfo/add", methods=["POST"])
@require_roles("admin")
def add_user():
    data = request.get_json() or {}
    username = (data.get("name") or data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()
    contact_number = (data.get("contact_number") or "").strip() or None
    address = (data.get("address") or "").strip() or None
    gender = (data.get("gender") or "").strip().lower() or None
    dob_raw = (data.get("dob") or "").strip()

    if not username or not email or not password:
        return jsonify({"error": "name, email and password are required"}), 400

    if "@" not in email:
        return jsonify({"error": "email must be valid"}), 400

    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400

    allowed_genders = {"male", "female", "other"}
    if gender and gender not in allowed_genders:
        return jsonify({"error": "gender must be male, female or other"}), 400

    dob = None
    if dob_raw:
        try:
            dob = date.fromisoformat(dob_raw)
        except ValueError:
            return jsonify({"error": "dob must be in YYYY-MM-DD format"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already exists"}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email already exists"}), 409

    patient_role = Role.query.filter_by(name="patient").first()
    if not patient_role:
        patient_role = Role(name="patient", description="Patient user")
        db.session.add(patient_role)
        db.session.flush()

    user = User(
        username=username,
        email=email,
        password=hash_password(password),
        fs_uniquifier=str(uuid.uuid4()),
        active=True,
    )
    user.roles.append(patient_role)
    db.session.add(user)
    db.session.flush()

    patient = Patient(
        user_id=user.id,
        contact_number=contact_number,
        address=address,
        gender=gender,
        dob=dob,
    )
    db.session.add(patient)
    db.session.flush()

    add_audit_log(
        user_id=get_actor_user_id(),
        action="add_user",
        entity="User",
        details=f"user_id={user.id}, patient_id={patient.id}, email={user.email}",
    )
    db.session.commit()
    cache.clear()

    return (
        jsonify(
            {
                "msg": "user added",
                "user": {
                    "user_id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "patient_id": patient.id,
                },
            }
        ),
        201,
    )


# delete user
@admin_controls_bp.route("/api/admin/userinfo/<int:user_id>", methods=["DELETE"])
@require_roles("admin")
def delete_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"msg": "user not found"}), 404

    add_audit_log(
        user_id=get_actor_user_id(),
        action="delete_user",
        entity="User",
        details=f"user_id={user.id}, email={user.email}",
    )
    db.session.delete(user)
    db.session.commit()
    cache.clear()
    return jsonify({"msg": "user deleted"}), 200


# update user details
@admin_controls_bp.route("/api/admin/userinfo/<int:user_id>", methods=["PUT"])
@require_roles("admin")
def update_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "user not found"}), 404

    data = request.get_json() or {}

    # Name maps to the related User.username in this data model.
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    contact_number = data.get("contact_number")
    address = data.get("address")
    gender = data.get("gender")
    dob_raw = data.get("dob")

    if user and name:
        next_name = str(name).strip()
        if not next_name:
            return jsonify({"error": "name cannot be empty"}), 400
        name_conflict = User.query.filter(
            User.username == next_name,
            User.id != user.id,
        ).first()
        if name_conflict:
            return jsonify({"error": "username already exists"}), 409
        user.username = next_name

    if user and email:
        next_email = str(email).strip().lower()
        if not next_email or "@" not in next_email:
            return jsonify({"error": "email must be valid"}), 400
        email_conflict = User.query.filter(
            User.email == next_email,
            User.id != user.id,
        ).first()
        if email_conflict:
            return jsonify({"error": "email already exists"}), 409
        user.email = next_email

    if password is not None:
        next_password = str(password).strip()
        if next_password and len(next_password) < 6:
            return jsonify({"error": "password must be at least 6 characters"}), 400
        if next_password:
            user.password = hash_password(next_password)

    update_patient_details = any(
        key in data for key in ["contact_number", "address", "gender", "dob"]
    )
    if update_patient_details:
        patient = Patient.query.filter_by(user_id=user.id).first()
        if not patient:
            patient = Patient(user_id=user.id)
            db.session.add(patient)
            patient_role = Role.query.filter_by(name="patient").first()
            if not patient_role:
                patient_role = Role(name="patient", description="Patient user")
                db.session.add(patient_role)
                db.session.flush()
            if patient_role not in (user.roles or []):
                user.roles.append(patient_role)

        if contact_number is not None:
            patient.contact_number = str(contact_number).strip() or None

        if address is not None:
            patient.address = str(address).strip() or None

        if gender is not None:
            next_gender = str(gender).strip().lower()
            if next_gender and next_gender not in {"male", "female", "other"}:
                return jsonify({"error": "gender must be male, female or other"}), 400
            patient.gender = next_gender or None

        if dob_raw is not None:
            next_dob_raw = str(dob_raw).strip()
            if not next_dob_raw:
                patient.dob = None
            else:
                try:
                    patient.dob = date.fromisoformat(next_dob_raw)
                except ValueError:
                    return jsonify({"error": "dob must be in YYYY-MM-DD format"}), 400

    add_audit_log(
        user_id=get_actor_user_id(),
        action="update_user",
        entity="User",
        details=f"user_id={user.id}, username={user.username}, email={user.email}",
    )
    db.session.commit()
    cache.clear()
    return jsonify({"msg": "user updated"}), 200


@admin_controls_bp.route("/api/admin/dashboard/overview", methods=["GET"])
@require_roles("admin")
@cache.cached(timeout=90)
def admin_dashboard_overview():
    users_count = User.query.count()
    doctors_count = Doctor.query.count()
    patients_count = Patient.query.count()
    departments_count = Specialization.query.count()

    upcoming_rows = (
        Appointment.query.filter(Appointment.status.in_(["booked", "scheduled"]))
        .order_by(Appointment.date.asc(), Appointment.time_slot.asc())
        .limit(6)
        .all()
    )

    recent_history = (
        db.session.query(Appointment, TreatmentRecord)
        .outerjoin(TreatmentRecord, TreatmentRecord.appointment_id == Appointment.id)
        .order_by(Appointment.date.desc(), Appointment.time_slot.desc())
        .limit(6)
        .all()
    )

    return (
        jsonify(
            {
                "stats": {
                    "users": users_count,
                    "doctors": doctors_count,
                    "patients": patients_count,
                    "departments": departments_count,
                },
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
                        "patient_name": (
                            appt.patient.user.username
                            if appt.patient and appt.patient.user
                            else None
                        ),
                    }
                    for appt in upcoming_rows
                ],
                "recent_history": [
                    {
                        "appointment_id": appt.id,
                        "patient_name": (
                            appt.patient.user.username
                            if appt.patient and appt.patient.user
                            else None
                        ),
                        "doctor_name": (
                            appt.doctor.user.username
                            if appt.doctor and appt.doctor.user
                            else None
                        ),
                        "diagnosis": tr.diagnosis if tr else None,
                        "date": appt.date.isoformat() if appt.date else None,
                    }
                    for appt, tr in recent_history
                ],
            }
        ),
        200,
    )


@admin_controls_bp.route("/api/admin/patients/search", methods=["GET"])
@require_roles("admin")
@cache.cached(timeout=120, query_string=True)
def admin_search_patients():
    q = (request.args.get("q") or "").strip()

    query = Patient.query.join(User, User.id == Patient.user_id)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            or_(
                User.username.ilike(like_q),
                User.email.ilike(like_q),
                func.cast(Patient.id, db.String).ilike(like_q),
                func.cast(Patient.user_id, db.String).ilike(like_q),
            )
        )

    rows = query.order_by(User.username.asc()).all()

    return (
        jsonify(
            [
                {
                    "patient_id": p.id,
                    "user_id": p.user_id,
                    "username": p.user.username if p.user else None,
                    "email": p.user.email if p.user else None,
                    "contact_number": p.contact_number,
                    "gender": p.gender,
                    "dob": p.dob.isoformat() if p.dob else None,
                }
                for p in rows
            ]
        ),
        200,
    )


@admin_controls_bp.route("/api/admin/patient/<int:patient_id>/history", methods=["GET"])
@require_roles("admin")
@cache.cached(timeout=90)
def admin_patient_history(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({"error": "patient not found"}), 404

    rows = (
        Appointment.query.filter_by(patient_id=patient_id)
        .order_by(Appointment.date.desc(), Appointment.time_slot.desc())
        .all()
    )

    history = []
    for appt in rows:
        treatment = TreatmentRecord.query.filter_by(appointment_id=appt.id).first()
        history.append(
            {
                "appointment_id": appt.id,
                "date": appt.date.isoformat() if appt.date else None,
                "time_slot": appt.time_slot,
                "status": appt.status,
                "doctor_id": appt.doctor_id,
                "doctor_name": appt.doctor.user.username if appt.doctor and appt.doctor.user else None,
                "doctor_specialization": (
                    appt.doctor.specialization.name
                    if appt.doctor and appt.doctor.specialization
                    else None
                ),
                "diagnosis": treatment.diagnosis if treatment else None,
                "prescriptions": treatment.prescriptions if treatment else None,
                "notes": treatment.notes if treatment else None,
            }
        )

    return (
        jsonify(
            {
                "patient": {
                    "patient_id": patient.id,
                    "user_id": patient.user_id,
                    "username": patient.user.username if patient.user else None,
                    "email": patient.user.email if patient.user else None,
                    "contact_number": patient.contact_number,
                    "gender": patient.gender,
                    "dob": patient.dob.isoformat() if patient.dob else None,
                },
                "history": history,
            }
        ),
        200,
    )


@admin_controls_bp.route("/api/admin/audit-logs", methods=["GET"])
@require_roles("admin")
@cache.cached(timeout=60, query_string=True)
def get_audit_logs():
    action = request.args.get("action")
    entity = request.args.get("entity")
    try:
        limit = int(request.args.get("limit", 200))
    except ValueError:
        return jsonify({"error": "limit must be an integer"}), 400

    limit = max(1, min(limit, 1000))

    query = AuditLog.query
    if action:
        query = query.filter(AuditLog.action == action)
    if entity:
        query = query.filter(AuditLog.entity == entity)

    rows = query.order_by(AuditLog.created_at.desc()).limit(limit).all()

    out = []
    for row in rows:
        out.append(
            {
                "id": row.id,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "user_id": row.user_id,
                "username": row.user.username if row.user else None,
                "action": row.action,
                "entity": row.entity,
                "details": row.details,
            }
        )

    return jsonify(out), 200


@admin_controls_bp.route("/api/admin/jobs/daily-reminders/run", methods=["POST"])
def run_daily_reminders_now():
    from tasks.scheduled_tasks import send_daily_visit_reminders

    task = send_daily_visit_reminders.delay()
    return (
        jsonify(
            {
                "msg": "daily reminders job queued",
                "task_id": task.id,
            }
        ),
        202,
    )


@admin_controls_bp.route("/api/admin/jobs/monthly-report/run", methods=["POST"])
def run_monthly_report_now():
    from tasks.scheduled_tasks import send_monthly_doctor_activity_reports

    payload = request.get_json(silent=True) or {}
    year = payload.get("year")
    month = payload.get("month")

    task = send_monthly_doctor_activity_reports.delay(year=year, month=month)
    return (
        jsonify(
            {
                "msg": "monthly doctor activity report job queued",
                "task_id": task.id,
                "year": year,
                "month": month,
            }
        ),
        202,
    )


@admin_controls_bp.route("/api/admin/jobs/notifications/test", methods=["POST"])
@require_roles("admin")
def run_notification_test_now():
    payload = request.get_json(silent=True) or {}
    email_to = (
        (payload.get("email_to") or "").strip()
        or current_app.config.get("ALERT_TEST_EMAIL_TO")
    )

    email_ok = False
    email_error = "email_to missing and ALERT_TEST_EMAIL_TO not configured"
    if email_to:
        email_ok, email_error = send_email(
            subject="HMS Notification Test",
            html_body="<p>This is a test email from HMS notifications.</p>",
            to_email=email_to,
        )

    return (
        jsonify(
            {
                "email_to": email_to,
                "email": {"ok": email_ok, "error": email_error},
            }
        ),
        200,
    )


def month_start_from_param(month_str):
    """
    Parse YYYY-MM and return the first date of that month.
    Defaults to current month when no value is provided.
    """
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


@admin_controls_bp.route("/api/admin/doctor-payments/summary", methods=["GET"])
@cache.cached(timeout=120, query_string=True)
def doctor_payments_summary():
    month_str = request.args.get("month")
    doctor_id = request.args.get("doctor_id")

    try:
        month_start = month_start_from_param(month_str)
    except ValueError:
        return jsonify({"error": "month must be in YYYY-MM format"}), 400

    month_end = next_month_start(month_start)

    query = Doctor.query
    if doctor_id:
        query = query.filter(Doctor.id == int(doctor_id))

    doctors = query.all()
    out = []

    for doc in doctors:
        completed_count = Appointment.query.filter(
            Appointment.doctor_id == doc.id,
            Appointment.status == "completed",
            Appointment.date >= month_start,
            Appointment.date < month_end,
        ).count()

        consult_fee = Decimal(str(doc.consult_fee or 0))
        estimated_revenue = consult_fee * Decimal(completed_count)

        latest_report = (
            DoctorReport.query.filter(
                DoctorReport.doctor_id == doc.id, DoctorReport.month == month_start
            )
            .order_by(DoctorReport.created_at.desc())
            .first()
        )

        out.append(
            {
                "doctor_id": doc.id,
                "doctor_name": doc.user.username if doc.user else None,
                "specialization": (
                    doc.specialization.name if doc.specialization else None
                ),
                "month": month_start.strftime("%Y-%m"),
                "consult_fee": str(consult_fee),
                "completed_appointments": completed_count,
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
        )

    return jsonify(out), 200


@admin_controls_bp.route(
    "/api/admin/doctor-payments/history/<int:doctor_id>", methods=["GET"]
)
@cache.cached(timeout=120)
def doctor_payments_history(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"error": "doctor not found"}), 404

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
                "doctor_id": r.doctor_id,
                "doctor_name": doc.user.username if doc.user else None,
                "month": r.month.strftime("%Y-%m") if r.month else None,
                "total_appointments": r.total_appointments,
                "total_revenue": str(r.total_revenue),
                "generated_path": r.generated_path,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )

    return jsonify(out), 200


@admin_controls_bp.route(
    "/api/admin/doctor-payments/generate/<int:doctor_id>", methods=["POST"]
)
def generate_doctor_payment_report(doctor_id):
    doc = Doctor.query.get(doctor_id)
    if not doc:
        return jsonify({"error": "doctor not found"}), 404

    data = request.get_json() or {}
    month_str = data.get("month")

    try:
        month_start = month_start_from_param(month_str)
    except ValueError:
        return jsonify({"error": "month must be in YYYY-MM format"}), 400

    month_end = next_month_start(month_start)

    completed_count = Appointment.query.filter(
        Appointment.doctor_id == doc.id,
        Appointment.status == "completed",
        Appointment.date >= month_start,
        Appointment.date < month_end,
    ).count()

    consult_fee = Decimal(str(doc.consult_fee or 0))
    total_revenue = consult_fee * Decimal(completed_count)

    report = DoctorReport.query.filter_by(doctor_id=doc.id, month=month_start).first()
    if report:
        report.total_appointments = completed_count
        report.total_revenue = total_revenue
    else:
        report = DoctorReport(
            doctor_id=doc.id,
            month=month_start,
            total_appointments=completed_count,
            total_revenue=total_revenue,
            generated_path=None,
        )
        db.session.add(report)

    add_audit_log(
        user_id=get_actor_user_id(),
        action="generate_doctor_payment_report",
        entity="DoctorReport",
        details=f"doctor_id={doc.id}, month={month_start.strftime('%Y-%m')}, completed={completed_count}, total_revenue={total_revenue}",
    )

    db.session.commit()
    cache.clear()

    alert_recipient = current_app.config.get("ALERT_TEST_EMAIL_TO") or (
        doc.user.email if doc.user else None
    )
    email_ok = False
    email_error = None
    if alert_recipient:
        email_ok, email_error = send_email(
            subject="HMS Doctor Payment Report Generated",
            html_body=(
                "<h3>Doctor Payment Report Generated</h3>"
                f"<p>Doctor: <b>{doc.user.username if doc.user else doc.id}</b></p>"
                f"<p>Month: <b>{month_start.strftime('%Y-%m')}</b></p>"
                f"<p>Completed Appointments: <b>{completed_count}</b></p>"
                f"<p>Estimated Revenue: <b>{total_revenue}</b></p>"
            ),
            to_email=alert_recipient,
        )

    return (
        jsonify(
            {
                "msg": "doctor payment report saved",
                "report": {
                    "report_id": report.id,
                    "doctor_id": report.doctor_id,
                    "month": report.month.strftime("%Y-%m"),
                    "total_appointments": report.total_appointments,
                    "total_revenue": str(report.total_revenue),
                },
                "notification": {
                    "recipient": alert_recipient,
                    "email_ok": email_ok,
                    "email_error": email_error,
                },
            }
        ),
        200,
    )
