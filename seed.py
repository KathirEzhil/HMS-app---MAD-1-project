from app import create_app
from models import db, User, Doctor, Department
from datetime import datetime

app = create_app()
with app.app_context():

    if Department.query.count() == 0:
        db.session.add(Department(name='Cardiology', description='Heart Department'))
        db.session.commit()
        print("Department added")

    if not User.query.filter_by(email='doc1@hospital.local').first():
        u = User(email='doc1@hospital.local', name='Dr. Alice', role='doctor', contact='9999999999')
        u.set_password('Doctor@123')
        db.session.add(u)
        db.session.commit()

        d = Doctor(user_id=u.id, specialization='Cardiology', availability='Mon-Fri 09:00-12:00')
        db.session.add(d)
        db.session.commit()

        print("Doctor added: doc1@hospital.local / Doctor@123")
    else:
        print("Doctor already exists")
