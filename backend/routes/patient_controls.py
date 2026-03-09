from flask import Blueprint, jsonify
from models import Doctor, Patient

patient_bp = Blueprint("patient_bp", __name__)


# fetch selected doctor info for patient view
@patient_bp.route("/api/doctor/<int:doctor_id>/info", methods=["GET"])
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
                "active": doc.active,
            }
        ),
        200,
    )


@patient_bp.route("/api/patient/by-user/<int:user_id>", methods=["GET"])
def get_patient_profile_by_user(user_id):
    patient = Patient.query.filter_by(user_id=user_id).first()
    if not patient:
        return jsonify({"msg": "patient profile not found for user"}), 404

    return jsonify({"patient_id": patient.id, "user_id": patient.user_id}), 200
