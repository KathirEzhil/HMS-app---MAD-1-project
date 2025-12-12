from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from datetime import datetime

from models import db, User, DoctorProfile, PatientProfile, Appointment
from forms import RegisterForm

bp = Blueprint('main', __name__)

# ============================================================
# LOGIN PAGE
# ============================================================
@bp.route("/", methods=["GET", "POST"])
@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if not user:
            flash("Invalid email!", "danger")
            return redirect(url_for("main.login"))

        if not check_password_hash(user.password_hash, password):
            flash("Invalid password!", "danger")
            return redirect(url_for("main.login"))

        login_user(user)

        # Correct dashboard redirection
        if user.role == "admin":
            return redirect(url_for("main.admin_dashboard"))
        elif user.role == "doctor":
            return redirect(url_for("main.doctor_dashboard"))
        else:
            return redirect(url_for("main.patient_dashboard"))

    return render_template("login.html")

# ============================
# PATIENT SELF-REGISTRATION
# ============================
@bp.route("/patient/register", methods=["GET", "POST"])
def patient_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        contact = request.form["contact"]
        age = request.form["age"]
        gender = request.form["gender"]
        address = request.form["address"]

        # Check duplicate email
        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "danger")
            return redirect(url_for("main.patient_register"))

        # Create user entry
        new_user = User(
            name=name,
            email=email,
            role="patient",
            contact=contact
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # Create patient profile
        profile = PatientProfile(
            user_id=new_user.id,
            age=age,
            gender=gender,
            address=address
        )
        db.session.add(profile)
        db.session.commit()

        flash("Account created! Please login.", "success")
        return redirect(url_for("main.login"))

    return render_template("patient/register.html")

# LOGOUT
# ============================================================
@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully!", "info")
    return redirect(url_for("main.login"))


# ============================================================
# ADMIN DASHBOARD
# ============================================================
@bp.route("/admin_dashboard")
@login_required
def admin_dashboard():
    if current_user.role != "admin":
        return redirect(url_for("main.login"))

    total_doctors = DoctorProfile.query.count()
    total_patients = PatientProfile.query.count()
    total_appointments = Appointment.query.count()

    return render_template(
        "admin_dashboard.html",
        doctors=total_doctors,
        patients=total_patients,
        appointments=total_appointments
    )


# ============================================================
# DOCTOR DASHBOARD
# ============================================================
@bp.route("/doctor_dashboard")
@login_required
def doctor_dashboard():
    if current_user.role != "doctor":
        flash("Only doctors can view the doctor dashboard.", "warning")
        return redirect(url_for("main.login"))

    # try to fetch the single DoctorProfile for this user
    doc = None
    # if you set uselist=False on relationship, current_user.doctor_profile should be a single object
    if hasattr(current_user, "doctor_profile") and current_user.doctor_profile:
        # if backref is single object:
        candidate = current_user.doctor_profile
        # sometimes backref returns a list named doctor_profile; handle both
        if isinstance(candidate, list) or hasattr(candidate, "__iter__") and not hasattr(candidate, "id"):
            # fallback: query by user_id
            doc = DoctorProfile.query.filter_by(user_id=current_user.id).first()
        else:
            doc = candidate
    else:
        doc = DoctorProfile.query.filter_by(user_id=current_user.id).first()

    if not doc:
        flash("Doctor profile missing. Ask admin to create your doctor profile.", "warning")
        return redirect(url_for("main.login"))

    # count upcoming (not cancelled) appointments
    upcoming_count = Appointment.query.filter(
        Appointment.doctor_id == doc.id,
        Appointment.status != "Cancelled",
        Appointment.appointment_time >= datetime.utcnow()
    ).count()

    return render_template("doctor_dashboard.html", upcoming=upcoming_count)




# ============================================================
# PATIENT DASHBOARD
# ============================================================
@bp.route("/patient_dashboard")
@login_required
def patient_dashboard():
    if current_user.role != "patient":
        return redirect(url_for("main.login"))

    profile = current_user.patient_profile
    if not profile:
        flash("Patient profile not found. Please register or contact admin.", "warning")
        return redirect(url_for("main.register"))

    upcoming = Appointment.query.filter_by(patient_id=profile.id).count()

    return render_template("patient_dashboard.html", upcoming=upcoming)


# ============================================================
# ADMIN — MANAGE DOCTORS
# ============================================================
@bp.route("/manage_doctors", methods=["GET", "POST"])
@login_required
def manage_doctors():
    if current_user.role != "admin":
        return redirect(url_for("main.login"))

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        specialization = request.form["specialization"]
        availability = request.form["availability"]
        contact = request.form["contact"]
        password = request.form["password"]

        new_user = User(name=name, email=email, role="doctor", contact=contact)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        new_doc = DoctorProfile(
            user_id=new_user.id,
            specialization=specialization,
            availability=availability
        )
        db.session.add(new_doc)
        db.session.commit()

        flash("Doctor added!", "success")
        return redirect(url_for("main.manage_doctors"))

    doctors = DoctorProfile.query.all()
    return render_template("doctors.html", doctors=doctors)


@bp.route("/edit_doctor/<int:id>", methods=["GET", "POST"])
@login_required
def edit_doctor(id):
    doctor = DoctorProfile.query.get_or_404(id)

    if request.method == "POST":
        doctor.user.name = request.form["name"]
        doctor.user.email = request.form["email"]
        doctor.specialization = request.form["specialization"]
        doctor.user.contact = request.form["contact"]
        doctor.availability = request.form["availability"]

        db.session.commit()
        flash("Updated!", "success")
        return redirect(url_for("main.manage_doctors"))

    return render_template("edit_doctor.html", doctor=doctor)


@bp.route("/delete_doctor/<int:id>")
@login_required
def delete_doctor(id):
    doctor = DoctorProfile.query.get_or_404(id)
    user = doctor.user

    db.session.delete(doctor)
    db.session.delete(user)
    db.session.commit()

    flash("Doctor removed!", "danger")
    return redirect(url_for("main.manage_doctors"))


# ============================================================
# ADMIN — MANAGE PATIENTS
# ============================================================
@bp.route("/admin/manage_patients", methods=["GET", "POST"])
@login_required
def manage_patients():
    if current_user.role != "admin":
        return redirect(url_for("main.login"))

    if request.args.get("action") == "add":
        return render_template("admin/add_patient.html")

    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        gender = request.form["gender"]
        address = request.form["address"]
        email = request.form["email"]
        contact = request.form["contact"]
        password = request.form["password"]

        # Check if email already exists
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash("Email already exists! Use a different email.", "danger")
            return redirect(url_for("main.manage_patients", action="add"))

        # Create user
        # Validate and cast age
        try:
            age_val = int(age)
        except (ValueError, TypeError):
            flash("Invalid age provided", "danger")
            return redirect(url_for("main.manage_patients", action="add"))

        # Create user (single creation)
        try:
            new_user = User(name=name, email=email, role="patient", contact=contact)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f"Error creating user: {e}", "danger")
            return redirect(url_for("main.manage_patients", action="add"))

        profile = PatientProfile(
            user_id=new_user.id,
            age=age_val,
            gender=gender,
            address=address
        )
        db.session.add(profile)
        db.session.commit()

        flash("Patient added!", "success")
        return redirect(url_for("main.manage_patients"))

    patients = PatientProfile.query.all()
    return render_template("admin/patients.html", patients=patients)


