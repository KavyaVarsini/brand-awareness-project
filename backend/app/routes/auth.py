from flask import Blueprint, request
from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity, jwt_required

from app.extensions import db, revoked_jtis
from app.middleware.auth import admin_required
from app.models.admin import Admin
from app.utils.responses import error_response, success_response
from app.utils.validators import validate_email

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not validate_email(email) or not password:
        return error_response("Valid email and password are required.", 400)

    admin = Admin.query.filter_by(email=email).first()
    if not admin or not admin.check_password(password):
        return error_response("Invalid email or password.", 401)

    access_token = create_access_token(
        identity=str(admin.id),
        additional_claims={"role": admin.role, "email": admin.email},
    )
    return success_response(
        data={
            "access_token": access_token,
            "admin": admin.to_dict(),
        },
        message="Login successful.",
    )


@auth_bp.get("/me")
@admin_required
def get_me():
    admin = db.session.get(Admin, int(get_jwt_identity()))
    if not admin:
        return error_response("Admin not found.", 404)
    return success_response(data=admin.to_dict(), message="Authenticated admin profile.")


@auth_bp.post("/logout")
@jwt_required()
def logout():
    jti = get_jwt().get("jti")
    if jti:
        revoked_jtis.add(jti)
    return success_response(message="Logged out successfully.")
