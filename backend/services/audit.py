from flask import request
from models import db, AuditLog


def get_actor_user_id(default_user_id=1):
    """
    Resolve actor user id from request context.
    Dev fallback is user id 1 (admin seed user) when not provided.
    """
    value = request.headers.get("X-Actor-User-Id")
    if value is None:
        payload = request.get_json(silent=True) or {}
        value = payload.get("actor_user_id")

    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default_user_id)


def add_audit_log(user_id, action, entity, details=None):
    log = AuditLog(user_id=user_id, action=action, entity=entity, details=details)
    db.session.add(log)
