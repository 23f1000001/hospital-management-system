import os
import re
import sys
import warnings

from flask import Flask, jsonify, request
from flask_login import current_user
from flask_principal import RoleNeed, UserNeed, identity_loaded
from sqlalchemy import text


BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)


warnings.filterwarnings(
    "ignore",
    message="pkg_resources is deprecated as an API.*",
    category=UserWarning,
)

from config import LocalDevelopmentConfig
from dotenv import load_dotenv
from resources import auth_bp
from routes.availability import availability_bp
from routes.appointment import appointment_bp
from routes.doctor_controls import doctor_bp
from routes.admin_controls import admin_controls_bp
from routes.treatment import treatment_bp
from routes.patient_controls import patient_bp
from celery_utils import create_celery


def migrate_doctor_columns(db):

    try:
        rows = db.session.execute(text("PRAGMA table_info(doctor)")).all()
        columns = [row[1] for row in rows]

        if "profile" not in columns and "bio" in columns:
            db.session.execute(text("ALTER TABLE doctor RENAME COLUMN bio TO profile"))
            db.session.commit()
            rows = db.session.execute(text("PRAGMA table_info(doctor)")).all()
            columns = [row[1] for row in rows]

        if "description" not in columns:
            db.session.execute(text("ALTER TABLE doctor ADD COLUMN description TEXT"))
            db.session.commit()
    except Exception:
        db.session.rollback()


def create_app():
    load_dotenv()
    instance_dir = os.path.join(BACKEND_DIR, "instance")
    os.makedirs(instance_dir, exist_ok=True)
    app = Flask(__name__, instance_path=instance_dir)
    app.config.from_object(LocalDevelopmentConfig)

    allowed_origin_pattern = re.compile(r"^http://(localhost|127\.0\.0\.1):\d+$")

    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            return app.make_default_options_response()

    @app.after_request
    def add_dev_cors_headers(response):
        origin = request.headers.get("Origin")
        if origin and allowed_origin_pattern.match(origin):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers.add("Vary", "Origin")
        return response

    from models import db, User, Role

    db.init_app(app)
    from flask_security.datastore import SQLAlchemyUserDatastore
    from extensions import cache, login_manager, principals, security

    datastore = SQLAlchemyUserDatastore(db, User, Role)
    cache.init_app(app)
    security.init_app(app, datastore=datastore, register_blueprint=False)
    login_manager.init_app(app)
    principals.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
       
        user = User.query.filter_by(fs_uniquifier=str(user_id)).first()
        if user:
            return user
        try:
            return User.query.get(int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"error": "authentication required"}), 401

    @identity_loaded.connect_via(app)
    def on_identity_loaded(sender, identity):
        identity.user = current_user
        if not getattr(current_user, "is_authenticated", False):
            return

        identity.provides.add(UserNeed(current_user.id))
        for role in getattr(current_user, "roles", []) or []:
            identity.provides.add(RoleNeed(role.name))

    app.datastore = datastore

    # blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(availability_bp)
    app.register_blueprint(appointment_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(admin_controls_bp)
    app.register_blueprint(treatment_bp)
    app.register_blueprint(patient_bp)
    with app.app_context():
        db.create_all()
        migrate_doctor_columns(db)
    return app


app = create_app()
celery = create_celery(app)


from tasks import export_tasks  # noqa: F401
from tasks import scheduled_tasks  # noqa: F401


if __name__ == "__main__":
    app.run(debug=True)
