print("init_db starting", flush=True)
import os
import sys
import uuid
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
# run like this from backend folder: python -m scripts.init_db, if in root, add backend before scripts

from app import app
from models import (
    db,
    Appointment,
    Doctor,
    DoctorAvailability,
    Patient,
    Role,
    Specialization,
    TreatmentRecord,
    User,
)
from flask_security.datastore import SQLAlchemyUserDatastore
from flask_security.utils import hash_password


def get_or_create_user(datastore, email, username, password, roles):
    user = datastore.find_user(email=email)
    if not user:
        user = datastore.create_user(
            email=email,
            password=hash_password(password),
            username=username,
            fs_uniquifier=str(uuid.uuid4()),
            roles=roles,
        )
        print(f"created user {email}", flush=True)
    else:
        print(f"user {email} already exists", flush=True)
        for role in roles:
            if role not in user.roles:
                user.roles.append(role)
    return user

with app.app_context():
    datastore: SQLAlchemyUserDatastore = app.datastore

    admin_role = datastore.find_or_create_role(
        "admin", description="Administrator role with full access"
    )
    doctor_role = datastore.find_or_create_role(
        "doctor",
        description="Doctor role with access to patient records and appointments",
    )
    patient_role = datastore.find_or_create_role(
        "patient",
        description="Patient role with access to own records and appointments",
    )

    admin01 = get_or_create_user(
        datastore,
        "admin@example.com",
        "admin",
        "adminpassword",
        [admin_role],
    )

    doctor_users = [
        get_or_create_user(
            datastore,
            "doctor@example.com",
            "doctor",
            "doctorpassword",
            [doctor_role],
        ),
        get_or_create_user(
            datastore,
            "isha@example.com",
            "DrIsha",
            "doctorpassword",
            [doctor_role],
        ),
        get_or_create_user(
            datastore,
            "roop@example.com",
            "DrRoop",
            "doctorpassword",
            [doctor_role],
        ),
    ]

    patient_users = [
        get_or_create_user(
            datastore,
            "patient@example.com",
            "patient",
            "patientpassword",
            [patient_role],
        ),
        get_or_create_user(
            datastore,
            "monica@example.com",
            "Monica",
            "patientpassword",
            [patient_role],
        ),
        get_or_create_user(
            datastore,
            "karan@example.com",
            "Karan",
            "patientpassword",
            [patient_role],
        ),
        get_or_create_user(
            datastore,
            "ariya@example.com",
            "Ariya",
            "patientpassword",
            [patient_role],
        ),
    ]

    try:
        print("creating roles...", flush=True)
        db.session.commit()
        print("DB commit OK", flush=True)
    except Exception:
        import traceback

        traceback.print_exc()
        db.session.rollback()
        print("Error while creating", flush=True)

    specializations = [
        ("General Medicine", "Primary care consultations"),
        ("Pediatrics", "Children health and follow-ups"),
        ("Oncology", "Cancer diagnosis and treatment"),
        ("Dermatology", "Skin and allergy consultation"),
        ("Cardiology", "Heart health consultations"),
        ("Orthopedics", "Bone and joint care"),
    ]

    specialization_map = {}
    for name, description in specializations:
        spec = Specialization.query.filter_by(name=name).first()
        if not spec:
            spec = Specialization(name=name, description=description)
            db.session.add(spec)
            db.session.flush()
        specialization_map[name] = spec

    doctor_configs = [
        (
            doctor_users[0],
            "General Medicine",
            Decimal("500.00"),
            "Daily OPD and follow-up care",
            "Dr. doctor is a renowned physician with 12 years of clinical experience in preventive care and chronic disease follow-up.",
        ),
        (
            doctor_users[1],
            "Pediatrics",
            Decimal("650.00"),
            "Child wellness and vaccination",
            "Dr. DrIsha is a renowned pediatric specialist with 9 years of experience in child wellness, nutrition, and vaccination care.",
        ),
        (
            doctor_users[2],
            "Oncology",
            Decimal("900.00"),
            "Oncology consultation and review",
            "Dr. DrRoop is a renowned oncologist with 14 years of experience in cancer diagnosis, treatment planning, and long-term patient monitoring.",
        ),
    ]

    doctors = []
    for user, spec_name, fee, profile, description in doctor_configs:
        doc = Doctor.query.filter_by(user_id=user.id).first()
        if not doc:
            doc = Doctor(
                user_id=user.id,
                specialization_id=specialization_map[spec_name].id,
                consult_fee=fee,
                profile=profile,
                description=description,
                active=True,
            )
            db.session.add(doc)
            db.session.flush()
        else:
            doc.specialization_id = specialization_map[spec_name].id
            doc.consult_fee = fee
            doc.profile = profile
            doc.description = description
            doc.active = True
        doctors.append(doc)

    patients = []
    patient_profiles = [
        (patient_users[0], "9876543210", "F", "Main Street", date(2001, 6, 10)),
        (patient_users[1], "9876500001", "F", "Lake Road", date(1998, 4, 5)),
        (patient_users[2], "9876500002", "M", "Hill View", date(1995, 8, 18)),
        (patient_users[3], "9876500003", "F", "River Block", date(2003, 2, 11)),
    ]
    for user, contact, gender, address, dob in patient_profiles:
        patient = Patient.query.filter_by(user_id=user.id).first()
        if not patient:
            patient = Patient(
                user_id=user.id,
                contact_number=contact,
                gender=gender,
                address=address,
                dob=dob,
            )
            db.session.add(patient)
            db.session.flush()
        else:
            patient.contact_number = contact
            patient.gender = gender
            patient.address = address
            patient.dob = dob
        patients.append(patient)

    today = date.today()
    slot_templates = ["09:00", "10:00", "11:00", "17:00", "18:00"]
    for doc in doctors:
        for delta in range(-2, 5):
            day = today + timedelta(days=delta)
            for slot in slot_templates:
                row = DoctorAvailability.query.filter_by(
                    doctor_id=doc.id,
                    date=day,
                    time_slot=slot,
                ).first()
                if not row:
                    row = DoctorAvailability(
                        doctor_id=doc.id,
                        date=day,
                        time_slot=slot,
                        is_available=True,
                        is_booked=False,
                    )
                    db.session.add(row)

    db.session.flush()

    appointment_specs = [
        (doctors[0], patients[0], today - timedelta(days=2), "09:00", "completed"),
        (doctors[1], patients[1], today - timedelta(days=1), "10:00", "completed"),
        (doctors[2], patients[2], today, "11:00", "booked"),
        (doctors[0], patients[3], today + timedelta(days=1), "09:00", "booked"),
        (doctors[1], patients[0], today + timedelta(days=2), "17:00", "scheduled"),
        (doctors[2], patients[1], today + timedelta(days=3), "18:00", "cancelled"),
    ]

    for doc, patient, appt_date, slot, status in appointment_specs:
        appt = Appointment.query.filter_by(
            doctor_id=doc.id,
            patient_id=patient.id,
            date=appt_date,
            time_slot=slot,
        ).first()
        if not appt:
            appt = Appointment(
                doctor_id=doc.id,
                patient_id=patient.id,
                date=appt_date,
                time_slot=slot,
                status=status,
            )
            db.session.add(appt)
            db.session.flush()
        else:
            appt.status = status

        avail = DoctorAvailability.query.filter_by(
            doctor_id=doc.id,
            date=appt_date,
            time_slot=slot,
        ).first()
        if avail:
            avail.is_booked = status in {"booked", "scheduled", "completed"}
            avail.is_available = status not in {"booked", "scheduled", "completed"}

        if status == "completed":
            tr = TreatmentRecord.query.filter_by(appointment_id=appt.id).first()
            if not tr:
                tr = TreatmentRecord(
                    doctor_id=doc.id,
                    appointment_id=appt.id,
                    diagnosis="General follow-up",
                    prescriptions="Paracetamol 500mg",
                    notes="Stable vitals, continue hydration",
                )
                db.session.add(tr)

    try:
        print("seeding mini production-like dataset...", flush=True)
        db.session.commit()
        print("DB commit OK", flush=True)
    except Exception:
        import traceback

        traceback.print_exc()
        db.session.rollback()
        print("Error while seeding dataset", flush=True)
