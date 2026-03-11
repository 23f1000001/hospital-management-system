import os
import csv
from datetime import date, timedelta
from decimal import Decimal

from flask import current_app

try:
    from backend.app import celery
except ImportError:
    from app import celery
from models import Appointment, Doctor, DoctorReport, TreatmentRecord, db
from services.notifications import send_email


def _safe_decimal(value):
    return Decimal(str(value or 0))


def _month_bounds(year, month):
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1)
    else:
        end = date(year, month + 1, 1)
    return start, end


def _ensure_report_dir(*parts):
    report_base = current_app.config.get("EXPORTS_DIR", "exports")
    if not os.path.isabs(report_base):
        report_base = os.path.join(current_app.root_path, report_base)
    target_dir = os.path.join(report_base, *parts)
    os.makedirs(target_dir, exist_ok=True)
    return target_dir


def _csv_text_date(value):
    # Prefix with apostrophe so spreadsheet tools keep date-like values as text.
    return f"'{value}" if value else ""


@celery.task(name="tasks.send_daily_visit_reminders")
def send_daily_visit_reminders(
    target_date=None,
    override_email=None,
    consolidated_csv=False,
    patient_id=None,
):
    if isinstance(target_date, str) and target_date.strip():
        today = date.fromisoformat(target_date.strip())
    elif isinstance(target_date, date):
        today = target_date
    else:
        today = date.today()

    query = Appointment.query.filter(
            Appointment.date == today,
            Appointment.status.in_(["booked", "scheduled"]),
        )

    if patient_id is not None:
        query = query.filter(Appointment.patient_id == patient_id)

    today_appointments = query.order_by(Appointment.time_slot.asc()).all()

    if consolidated_csv:
        recipient_email = (
            override_email
            or current_app.config.get("ALERT_TEST_EMAIL_TO")
        )
        if not recipient_email:
            return {
                "date": today.isoformat(),
                "override_email": override_email,
                "total_appointments": len(today_appointments),
                "sent": 0,
                "failed": 1,
                "skipped": 0,
                "error": "No recipient configured for consolidated daily alert",
            }

        report_dir = _ensure_report_dir("dev_alerts")
        suffix = f"_patient_{patient_id}" if patient_id is not None else ""
        csv_path = os.path.join(
            report_dir,
            f"daily_appointments_{today.strftime('%Y_%m_%d')}{suffix}.csv",
        )

        with open(csv_path, "w", newline="", encoding="utf-8") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(
                [
                    "appointment_id",
                    "date",
                    "time_slot",
                    "status",
                    "patient_id",
                    "patient_name",
                    "doctor_id",
                    "doctor_name",
                ]
            )
            for appt in today_appointments:
                patient_user = appt.patient.user if appt.patient else None
                doctor_user = appt.doctor.user if appt.doctor else None
                writer.writerow(
                    [
                        appt.id,
                        _csv_text_date(appt.date.isoformat() if appt.date else ""),
                        appt.time_slot,
                        appt.status,
                        appt.patient_id,
                        patient_user.username if patient_user else "",
                        appt.doctor_id,
                        doctor_user.username if doctor_user else "",
                    ]
                )

        html = (
            "<h3>HMS Daily Appointment CSV</h3>"
            f"<p>Date: <b>{today.isoformat()}</b></p>"
            f"<p>Appointments included: <b>{len(today_appointments)}</b></p>"
            "<p>See attached CSV for details.</p>"
        )
        ok, err = send_email(
            subject=f"HMS Daily Appointment Export - {today.isoformat()}",
            html_body=html,
            to_email=recipient_email,
            attachments=[{"path": csv_path}],
        )

        if not ok:
            return {
                "date": today.isoformat(),
                "override_email": override_email,
                "patient_id": patient_id,
                "total_appointments": len(today_appointments),
                "csv_path": csv_path,
                "sent": 0,
                "failed": 1,
                "skipped": 0,
                "error": err,
            }

        return {
            "date": today.isoformat(),
            "override_email": override_email,
            "patient_id": patient_id,
            "total_appointments": len(today_appointments),
            "csv_path": csv_path,
            "sent": 1,
            "failed": 0,
            "skipped": 0,
        }

    sent = 0
    failed = 0
    skipped = 0

    for appt in today_appointments:
        patient_user = appt.patient.user if appt.patient else None
        doctor_user = appt.doctor.user if appt.doctor else None

        if not patient_user:
            skipped += 1
            continue

        delivered = False

        recipient_email = override_email or patient_user.email
        if recipient_email:
            ok, _ = send_email(
                subject="HMS Daily Appointment Reminder",
                html_body=(
                    "<h3>Hospital Visit Reminder</h3>"
                    f"<p>Hello {patient_user.username},</p>"
                    f"<p>This is a reminder for your appointment today at <b>{appt.time_slot}</b>.</p>"
                    f"<p>Doctor: <b>{doctor_user.username if doctor_user else appt.doctor_id}</b></p>"
                ),
                to_email=recipient_email,
            )
            delivered = delivered or ok

        if delivered:
            sent += 1
        else:
            failed += 1

    return {
        "date": today.isoformat(),
        "override_email": override_email,
        "total_appointments": len(today_appointments),
        "sent": sent,
        "failed": failed,
        "skipped": skipped,
    }


