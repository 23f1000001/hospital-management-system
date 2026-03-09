print("init_db starting", flush=True)
import os
import sys
import uuid

# Put backend/ on sys.path so top-level local imports (app, models) resolve
# when running this test script from project root or as a module.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
# run like this from backend folder: python -m scripts.init_db, if in root, add backend before scripts

from app import app
from models import db, User
from flask_security.datastore import SQLAlchemyUserDatastore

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

    # creating users
    if not datastore.find_user(email="admin@example.com"):
        datastore.create_user(
            email="admin@example.com",
            password="adminpassword",
            username="admin",
            fs_uniquifier=str(uuid.uuid4()),
            roles=[admin_role],
        )
        print("created user admin@example.com", flush=True)
    else:
        print("user admin@example.com already exists", flush=True)

    if not datastore.find_user(email="doctor@example.com"):
        datastore.create_user(
            email="doctor@example.com",
            password="doctorpassword",
            username="doctor",
            fs_uniquifier=str(uuid.uuid4()),
            roles=[doctor_role],
        )
        print("created user doctor@example.com", flush=True)
    else:
        print("user doctor@example.com already exists", flush=True)

    if not datastore.find_user(email="patient@example.com"):
        datastore.create_user(
            email="patient@example.com",
            password="patientpassword",
            username="patient",
            fs_uniquifier=str(uuid.uuid4()),
            roles=[patient_role],
        )
        print("created user patient@example.com", flush=True)
    else:
        print("user patient@example.com already exists", flush=True)

    # Force simple plaintext passwords for predictable development testing.
    User.query.filter_by(email="admin@example.com").update(
        {"password": "adminpassword"}
    )
    User.query.filter_by(email="doctor@example.com").update(
        {"password": "doctorpassword"}
    )
    User.query.filter_by(email="patient@example.com").update(
        {"password": "patientpassword"}
    )

    try:
        print("creating roles...", flush=True)
        db.session.commit()
        print("DB commit OK", flush=True)
    except Exception:
        import traceback

        traceback.print_exc()
        db.session.rollback()
        print("Error while creating", flush=True)

    # assign roles to users
    admin01 = datastore.find_user(email="admin@example.com")
    doctor01 = datastore.find_user(email="doctor@example.com")
    patient01 = datastore.find_user(email="patient@example.com")

    admin_role = datastore.find_role("admin")
    doctor_role = datastore.find_role("doctor")
    patient_role = datastore.find_role("patient")

    datastore.add_role_to_user(admin01, admin_role)
    datastore.add_role_to_user(doctor01, doctor_role)
    datastore.add_role_to_user(patient01, patient_role)
    try:
        print("assigning roles to users...", flush=True)
        db.session.commit()
        print("DB commit OK", flush=True)
    except Exception:
        import traceback

        traceback.print_exc()
        db.session.rollback()
        print("Error while assigning roles", flush=True)
