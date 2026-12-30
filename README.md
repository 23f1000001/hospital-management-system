<div align="center">

# Hospital Management System

**Patients book. Doctors treat. Admins keep it running.**

A full-stack hospital app with a separate workspace for each role, a cached REST API,
and background jobs for reminders, reports and exports.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![Vue](https://img.shields.io/badge/Vue-3.5-4FC08D?logo=vuedotjs&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-5.4-37814A?logo=celery&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-queue-DC382D?logo=redis&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-zero--setup-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)

[**Features**](#features) · [**Architecture**](#architecture) · [**Quick start**](#quick-start) · [**Security**](#security) · [**Tests**](#tests) · [**Design document**](docs/DESIGN.md)

<br />

<img src="docs/screenshots/patient-booking.png" alt="A patient choosing a doctor, date and open slot" width="100%" />

</div>

> Individual project for Modern Application Development II, IIT Madras BS in Data Science and Applications.
> **Grade: S (90%+).**

## Features

| Role | What they can do |
|---|---|
| **Patient** | Search doctors by department, book or cancel an open slot, see treatment history, export it as CSV |
| **Doctor** | Set availability, complete or cancel visits, record diagnoses and prescriptions, track monthly revenue |
| **Admin** | Manage doctors and patients, view every appointment in one table, generate payment reports, read the audit log |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/doctor-payments.png" alt="Doctor payments and six-month trend" /></td>
<td width="50%"><img src="docs/screenshots/admin-timeline.png" alt="Admin appointment log" /></td>
</tr>
<tr>
<td><b>Doctor.</b> Visits, estimated revenue and a six-month trend.</td>
<td><b>Admin.</b> Every appointment, with status and prescription actions.</td>
</tr>
</table>

## Architecture

```mermaid
flowchart LR
    UI[Vue 3 app] -->|REST, session cookie| API[Flask API]
    API --> Cache[(In-memory cache)]
    API --> DB[(SQLite)]
    API -->|queue job| Redis[(Redis)]
    Beat[Celery beat] -->|daily and monthly| Redis
    Redis --> Worker[Celery worker]
    Worker --> DB
    Worker --> Mail[Email and CSV]
```

### Design decisions

- **No double booking.** The API checks the live database, and a unique constraint on doctor, date and time
  rejects a second booking even if two arrive together.
- **Simple cache rules.** Reads are cached for 1 to 5 minutes, and the main write actions clear the whole cache.
  That clears more than strictly needed, in exchange for logic that is hard to get wrong.
- **Slow work runs in the background.** Daily reminders and monthly doctor reports are scheduled with Celery beat.
  The export API queues a job and reports `pending`, `running`, `completed` or `failed`.

## Quick start

You need Python 3.12 and Node 20.19+ or 22.12+. Redis is only needed for background jobs.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\venv\Scripts\python.exe backend\scripts\init_db.py   # demo data
.\venv\Scripts\python.exe -m flask --app backend.app run --port 5000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the address Vite prints, usually http://localhost:5173.

| Demo role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `adminpassword` |
| Doctor | `doctor@example.com` | `doctorpassword` |
| Patient | `patient@example.com` | `patientpassword` |

<details>
<summary><b>Run the background jobs</b></summary>

Start Redis (on Windows, inside WSL: `sudo service redis-server start`), then in two terminals:

```powershell
.\venv\Scripts\celery -A backend.app.celery worker --pool=solo --loglevel=info
.\venv\Scripts\celery -A backend.app.celery beat --loglevel=info
```

Add SMTP settings to `.env` to send real email. Set `ALERT_TEST_EMAIL_TO` to send everything to one test inbox.

</details>

## Security

- Passwords are hashed with Argon2, and new doctors get a random temporary password shown to the admin once.
- Every route checks the role, and patient and doctor routes also check that the record belongs to the signed-in user.
- Ownership is checked before the cache, so a cached page can't leak to someone else.
- The audit log takes the user from the session, never from the request.
- Secrets live in `.env`, which Git ignores.

This is a course project with demo accounts. It hasn't been hardened for real patient data.

## Tests

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m pytest tests -q
```

The tests cover login, access between patients and doctors, booking conflicts, cache clearing and CSV exports.
They use a temporary database and never send email.

## Project structure

```text
backend/
  routes/      API endpoints by role
  resources/   login and registration
  services/    access checks, audit log, email
  tasks/       Celery jobs
  scripts/     demo data
frontend/src/  Vue pages, components and router
tests/         API tests
```

Built by [Zuhair Khatib](https://www.linkedin.com/in/zuhair-khatib), with GitHub Copilot and Claude Code as coding assistants.
