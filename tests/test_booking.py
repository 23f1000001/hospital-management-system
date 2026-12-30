from datetime import date, timedelta


def _slots(client, doctor_id, day):
    rows = client.get(f"/api/doctor/{doctor_id}/availability?date={day}").get_json()["slots"]
    return {row["time_slot"]: row["is_booked"] for row in rows}


def test_booking_updates_cached_slots_and_blocks_double_booking(patient, other_patient):
    day = (date.today() + timedelta(days=4)).isoformat()
    doctor_id = 1
    assert _slots(patient, doctor_id, day)["10:00"] is False  # now cached

    booking = {"doctor_id": doctor_id, "date": day, "time_slot": "10:00"}
    first = patient.post("/api/appointment/book", json={**booking, "patient_id": patient.user["patient_id"]})
    assert first.status_code == 201
    assert _slots(patient, doctor_id, day)["10:00"] is True

    second = other_patient.post(
        "/api/appointment/book", json={**booking, "patient_id": other_patient.user["patient_id"]}
    )
    assert second.status_code == 409

    url = f"/api/appointment/delete/{first.get_json()['appointment_id']}"
    assert other_patient.delete(url).status_code == 403
    assert patient.delete(url).status_code == 200
    assert _slots(patient, doctor_id, day)["10:00"] is False


def test_treatment_export_job_writes_csv(app, patient, other_patient):
    from models import ExportJob, db
    import sys

    task = sys.modules["tasks.export_tasks"].export_patient_treatment_csv
    with app.app_context():
        job = ExportJob(user_id=patient.user["id"], job_type="patient_treatment_csv", status="pending")
        db.session.add(job)
        db.session.commit()
        job_id = job.id
    task(job_id, patient.user["patient_id"])
    assert patient.get(f"/api/exports/{job_id}").get_json()["status"] == "completed"
    assert b"diagnosis" in patient.get(f"/api/exports/{job_id}/download").data
    assert other_patient.get(f"/api/exports/{job_id}/download").status_code == 403


def test_payment_overview_counts_scheduled_visits(doctor):
    did = doctor.user["doctor_id"]
    months = {(date.today() + timedelta(days=d)).strftime("%Y-%m") for d in range(0, 5)}
    total = sum(
        doctor.get(f"/api/doctor/{did}/payments/overview?month={m}").get_json()["booked_appointments"]
        for m in months
    )
    assert total >= 1
