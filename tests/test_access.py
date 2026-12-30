import pytest
from models import AuditLog, User


def test_stored_hash_is_not_accepted_as_password(app):
    with app.app_context():
        stored = User.query.filter_by(email="patient@example.com").first().password
    response = app.test_client().post(
        "/auth/login", json={"email": "patient@example.com", "password": stored}
    )
    assert response.status_code == 401


def test_anonymous_is_rejected(app):
    assert app.test_client().get("/api/patient/1/dashboard/overview").status_code == 401


@pytest.mark.parametrize("path", [
    "/api/patient/{pid}/dashboard/overview",
    "/api/appointment/list/patient/{pid}",
    "/api/patient/by-user/{uid}",
])
def test_patient_sees_only_own_data_even_when_cached(patient, other_patient, admin, path):
    url = path.format(pid=patient.user["patient_id"], uid=patient.user["id"])
    assert patient.get(url).status_code == 200  # fills the cache
    assert admin.get(url).status_code == 200
    assert other_patient.get(url).status_code == 403


def test_patient_cannot_export_or_book_for_someone_else(patient, other_patient):
    pid = patient.user["patient_id"]
    assert other_patient.post(f"/api/patient/{pid}/exports/treatments").status_code == 403
    booking = {"doctor_id": 1, "patient_id": pid, "date": "2099-01-01", "time_slot": "09:00"}
    assert other_patient.post("/api/appointment/book", json=booking).status_code == 403


def test_doctor_sees_only_own_dashboard_and_treatments(doctor, other_doctor, patient, other_patient):
    did = doctor.user["doctor_id"]
    url = f"/api/doctor/{did}/dashboard/overview"
    assert doctor.get(url).status_code == 200
    assert other_doctor.get(url).status_code == 403
    slot = {"date": "2099-01-01", "time_slot": "09:00"}
    assert other_doctor.post(f"/api/doctor/{did}/availability", json=slot).status_code == 403

    treated = next(a["id"] for a in doctor.get(f"/api/appointment/list/doctor/{did}").get_json()
                   if a["status"] == "completed")
    record = f"/api/treatment/view_treatment/{treated}"
    assert doctor.get(record).status_code == 200
    assert patient.get(record).status_code == 200
    assert other_doctor.get(record).status_code == 403
    assert other_patient.get(record).status_code == 403
    assert other_doctor.put(f"/api/treatment/prescription/{treated}",
                            json={"prescriptions": "x"}).status_code == 403
    assert other_doctor.patch(f"/api/appointment/{treated}/update_status",
                              json={"status": "cancelled"}).status_code == 403


def test_patients_can_still_browse_doctors(patient):
    assert patient.get("/api/doctor/1/info").status_code == 200
    assert patient.get("/api/patient/doctors/search").status_code == 200


def test_new_doctor_gets_a_random_password_and_audit_uses_the_session(app, admin, login):
    response = admin.post(
        "/api/admin/doctorinfo/add",
        headers={"X-Actor-User-Id": "999"},
        json={"name": "DrNew", "email": "new@example.com", "specialization": "Cardiology", "consult_fee": 700},
    )
    assert response.status_code == 201
    login("new@example.com", response.get_json()["temporary_password"])
    with app.app_context():
        log = AuditLog.query.filter_by(action="add_doctor").order_by(AuditLog.id.desc()).first()
        assert log.user_id == admin.user["id"]


def test_non_admin_cannot_reach_admin_routes(patient, doctor):
    for client in (patient, doctor):
        assert client.get("/api/admin/userinfo").status_code == 403
