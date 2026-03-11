from celery import Celery
from celery.schedules import crontab


def create_celery(flask_app):
    celery = Celery(
        flask_app.import_name,
        broker=flask_app.config["CELERY_BROKER_URL"],
        backend=flask_app.config["CELERY_RESULT_BACKEND"],
    )

    celery.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone=flask_app.config.get("CELERY_TIMEZONE", "UTC"),
        enable_utc=False,
        beat_schedule={
            "daily-patient-visit-reminders": {
                "task": "tasks.send_daily_visit_reminders",
                "schedule": crontab(
                    hour=flask_app.config.get("DAILY_REMINDER_HOUR", 8),
                    minute=flask_app.config.get("DAILY_REMINDER_MINUTE", 0),
                ),
            },
            "monthly-doctor-activity-report": {
                "task": "tasks.send_monthly_doctor_activity_reports",
                "schedule": crontab(
                    day_of_month=1,
                    hour=flask_app.config.get("MONTHLY_REPORT_HOUR", 9),
                    minute=flask_app.config.get("MONTHLY_REPORT_MINUTE", 0),
                ),
            },
        },
    )

    class FlaskTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with flask_app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = FlaskTask
    return celery
