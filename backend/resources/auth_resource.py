from flask import Blueprint, current_app, request, jsonify
from flask_login import current_user, login_required, login_user, logout_user
from flask_principal import AnonymousIdentity, Identity, identity_changed
from flask_security.utils import hash_password
from flask_security.utils import verify_password
import uuid

from models import Doctor, Patient, Role, User
from extensions import db

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _serialize_user(user):
    role_names = [role.name for role in user.roles] if user.roles else []
    doctor_details = Doctor.query.filter_by(user_id=user.id).first()
    patient_details = Patient.query.filter_by(user_id=user.id).first()

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": role_names[0] if role_names else None,
        "roles": role_names,
        "doctor_id": doctor_details.id if doctor_details else None,
        "patient_id": patient_details.id if patient_details else None,
    }


@auth_bp.route("/register", methods=["POST"])
def register_patient():
    data = request.get_json() or {}

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()

    if not username or not email or not password:
        return jsonify({"error": "username, email and password are required"}), 400

    if len(password) < 6:
        return jsonify({"error": "password must be at least 6 characters"}), 400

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
        contact_number=(data.get("contact_number") or "").strip() or None,
        address=(data.get("address") or "").strip() or None,
        gender=(data.get("gender") or "").strip() or None,
    )
    db.session.add(patient)
    db.session.commit()

    return (
        jsonify(
            {
                "msg": "patient registered successfully",
                "user": _serialize_user(user),
            }
        ),
        201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip()
    password = (data.get("password") or "").strip()
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        user = User.query.filter_by(username=email).first()
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401

    stored_password = user.password or ""
    is_valid = False
    try:
        is_valid = verify_password(password, stored_password)
    except Exception:
        is_valid = False

    # Backward compatibility: allow old plaintext passwords once,
    # then migrate them to hashed format on successful login.
    if not is_valid and stored_password == password:
        is_valid = True
        user.password = hash_password(password)
        db.session.add(user)
        db.session.commit()

    if not is_valid:
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.active:
        return jsonify({"error": "User is inactive"}), 403

    login_user(user, remember=False)
    identity_changed.send(current_app._get_current_object(), identity=Identity(user.id))

    return jsonify(_serialize_user(user)), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    identity_changed.send(
        current_app._get_current_object(), identity=AnonymousIdentity()
    )
    return jsonify({"msg": "logged out"}), 200


@auth_bp.route("/me", methods=["GET"])
def current_session_user():
    if not current_user.is_authenticated:
        return jsonify({"error": "authentication required"}), 401

    return jsonify(_serialize_user(current_user)), 200