@bp.route("/admin/delete_patient/<int:id>")
@login_required
def delete_patient(id):
    patient = PatientProfile.query.get_or_404(id)
    user = patient.user

    db.session.delete(patient)
    db.session.delete(user)
    db.session.commit()

    flash("Patient deleted!", "info")
    return redirect(url_for("main.manage_patients"))


# ============================================================
# ADMIN — VIEW ALL APPOINTMENTS
# ============================================================
@bp.route("/admin/appointments")
@login_required
def all_appointments():
    if current_user.role != "admin":
        return redirect(url_for("main.login"))

    appointments = Appointment.query.all()
    return render_template("admin/appointments.html", appointments=appointments)


# ============================================================
# PATIENT — BROWSE DOCTORS
# ============================================================
@bp.route("/patient/doctors", methods=["GET"])
@login_required
def doctor_list():
    if current_user.role != "patient":
        return redirect(url_for("main.login"))

    search = request.args.get("search", "")
    specialization = request.args.get("specialization", "")
    availability = request.args.get("availability", "")

    query = DoctorProfile.query

    # Filter by search text (doctor name)
    if search:
        query = query.join(User).filter(User.name.ilike(f"%{search}%"))

    # Filter by specialization
    if specialization:
        query = query.filter(DoctorProfile.specialization == specialization)

    # Filter by availability
    if availability:
        query = query.filter(DoctorProfile.availability.ilike(f"%{availability}%"))

    doctors = query.all()

    # Needed for dropdowns
    specializations = [d.specialization for d in DoctorProfile.query.distinct(DoctorProfile.specialization)]
    availabilities = [d.availability for d in DoctorProfile.query.distinct(DoctorProfile.availability)]

    return render_template(
        "patient/doctor_list.html",
        doctors=doctors,
        specializations=specializations,
        availabilities=availabilities,
        search=search,
        selected_specialization=specialization,
        selected_availability=availability
    )



