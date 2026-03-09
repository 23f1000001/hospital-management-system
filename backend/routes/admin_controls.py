from flask import Blueprint, request, jsonify
from models import *
import uuid
from decimal import Decimal, InvalidOperation
from datetime import date
from services.audit import add_audit_log, get_actor_user_id

admin_controls_bp = Blueprint("admin_controls_bp", __name__)


# get doctors
@admin_controls_bp.route("/api/admin/doctorinfo", methods=["GET"])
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
                "consult_fee": str(doc.consult_fee),
                "active": doc.active,
            }
        )
    return jsonify(doctor_list), 200


# add doctor
@admin_controls_bp.route("/api/admin/doctorinfo/add", methods=["POST"])
def add_doctor():
    data = request.get_json() or {}

    username = data.get("name")
    email = data.get("email")
    specialization_name = data.get("specialization")
    consult_fee_value = data.get("consult_fee")

    if (
        not username
        or not email
        or not specialization_name
        or consult_fee_value is None
    ):
        return (
            jsonify(
                {"error": "name, email, specialization and consult_fee are required"}
            ),
            400,
        )

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already exists"}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email already exists"}), 409

    try:
        consult_fee = Decimal(str(consult_fee_value))
    except (InvalidOperation, ValueError):
        return jsonify({"error": "consult_fee must be a valid number"}), 400

    specialization = Specialization.query.filter_by(name=specialization_name).first()
    if not specialization:
        specialization = Specialization(name=specialization_name)
        db.session.add(specialization)
        db.session.flush()

    user = User(
        username=username,
        email=email,
        password="changeme123",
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

    return (
        jsonify(
            {
                "msg": "doctor added",
                "doctor": {
                    "doctor_id": doctor.id,
                    "name": user.username,
                    "email": user.email,
                    "specialization": specialization.name,
                    "consult_fee": str(doctor.consult_fee),
                },
            }
        ),
        201,
    )


# delete doctor
@admin_controls_bp.route("/api/admin/doctorinfo/<int:doctor_id>", methods=["DELETE"])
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
    return jsonify({"msg": "doctor deleted"}), 200


# update doctor details
@admin_controls_bp.route("/api/admin/doctorinfo/<int:doctor_id>", methods=["PUT"])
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

    if doc.user and name:
        doc.user.username = name

    if doc.user and email:
        doc.user.email = email

    if consult_fee is not None:
        doc.consult_fee = consult_fee

    if specialization_name:
        specialization = Specialization.query.filter_by(
            name=specialization_name
        ).first()
        if not specialization:
            return jsonify({"error": "specialization not found"}), 400
        doc.specialization_id = specialization.id

    add_audit_log(
        user_id=get_actor_user_id(),
        action="update_doctor",
        entity="Doctor",
        details=f"doctor_id={doc.id}, name={doc.user.username if doc.user else None}, email={doc.user.email if doc.user else None}",
    )
    db.session.commit()
    return jsonify({"msg": "doctor updated"}), 200


# get users
@admin_controls_bp.route("/api/admin/userinfo", methods=["GET"])
def get_users():
    users = User.query.all()
    user_list = []
    for user in users:
        user_list.append(
            {
                "user_id": user.id,
                "username": user.username if user else None,
                "email": user.email if user else None,
            }
        )
    return jsonify(user_list), 200


# add user
@admin_controls_bp.route("/api/admin/userinfo/add", methods=["POST"])
def add_user():
    data = request.get_json() or {}
    username = data.get("name")
    email = data.get("email")

    if not username or not email:
        return jsonify({"error": "name and email are required"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already exists"}), 409

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "email already exists"}), 409

    user = User(
        username=username,
        email=email,
        password="changeme123",
        fs_uniquifier=str(uuid.uuid4()),
    )
    db.session.add(user)
    db.session.flush()

    add_audit_log(
        user_id=get_actor_user_id(),
        action="add_user",
        entity="User",
        details=f"user_id={user.id}, email={user.email}",
    )
    db.session.commit()

    return (
        jsonify(
            {
                "msg": "user added",
                "user": {
                    "user_id": user.id,
                    "username": user.username,
                    "email": user.email,
                },
            }
        ),
        201,
    )


# delete user
@admin_controls_bp.route("/api/admin/userinfo/<int:user_id>", methods=["DELETE"])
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
    return jsonify({"msg": "user deleted"}), 200


# update user details
@admin_controls_bp.route("/api/admin/userinfo/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "user not found"}), 404

    data = request.get_json() or {}

    # Name maps to the related User.username in this data model.
    name = data.get("name")
    email = data.get("email")

    if user and name:
        user.username = name

    if user and email:
        user.email = email

    add_audit_log(
        user_id=get_actor_user_id(),
        action="update_user",
        entity="User",
        details=f"user_id={user.id}, username={user.username}, email={user.email}",
    )
    db.session.commit()
    return jsonify({"msg": "user updated"}), 200


@admin_controls_bp.route("/api/admin/audit-logs", methods=["GET"])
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
            }
        ),
        200,
    )
