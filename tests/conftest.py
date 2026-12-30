"""Tests run on a throwaway, seeded SQLite file with email switched off."""
import os
import runpy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_tmp = tempfile.mkdtemp(prefix="hms-tests-")
os.environ.update(
    DATABASE_URL=f"sqlite:///{Path(_tmp, 'test.sqlite3').as_posix()}",
    EXPORTS_DIR=str(Path(_tmp, "exports")),
    SECRET_KEY="test",
    SECURITY_PASSWORD_SALT="test-salt",
    SMTP_HOST="",
    ALERT_TEST_EMAIL_TO="",
    CACHE_TYPE="SimpleCache",
)
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

import pytest  # noqa: E402
import backend.app as app_module  # noqa: E402

sys.modules["app"] = app_module
flask_app = app_module.app
runpy.run_path(str(ROOT / "backend" / "scripts" / "init_db.py"))


@pytest.fixture
def app():
    return flask_app


@pytest.fixture
def login():
    def _login(email, password):
        client = flask_app.test_client()
        response = client.post("/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.get_json()
        client.user = response.get_json()
        return client

    return _login


@pytest.fixture
def patient(login):
    return login("patient@example.com", "patientpassword")


@pytest.fixture
def other_patient(login):
    return login("monica@example.com", "patientpassword")


@pytest.fixture
def doctor(login):
    return login("doctor@example.com", "doctorpassword")


@pytest.fixture
def other_doctor(login):
    return login("isha@example.com", "doctorpassword")


@pytest.fixture
def admin(login):
    return login("admin@example.com", "adminpassword")
