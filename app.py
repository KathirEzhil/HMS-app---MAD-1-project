# app.py
from flask import Flask
from config import Config
from models import db, User
from flask_login import LoginManager

login_manager = LoginManager()
login_manager.login_view = 'main.login'

def create_app():
    app = Flask(__name__,template_folder='templates',static_folder='static')
    app.config.from_object(Config)
    db.init_app(app)
    login_manager.init_app(app)

    # Import and register blueprint
    from routes import bp as main_bp
    app.register_blueprint(main_bp)

    # ensure DB is created and admin exists
    with app.app_context():
        db.create_all()
        # ensure schema updates (add columns when model changed)
        ensure_user_contact_column()
        try:
            # import here to avoid circular import
            from models import Appointment
            # ensure appointment columns exist
            from sqlalchemy import inspect, text
            inspector = inspect(db.engine)
            if 'appointment' in inspector.get_table_names() or 'appointment' in [t.lower() for t in inspector.get_table_names()]:
                cols = [c['name'] for c in inspector.get_columns('appointment')]
            else:
                # fallback: check created tables for Appointment's table name
                cols = []

            needed = [('reason', "VARCHAR(255)"), ('diagnosis', "TEXT"), ('prescription', "TEXT"), ('notes', "TEXT")]
            for col, coltype in needed:
                if col not in cols:
                    with db.engine.connect() as conn:
                        conn.execute(text(f"ALTER TABLE appointment ADD COLUMN {col} {coltype}"))
                        try:
                            conn.commit()
                        except Exception:
                            pass
        except Exception:
            # ignore if inspection fails (fresh DB will be created by models)
            pass

        create_admin_if_not_exists()

    return app



@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))
def ensure_user_contact_column():
    # Ensure the `contact` column exists in the `user` table. If it doesn't,
    # add it. This helps when the model was updated after the DB was created.
    from sqlalchemy import inspect, text
    inspector = inspect(db.engine)
    if 'user' in inspector.get_table_names():
        cols = [c['name'] for c in inspector.get_columns('user')]
        if 'contact' not in cols:
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE user ADD COLUMN contact VARCHAR(20)"))
                try:
                    conn.commit()
                except Exception:
                    # some DBAPI drivers may not support explicit commit here
                    pass


def create_admin_if_not_exists():
    from models import User
    admin_email = 'admin@hospital.local'
    admin = User.query.filter_by(email=admin_email).first()
    if not admin:
        admin = User(email=admin_email, role='admin', name='Super Admin', contact='0000000000')
        admin.set_password('Admin@123')
        from models import db
        db.session.add(admin)
        db.session.commit()



# ----------------- ADD THIS PART -----------------
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
