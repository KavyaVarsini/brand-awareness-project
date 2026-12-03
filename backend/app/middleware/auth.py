from functools import wraps
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from app.extensions import db
from app.models.admin import Admin
from app.utils.responses import error_response


def admin_required(fn):
    """Ensure the request has a valid, non-revoked JWT belonging to an Admin."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get("role") != "admin":
            return error_response("Administrator privileges are required.", 403)

        admin_id = get_jwt_identity()
        try:
            admin = db.session.get(Admin, int(admin_id))
        except (TypeError, ValueError):
            admin = None

        if not admin or admin.role != "admin":
            return error_response("Administrator account not found or unauthorized.", 403)

        return fn(*args, **kwargs)

    return wrapper