# ============================================================
# PATIENT — BOOK APPOINTMENT
# ============================================================
@bp.route("/appointments/book/<int:doctor_id>", methods=["GET", "POST"])
@login_required
def book_appointment(doctor_id):
    # only patients should book
    if current_user.role != "patient":
        flash("Only patients can book appointments.", "warning")
        return redirect(url_for("main.login"))

    # ensure the user has a patient profile
    profile = getattr(current_user, "patient_profile", None)
    if not profile:
        flash("Patient profile missing. Please contact admin or register.", "warning")
        return redirect(url_for("main.register"))

    # ensure the doctor exists
    doctor = DoctorProfile.query.get(doctor_id)
    if not doctor:
        flash("Selected doctor not found.", "danger")
        return redirect(url_for("main.patient_dashboard"))

    if request.method == "POST":
        # basic form validation (avoid KeyError)
        date = request.form.get("date", "").strip()
        time = request.form.get("time", "").strip()
        reason = request.form.get("reason", "").strip()

        if not date or not time:
            flash("Please provide both date and time.", "danger")
            return render_template("patient/book_appointment.html", doctor=doctor)

        # parse datetime safely
        try:
            appointment_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
        except Exception:
            flash("Invalid date/time format. Use YYYY-MM-DD and HH:MM (24h).", "danger")
            return render_template("patient/book_appointment.html", doctor=doctor)

        # optional: prevent booking in the past
        if appointment_dt <= datetime.utcnow():
            flash("Cannot book a slot in the past.", "danger")
            return render_template("patient/book_appointment.html", doctor=doctor)

        # Prevent double-booking for same doctor/time (exclude cancelled)
        conflict = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.appointment_time == appointment_dt,
            Appointment.status != "Cancelled"
        ).first()

        if conflict:
            flash("Selected slot is already booked. Please choose another time.", "warning")
            return render_template("patient/book_appointment.html", doctor=doctor)

        # create appointment
        try:
            new_app = Appointment(
                patient_id=profile.id,
                doctor_id=doctor.id,
                appointment_time=appointment_dt,
                reason=reason,
                status="Booked"
            )
            db.session.add(new_app)
            db.session.commit()
            flash("Appointment booked successfully!", "success")
            return redirect(url_for("main.patient_dashboard"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error saving appointment: {e}", "danger")
            return render_template("patient/book_appointment.html", doctor=doctor)

    # GET
    return render_template("patient/book_appointment.html", doctor=doctor)




# ============================================================
# PATIENT — MY APPOINTMENTS
# ============================================================
@bp.route("/patient/my_appointments")
@login_required
def my_appointments():
    profile = current_user.patient_profile
    if not profile:
        flash("Patient profile missing. Please complete registration.", "warning")
        return redirect(url_for("main.register"))

    appointments = Appointment.query.filter_by(patient_id=profile.id).all()

    return render_template("patient/my_appointments.html", appointments=appointments)


@bp.route('/patient/cancel_appointment/<int:id>', methods=['POST'])
@login_required
def cancel_appointment(id):
    profile = current_user.patient_profile
    if not profile:
        flash("Patient profile missing.", "warning")
        return redirect(url_for('main.register'))

    appointment = Appointment.query.get_or_404(id)
    if appointment.patient_id != profile.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('main.my_appointments'))

    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled.', 'info')
    return redirect(url_for('main.my_appointments'))


@bp.route('/appointments/reschedule/<int:id>', methods=['GET', 'POST'])
@login_required
def reschedule_appointment(id):
    appointment = Appointment.query.get_or_404(id)
    profile = current_user.patient_profile
    if not profile:
        flash("Patient profile missing.", "warning")
        return redirect(url_for('main.register'))

    # only owner patient can reschedule
    if appointment.patient_id != profile.id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('main.my_appointments'))

    if request.method == 'POST':
        date = request.form.get('date')
        time = request.form.get('time')
        if not date or not time:
            flash('Please provide date and time', 'danger')
            return redirect(url_for('main.reschedule_appointment', id=id))

        try:
            new_dt = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
        except Exception:
            flash('Invalid date/time format', 'danger')
            return redirect(url_for('main.reschedule_appointment', id=id))

        # check conflict excluding this appointment
        conflict = Appointment.query.filter(
            Appointment.doctor_id == appointment.doctor_id,
            Appointment.appointment_time == new_dt,
            Appointment.id != appointment.id,
            Appointment.status != 'Cancelled'
        ).first()

        if conflict:
            flash('Selected slot is already booked', 'danger')
            return redirect(url_for('main.reschedule_appointment', id=id))

        appointment.appointment_time = new_dt
        appointment.status = 'Booked'
        db.session.commit()
        flash('Appointment rescheduled', 'success')
        return redirect(url_for('main.my_appointments'))

    return render_template('patient/reschedule_appointment.html', appointment=appointment)


