from extensions import db
from datetime import datetime, timezone
from decimal import Decimal
from flask_security.core import RoleMixin, UserMixin


class BaseModel(db.Model):
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class User(BaseModel, UserMixin):
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password = db.Column("password_hash", db.String(128), nullable=False)

    # Provide a `password_hash` alias for code that expects that name.
    # Internally Flask-Security expects `user.password`, so keep that as
    # the real column and map `password_hash` to it for compatibility.
    @property
    def password_hash(self):
        return self.password

    @password_hash.setter
    def password_hash(self, value):
        self.password = value

    fs_uniquifier = db.Column(db.String, unique=True, nullable=False)
    active = db.Column(db.Boolean, default=True)
    roles = db.relationship("Role", backref="bearers", secondary="user_roles")


class Role(BaseModel, RoleMixin):
    name = db.Column(db.String, unique=True, nullable=False)
    description = db.Column(db.String, nullable=True)


class UserRole(BaseModel):
    __tablename__ = "user_roles"
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("role.id"), nullable=False)
    # __table_args__ = (db.UniqueConstraint('user_id', 'role_id', name='uix_user_role'),)


class Specialization(BaseModel):
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)


class Doctor(BaseModel):
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True
    )
    specialization_id = db.Column(
        db.Integer, db.ForeignKey("specialization.id"), nullable=False, index=True
    )
    bio = db.Column(db.Text, nullable=True)
    consult_fee = db.Column(db.Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    active = db.Column(db.Boolean, default=True)
    user = db.relationship("User", backref=db.backref("doctor", uselist=False))
    specialization = db.relationship(
        "Specialization", backref=db.backref("doctors", lazy=True)
    )


class Patient(BaseModel):
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True
    )
    dob = db.Column(db.Date, nullable=True)
    contact_number = db.Column(db.String(15), nullable=True)
    address = db.Column(db.Text, nullable=True)
    gender = db.Column(db.String(10), nullable=True)
    user = db.relationship("User", backref=db.backref("patient", uselist=False))


class DoctorAvailability(BaseModel):
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    date = db.Column(db.Date, nullable=False, index=True)
    time_slot = db.Column(db.String(20), nullable=False)
    is_available = db.Column(db.Boolean, default=True)
    is_booked = db.Column(db.Boolean, default=False)
    doctor = db.relationship(
        "Doctor", backref=db.backref("availabilities", lazy="dynamic")
    )
    __table_args__ = (
        db.UniqueConstraint(
            "doctor_id", "date", "time_slot", name="uix_doctor_date_time"
        ),
    )


class Appointment(BaseModel):
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    doctor_id = db.Column(
        db.Integer, db.ForeignKey("doctor.id"), nullable=False, index=True
    )
    date = db.Column(db.Date, nullable=False, index=True)
    time_slot = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default="scheduled", nullable=False)
    __table_args__ = (
        db.UniqueConstraint(
            "doctor_id", "date", "time_slot", name="uix_appt_doctor_date_time"
        ),
    )
    doctor = db.relationship(
        "Doctor", backref=db.backref("appointments", lazy="dynamic")
    )
    patient = db.relationship(
        "Patient", backref=db.backref("appointments", lazy="dynamic")
    )


class TreatmentRecord(BaseModel):
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=True)
    appointment_id = db.Column(
        db.Integer, db.ForeignKey("appointment.id"), nullable=False, unique=True
    )
    diagnosis = db.Column(db.Text, nullable=True)
    prescriptions = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    appointment = db.relationship(
        "Appointment", backref=db.backref("treatment_record", uselist=False)
    )
    doctor = db.relationship(
        "Doctor", backref=db.backref("treatment_records", lazy="dynamic")
    )


class Payment(BaseModel):
    appointment_id = db.Column(
        db.Integer, db.ForeignKey("appointment.id"), nullable=False
    )
    amount = db.Column(db.Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)

    appointment = db.relationship(
        "Appointment", backref=db.backref("payment", uselist=False)
    )


class ExportJob(BaseModel):
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    job_type = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)
    file_path = db.Column(db.String(200), nullable=True)
    error = db.Column(db.Text, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)
    user = db.relationship("User", backref=db.backref("export_jobs", lazy="dynamic"))


class DoctorReport(BaseModel):
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    month = db.Column(db.Date, nullable=False, index=True)
    total_appointments = db.Column(db.Integer, default=0, nullable=False)
    generated_path = db.Column(db.String(200), nullable=True)
    total_revenue = db.Column(
        db.Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )

    doctor = db.relationship("Doctor", backref=db.backref("reports", lazy="dynamic"))


class AuditLog(BaseModel):
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    entity = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    user = db.relationship("User", backref=db.backref("audit_logs", lazy="dynamic"))
