# recreate_db.py
from app import create_app
from models import db, User
import sys

app = create_app()

with app.app_context():
    print("Dropping existing tables (if any)...")
    db.drop_all()
    print("Creating tables...")
    db.create_all()

    # Create admin if missing
    admin_email = "admin@hospital.local"
    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        print("Creating default admin user...")
        admin = User(name="Super Admin", email=admin_email, role="admin", contact="0000000000")
        admin.set_password("Admin@123")
        db.session.add(admin)
        db.session.commit()
        print("Admin created: email=admin@hospital.local password=Admin@123")
    else:
        print("Admin already exists:", admin_email)

    print("Done.")