@celery.task(name="tasks.send_monthly_doctor_activity_reports")
def send_monthly_doctor_activity_reports(
    year=None,
    month=None,
    override_email=None,
    consolidated_csv=False,
):
    # Run on 1st day of month; report is for the previous month by default.
    if year is None or month is None:
        first_of_current = date.today().replace(day=1)
        target_date = first_of_current - timedelta(days=1)
        year = target_date.year
        month = target_date.month

    month_start, month_end = _month_bounds(year, month)

    sent = 0
    failed = 0
    skipped = 0

    doctors = Doctor.query.all()
    monthly_rows = []

    for doctor in doctors:
        doctor_user = doctor.user
        recipient_email = override_email or (doctor_user.email if doctor_user else None)
        if not doctor_user or not recipient_email:
            skipped += 1
            continue

        rows = (
            db.session.query(Appointment, TreatmentRecord)
            .outerjoin(TreatmentRecord, TreatmentRecord.appointment_id == Appointment.id)
            .filter(
                Appointment.doctor_id == doctor.id,
                Appointment.date >= month_start,
                Appointment.date < month_end,
            )
            .order_by(Appointment.date.asc(), Appointment.time_slot.asc())
            .all()
        )

        completed_count = sum(1 for appt, _ in rows if appt.status == "completed")
        total_appointments = len(rows)
        total_revenue = _safe_decimal(doctor.consult_fee) * Decimal(completed_count)

        report = DoctorReport.query.filter_by(
            doctor_id=doctor.id,
            month=month_start,
        ).first()
        if report:
            report.total_appointments = total_appointments
            report.total_revenue = total_revenue
        else:
            report = DoctorReport(
                doctor_id=doctor.id,
                month=month_start,
                total_appointments=total_appointments,
                total_revenue=total_revenue,
            )
            db.session.add(report)

        report_dir = _ensure_report_dir("monthly_reports")
        report_filename = f"doctor_{doctor.id}_{month_start.strftime('%Y_%m')}.html"
        report_path = os.path.join(report_dir, report_filename)

        lines = [
            "<html><body>",
            "<h2>Monthly Doctor Activity Report</h2>",
            f"<p>Doctor: <b>{doctor_user.username}</b></p>",
            f"<p>Month: <b>{month_start.strftime('%B %Y')}</b></p>",
            f"<p>Total appointments: <b>{total_appointments}</b></p>",
            f"<p>Completed appointments: <b>{completed_count}</b></p>",
            f"<p>Estimated revenue: <b>{total_revenue}</b></p>",
            "<hr/>",
            "<table border='1' cellpadding='6' cellspacing='0'>",
            "<tr><th>Date</th><th>Slot</th><th>Patient</th><th>Status</th><th>Diagnosis</th><th>Prescriptions</th><th>Notes</th></tr>",
        ]

        for appt, treatment in rows:
            patient_name = appt.patient.user.username if appt.patient and appt.patient.user else appt.patient_id
            lines.append(
                "<tr>"
                f"<td>{appt.date.isoformat()}</td>"
                f"<td>{appt.time_slot}</td>"
                f"<td>{patient_name}</td>"
                f"<td>{appt.status}</td>"
                f"<td>{treatment.diagnosis if treatment and treatment.diagnosis else ''}</td>"
                f"<td>{treatment.prescriptions if treatment and treatment.prescriptions else ''}</td>"
                f"<td>{treatment.notes if treatment and treatment.notes else ''}</td>"
                "</tr>"
            )

        lines.append("</table></body></html>")
        html_report = "\n".join(lines)

        with open(report_path, "w", encoding="utf-8") as f:
            f.write(html_report)

        report.generated_path = report_path

        monthly_rows.append(
            {
                "doctor_id": doctor.id,
                "doctor_name": doctor_user.username if doctor_user else "",
                "doctor_email": doctor_user.email if doctor_user else "",
                "month": _csv_text_date(month_start.strftime("%Y-%m")),
                "total_appointments": total_appointments,
                "completed_appointments": completed_count,
                "consult_fee": str(_safe_decimal(doctor.consult_fee)),
                "estimated_revenue": str(total_revenue),
            }
        )

        if consolidated_csv:
            continue

        ok, _ = send_email(
            subject=f"HMS Monthly Activity Report - {month_start.strftime('%B %Y')}",
            html_body=html_report,
            to_email=recipient_email,
        )

        if ok:
            sent += 1
        else:
            failed += 1

    if consolidated_csv:
        recipient_email = override_email or current_app.config.get("ALERT_TEST_EMAIL_TO")
        if recipient_email:
            report_dir = _ensure_report_dir("monthly_reports")
            csv_path = os.path.join(
                report_dir,
                f"monthly_doctor_performance_{month_start.strftime('%Y_%m')}.csv",
            )

            with open(csv_path, "w", newline="", encoding="utf-8") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(
                    [
                        "doctor_id",
                        "doctor_name",
                        "doctor_email",
                        "month",
                        "total_appointments",
                        "completed_appointments",
                        "consult_fee",
                        "estimated_revenue",
                    ]
                )
                for row in monthly_rows:
                    writer.writerow(
                        [
                            row["doctor_id"],
                            row["doctor_name"],
                            row["doctor_email"],
                            row["month"],
                            row["total_appointments"],
                            row["completed_appointments"],
                            row["consult_fee"],
                            row["estimated_revenue"],
                        ]
                    )

            ok, err = send_email(
                subject=f"HMS Monthly Doctor Performance CSV - {month_start.strftime('%Y-%m')}",
                html_body=(
                    "<h3>HMS Monthly Doctor Performance (Consolidated)</h3>"
                    f"<p>Month: <b>{month_start.strftime('%Y-%m')}</b></p>"
                    f"<p>Doctors included: <b>{len(monthly_rows)}</b></p>"
                    "<p>See attached CSV.</p>"
                ),
                to_email=recipient_email,
                attachments=[{"path": csv_path}],
            )
            sent = 1 if ok else 0
            failed = 0 if ok else 1
            skipped = 0
            if not ok:
                db.session.commit()
                return {
                    "month": month_start.strftime("%Y-%m"),
                    "override_email": override_email,
                    "consolidated_csv": True,
                    "doctors": len(monthly_rows),
                    "csv_path": csv_path,
                    "sent": sent,
                    "failed": failed,
                    "skipped": skipped,
                    "error": err,
                }
        else:
            failed = 1
            sent = 0
            skipped = 0

    db.session.commit()

    result = {
        "month": month_start.strftime("%Y-%m"),
        "override_email": override_email,
        "consolidated_csv": bool(consolidated_csv),
        "doctors": len(monthly_rows),
        "sent": sent,
        "failed": failed,
        "skipped": skipped,
    }
    if consolidated_csv:
        result["csv_path"] = (
            os.path.join(
                _ensure_report_dir("monthly_reports"),
                f"monthly_doctor_performance_{month_start.strftime('%Y_%m')}.csv",
            )
            if monthly_rows
            else None
        )
    return result
