from flask_login import current_user

from models import AuditLog, db


def get_actor_user_id():
    """The signed-in user. Never taken from the request, so logs can't be spoofed."""
    return current_user.id


def add_audit_log(user_id, action, entity, details=None):
    log = AuditLog(user_id=user_id, action=action, entity=entity, details=details)
    db.session.add(log)
