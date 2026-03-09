from flask import Flask, jsonify
from config import LocalDevelopmentConfig
from dotenv import load_dotenv
from flask_cors import CORS
from resources import auth_bp
from routes.availability import availability_bp
from routes.appointment import appointment_bp
from routes.doctor_controls import doctor_bp
from routes.admin_controls import admin_controls_bp
from routes.treatment import treatment_bp
from routes.patient_controls import patient_bp


def create_app():
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(LocalDevelopmentConfig)
    # Allow Vue dev server to call backend APIs during local development.
    CORS(
        app,
        resources={
            r"/*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]}
        },
    )
    from models import db, User, Role

    db.init_app(app)
    from flask_security.datastore import SQLAlchemyUserDatastore
    from extensions import security

    datastore = SQLAlchemyUserDatastore(db, User, Role)
    security.init_app(app, datastore=datastore, register_blueprint=True)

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
    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
