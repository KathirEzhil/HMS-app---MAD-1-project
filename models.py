from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

# ---------------- USER MODEL ----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # admin / doctor / patient
    contact = db.Column(db.String(20))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


#------------- DOCTOR PROFILE -----------------
from sqlalchemy.dialects.sqlite import JSON

class DoctorProfile(db.Model):
    __tablename__ = "doctor_profile"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    specialization = db.Column(db.String(100))
    
    from sqlalchemy.dialects.sqlite import JSON

    availability = db.Column(JSON, default={})


    user = db.relationship("User", backref="doctor_profile", uselist=False)


# ---------------- PATIENT PROFILE ----------------
class PatientProfile(db.Model):
    __tablename__ = "patient_profile"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    address = db.Column(db.String(200))
    medical_history = db.Column(db.Text)

    user = db.relationship("User", backref=db.backref("patient_profile", uselist=False))


# ---------------- APPOINTMENT MODEL ----------------
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient_profile.id'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor_profile.id'))
    appointment_time = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(20), default="Pending")
    reason = db.Column(db.String(255))
    diagnosis = db.Column(db.Text)
    prescription = db.Column(db.Text)
    notes = db.Column(db.Text)

    patient = db.relationship("PatientProfile", backref="appointments")
    doctor = db.relationship("DoctorProfile", backref="appointments")
