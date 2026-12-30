from functools import wraps

from flask import jsonify, request
from flask_login import current_user, login_required

from models import Appointment, Doctor, ExportJob, Patient


def _current_user_roles():
    if not getattr(current_user, "is_authenticated", False):
        return set()
    return {str(role.name).lower() for role in (getattr(current_user, "roles", []) or [])}


def _has_any_allowed_role(allowed_roles):
    allowed = {str(role).lower() for role in allowed_roles}
    return bool(_current_user_roles() & allowed)


def require_roles(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if not _has_any_allowed_role(allowed_roles):
                return jsonify({"error": "forbidden"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def enforce_roles(*allowed_roles):
    if not current_user.is_authenticated:
        return jsonify({"error": "authentication required"}), 401

    if not _has_any_allowed_role(allowed_roles):
        return jsonify({"error": "forbidden"}), 403

    return None


def is_admin():
    return "admin" in _current_user_roles()


def _owns_patient(patient_id):
    return Patient.query.filter_by(id=patient_id, user_id=current_user.id).first() is not None


def _owns_doctor(doctor_id):
    return Doctor.query.filter_by(id=doctor_id, user_id=current_user.id).first() is not None


def _owns_appointment(appointment_id):
    appt = Appointment.query.get(appointment_id)
    # A missing appointment is left for the view to report as 404.
    return appt is None or _owns_patient(appt.patient_id) or _owns_doctor(appt.doctor_id)


def _owns_export(job_id):
    job = ExportJob.query.get(job_id)
    return job is None or job.user_id == current_user.id


_OWNERSHIP_CHECKS = {
    "patient_id": _owns_patient,
    "doctor_id": _owns_doctor,
    "appointment_id": _owns_appointment,
    "job_id": _owns_export,
    "user_id": lambda user_id: user_id == current_user.id,
}


def enforce_ownership(skip=()):
    """Check every id in the URL belongs to the signed-in user. Admins may see all.

    Runs before the view, so a cached response can never bypass it.
    """
    if is_admin():
        return None
    for name, value in (request.view_args or {}).items():
        check = _OWNERSHIP_CHECKS.get(name)
        if check and name not in skip and not check(value):
            return jsonify({"error": "forbidden"}), 403
    return None


def require_owner(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return enforce_ownership() or fn(*args, **kwargs)

    return wrapper


def can_act_for_patient(patient_id):
    return is_admin() or _owns_patient(patient_id)


def can_act_for_doctor(doctor_id):
    return is_admin() or _owns_doctor(doctor_id)