@bp.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        # prevent registering with existing email
        existing = User.query.filter_by(email=form.email.data).first()
        if existing:
            flash('Email already registered. Please log in.', 'danger')
            return redirect(url_for('main.login'))

        try:
            new_user = User(name=form.name.data, email=form.email.data, role='patient', contact=form.contact.data)
            new_user.set_password(form.password.data)
            db.session.add(new_user)
            db.session.commit()

            # create patient profile with placeholder values
            profile = PatientProfile(user_id=new_user.id, age=0, gender='', address='')
            db.session.add(profile)
            db.session.commit()

            flash('Registration successful. You are now logged in.', 'success')
            login_user(new_user)
            return redirect(url_for('main.patient_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating account: {e}', 'danger')
            return redirect(url_for('main.register'))

    return render_template('register.html', form=form)


# ============================================================
# DOCTOR — VIEW APPOINTMENTS
# ============================================================
@bp.route("/doctor/appointments")
@login_required
def doctor_appointments():
    doc = DoctorProfile.query.filter_by(user_id=current_user.id).first()
    
    today_date = datetime.today().date()

    # TODAY appointments
    today = Appointment.query.filter(
        Appointment.doctor_id == doc.id,
        db.func.date(Appointment.appointment_time) == today_date
    ).all()

    # UPCOMING appointments
    upcoming = Appointment.query.filter(
        Appointment.doctor_id == doc.id,
        Appointment.appointment_time > datetime.now()
    ).all()

    # PAST appointments
    past = Appointment.query.filter(
        Appointment.doctor_id == doc.id,
        Appointment.appointment_time < datetime.now()
    ).all()

    return render_template(
        "doctor/appointments.html",
        today=today,
        upcoming=upcoming,
        past=past
    )




# ============================================================
# DOCTOR — UPDATE APPOINTMENT
# ============================================================
@bp.route("/doctor/update_appointment/<int:id>", methods=["GET", "POST"])
@login_required
def update_appointment(id):

    appointment = Appointment.query.get_or_404(id)
    doc = DoctorProfile.query.filter_by(user_id=current_user.id).first()

    if appointment.doctor_id != doc.id:
        flash("Unauthorized!", "danger")
        return redirect(url_for("main.doctor_appointments"))

    if request.method == "POST":
        appointment.status = request.form["status"]
        appointment.diagnosis = request.form["diagnosis"]
        appointment.prescription = request.form["prescription"]

        db.session.commit()
        flash("Updated!", "success")
        return redirect(url_for("main.doctor_appointments"))

    return render_template("doctor/update_appointment.html", appointment=appointment)

@bp.route('/doctor/appointment/<int:id>')
@login_required
def view_appointment(id):
    doc = DoctorProfile.query.filter_by(user_id=current_user.id).first()
    appt = Appointment.query.get_or_404(id)

    if appt.doctor_id != doc.id:
        flash("Unauthorized access!", "danger")
        return redirect(url_for("main.doctor_appointments"))

    # Get patient full details
    patient = appt.patient
    user = patient.user

    past_appointments = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.id != appt.id  
    ).all()

    return render_template(
        'doctor/view_appointment.html',
        appt=appt,
        patient=patient,
        user=user,
        past=past_appointments
    )

@bp.route("/doctor/edit_profile", methods=["GET", "POST"])
@login_required
def edit_doctor_profile():
    if current_user.role != "doctor":
        return redirect(url_for("main.login"))

    doc = DoctorProfile.query.filter_by(user_id=current_user.id).first()

    # Ensure availability is a dict (SQLite sometimes returns string)
    import json
    if isinstance(doc.availability, str):
        try:
            doc.availability = json.loads(doc.availability)
        except:
            # fallback default
            doc.availability = {
                "Monday": [], "Tuesday": [], "Wednesday": [],
                "Thursday": [], "Friday": [], "Saturday": [], "Sunday": []
            }

    if request.method == "POST":
        # Update specialization
        doc.specialization = request.form.get("specialization")

        # Build availability from form
        updated_availability = {}
        for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
            slots = request.form.getlist(day)  # list of slots
            updated_availability[day] = slots

        # Save dict as JSON
        doc.availability = updated_availability

        db.session.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for("main.doctor_dashboard"))

    return render_template("doctor/edit_profile.html", doctor=doc)


