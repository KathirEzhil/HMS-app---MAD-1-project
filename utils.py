# utils.py
from datetime import datetime, timedelta
from models import Appointment, DoctorAvailability

def is_slot_free(doctor_id, date_obj, time_obj):
    conflict = Appointment.query.filter_by(
        doctor_id=doctor_id,
        date=date_obj,
        time=time_obj
    ).filter(Appointment.status != 'Cancelled').first()
    return conflict is None

def generate_slots_for_date(doctor_id, target_date):
    """Return list of available time strings 'HH:MM' for a doctor on a given date."""
    avail = DoctorAvailability.query.filter_by(doctor_id=doctor_id, date=target_date, is_available=True).first()
    slots = []
    if not avail:
        return slots
    current_dt = datetime.combine(target_date, avail.start_time)
    end_dt = datetime.combine(target_date, avail.end_time)
    while current_dt < end_dt:
        t = current_dt.time()
        if is_slot_free(doctor_id, target_date, t):
            slots.append(t.strftime("%H:%M"))
        current_dt += timedelta(minutes=avail.slot_minutes)
    return slots
