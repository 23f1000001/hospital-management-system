import csv
import os
from datetime import datetime, timezone

from flask import current_app

try:
    from backend.app import celery
except ImportError:
    from app import celery
from models import Appointment, ExportJob, TreatmentRecord, db
from services.notifications import send_email


def _csv_text_date(value):
    # Keep date values as text to avoid spreadsheet auto-format issues.
    return f"'{value}" if value else ""


def _send_export_alert(job, message, success=True):
    recipient = job.user.email if job and job.user else None
    subject = "HMS CSV Export Ready" if success else "HMS CSV Export Failed"
    html_body = (
        f"<p>{message}</p>"
        if success
        else f"<p>Export failed: {message}</p>"
    )

    if recipient:
        send_email(subject=subject, html_body=html_body, to_email=recipient)

@celery.task(name="tasks.export_patient_treatment_csv")
def export_patient_treatment_csv(export_job_id, patient_id):
    job = ExportJob.query.get(export_job_id)
    if not job:
        return {"error": "export job not found"}

    try:
        job.status = "running"
        db.session.commit()

        exports_dir = current_app.config.get("EXPORTS_DIR", "exports")
        if not os.path.isabs(exports_dir):
            exports_dir = os.path.join(current_app.root_path, exports_dir)
        os.makedirs(exports_dir, exist_ok=True)

        file_name = f"patient_{patient_id}_treatments_{export_job_id}.csv"
        file_path = os.path.join(exports_dir, file_name)

        records = (
            db.session.query(Appointment, TreatmentRecord)
            .outerjoin(TreatmentRecord, TreatmentRecord.appointment_id == Appointment.id)
            .filter(Appointment.patient_id == patient_id)
            .order_by(Appointment.date.desc(), Appointment.time_slot.desc())
            .all()
        )

        with open(file_path, mode="w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(
                [
                    "appointment_id",
                    "doctor_id",
                    "date",
                    "time_slot",
                    "status",
                    "diagnosis",
                    "prescriptions",
                    "notes",
                ]
            )

            for appointment, treatment in records:
                writer.writerow(
                    [
                        appointment.id,
                        appointment.doctor_id,
                        _csv_text_date(appointment.date.isoformat() if appointment.date else ""),
                        appointment.time_slot,
                        appointment.status,
                        treatment.diagnosis if treatment else "",
                        treatment.prescriptions if treatment else "",
                        treatment.notes if treatment else "",
                    ]
                )

        job.status = "completed"
        job.file_path = file_path
        job.error = None
        job.finished_at = datetime.now(timezone.utc)
        db.session.commit()

        _send_export_alert(
            job,
            message=(
                f"Patient treatment CSV export completed for user_id={job.user_id}. "
                f"Job #{job.id} is ready for download."
            ),
            success=True,
        )

        return {"job_id": export_job_id, "status": "completed", "file_path": file_path}
    except Exception as exc:
        job.status = "failed"
        job.error = str(exc)
        job.finished_at = datetime.now(timezone.utc)
        db.session.commit()

        _send_export_alert(
            job,
            message=(
                f"Patient treatment CSV export failed for user_id={job.user_id}. "
                f"Job #{job.id}. Error: {exc}"
            ),
            success=False,
        )

        return {"job_id": export_job_id, "status": "failed", "error": str(exc)}
