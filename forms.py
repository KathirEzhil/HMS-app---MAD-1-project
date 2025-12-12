# forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, IntegerField, TextAreaField, SelectField, DateField, TimeField
from wtforms.validators import DataRequired, Email, Length, Optional

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    contact = StringField('Contact', validators=[Optional()])
    submit = SubmitField('Register')

class AvailabilityForm(FlaskForm):
    date = DateField('Date (YYYY-MM-DD)', validators=[DataRequired()])
    start_time = TimeField('Start time (HH:MM)', validators=[DataRequired()])
    end_time = TimeField('End time (HH:MM)', validators=[DataRequired()])
    slot_minutes = IntegerField('Slot duration (minutes)', validators=[DataRequired()])
    submit = SubmitField('Set Availability')

class BookForm(FlaskForm):
    doctor_id = SelectField('Doctor', coerce=int, validators=[DataRequired()])
    date = DateField('Date', validators=[DataRequired()])
    time = TimeField('Time', validators=[DataRequired()])
    submit = SubmitField('Book Appointment')

class TreatmentForm(FlaskForm):
    diagnosis = TextAreaField('Diagnosis', validators=[Optional()])
    prescription = TextAreaField('Prescription', validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Treatment')
