from functools import wraps

from flask import jsonify
from flask_login import current_user, login_required


def _current_user_roles():
    if not getattr(current_user, "is_authenticated", False):
        return set()
    return {str(role.name).lower() for role in (getattr(current_user, "roles", []) or [])}


def _has_any_allowed_role(allowed_roles):
    allowed = {str(role).lower() for role in allowed_roles}
    return bool(_current_user_roles() & allowed)


def require_roles(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if not _has_any_allowed_role(allowed_roles):
                return jsonify({"error": "forbidden"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def enforce_roles(*allowed_roles):
    if not current_user.is_authenticated:
        return jsonify({"error": "authentication required"}), 401

    if not _has_any_allowed_role(allowed_roles):
        return jsonify({"error": "forbidden"}), 403

    return None
