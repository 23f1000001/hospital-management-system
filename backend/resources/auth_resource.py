from flask import Blueprint, request, jsonify
from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    # Development-only simple auth: direct email + password match.
    user = User.query.filter_by(email=email, password=password).first()
    if not user:
        return jsonify({"error": "Invalid email or password"}), 401

    role_names = [role.name for role in user.roles] if user.roles else []

    resp = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": role_names[0] if role_names else None,
        "roles": role_names,
    }

    return jsonify(resp), 200
