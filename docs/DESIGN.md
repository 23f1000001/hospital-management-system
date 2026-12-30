# Design document: Hospital Management System

By Zuhair Khatib, for Modern Application Development II (IIT Madras BS).
Based on the original project report and updated to match the current code.

## 1. Purpose

A hospital needs one place where patients book visits, doctors record treatment and admins oversee both.
Each role signs in to its own workspace and sees only what it needs.

## 2. Technology choices

| Part | Choice | Why |
|---|---|---|
| API | Flask with blueprints | Small core, with one module per role |
| Login and roles | Flask-Security-Too | Password hashing, sessions and roles in one library |
| Data | SQLAlchemy and SQLite | Relational data with no database server to install |
| Frontend | Vue 3, Vue Router, Vite, Bootstrap 5 | A dashboard for each role, with guarded routes |
| Background jobs | Celery and Redis | Emails and reports don't hold up a page |

## 3. Data model

```mermaid
erDiagram
    USER }o--o{ ROLE : has
    USER ||--o| DOCTOR : "can be"
    USER ||--o| PATIENT : "can be"
    SPECIALIZATION ||--o{ DOCTOR : groups
    DOCTOR ||--o{ DOCTOR_AVAILABILITY : offers
    DOCTOR ||--o{ APPOINTMENT : attends
    PATIENT ||--o{ APPOINTMENT : books
    APPOINTMENT ||--o| TREATMENT_RECORD : "results in"
    APPOINTMENT ||--o| PAYMENT : "is paid by"
    DOCTOR ||--o{ DOCTOR_REPORT : receives
    USER ||--o{ EXPORT_JOB : requests
    USER ||--o{ AUDIT_LOG : triggers
```

- **Logins and profiles are separate.** `User` holds the account, while `Doctor` and `Patient` hold role-specific details.
- **A doctor can't be double booked.** `Appointment` allows only one row for each doctor, date and time slot.
- **One treatment record per visit.** The database enforces this too.

## 4. API

Every route except login and registration needs a signed-in user with the right role.

| Area | Main endpoints |
|---|---|
| **Account** | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| **Patient** | `GET /api/patient/<id>/dashboard/overview`, `GET /api/patient/departments`, `GET /api/patient/doctors/search`, `POST /api/patient/<id>/exports/treatments` |
| **Appointments** | `POST /api/appointment/book`, `PATCH /api/appointment/<id>/update_status`, `GET /api/appointment/list/patient/<id>`, `GET /api/appointment/list/doctor/<id>` |
| **Doctor** | `GET /api/doctor/<id>/dashboard/overview`, `GET, POST /api/doctor/<id>/availability`, `GET /api/doctor/<id>/assigned-patients`, `GET /api/doctor/<id>/payments/overview` |
| **Treatment** | `POST /api/treatment/create/<id>`, `PUT /api/treatment/prescription/<id>`, `GET /api/treatment/view_treatment/<id>` |
| **Admin** | `GET /api/admin/dashboard/overview`, `POST /api/admin/doctorinfo/add`, `GET /api/admin/patients/search`, `GET /api/admin/doctor-payments/summary`, `GET /api/admin/audit-logs` |
| **Exports** | `GET /api/exports/<id>`, `GET /api/exports/<id>/download` |

## 5. Booking a visit

```mermaid
sequenceDiagram
    actor Patient
    participant App as Vue app
    participant API as Flask API
    participant DB as SQLite
    Patient->>App: Choose doctor, date and slot
    App->>API: POST /api/appointment/book
    API->>API: Check role and ownership
    API->>DB: Is the slot free?
    API->>DB: Save the appointment
    Note over DB: Unique constraint blocks a second booking
    API-->>App: Booked, or a conflict message
```

## 6. Background jobs

| Job | When | What it does |
|---|---|---|
| Visit reminders | Daily, 08:00 by default | Emails patients who have a visit that day |
| Doctor reports | 1st of each month, 09:00 by default | Emails each doctor their monthly activity |
| Treatment export | On request through the API | Builds a CSV file and tracks its status |

## 7. Possible next steps

- Use the background export from the patient page, which currently builds its CSV in the browser.
- Move from SQLite to PostgreSQL for many simultaneous users.
- Share the cache through Redis so several API servers stay in step.
