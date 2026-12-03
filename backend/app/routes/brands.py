import os
import uuid
from flask import Blueprint, current_app, request
from sqlalchemy.orm import joinedload
from werkzeug.utils import secure_filename

from app.extensions import db
from app.middleware.auth import admin_required
from app.models.brand import Brand
from app.models.category import ProductCategory
from app.utils.responses import error_response, success_response
from app.utils.validators import sanitize_text

brands_bp = Blueprint("brands", __name__)


def _allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]


def _save_uploaded_logo(file_storage) -> str | None:
    if not file_storage or not file_storage.filename:
        return None
    if not _allowed_file(file_storage.filename):
        raise ValueError("Unsupported logo image format. Allowed: png, jpg, jpeg, svg, webp.")

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    safe_name = secure_filename(file_storage.filename)
    unique_name = f"brand_{uuid.uuid4().hex[:10]}_{safe_name}"
    file_storage.save(os.path.join(upload_dir, unique_name))
    return f"/api/uploads/{unique_name}"


@brands_bp.get("/api/brands")
def list_brands():
    category_id = request.args.get("category_id")
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"

    query = Brand.query.options(joinedload(Brand.category))
    if category_id and str(category_id).isdigit():
        query = query.filter_by(category_id=int(category_id))
    if not include_inactive:
        query = query.filter_by(is_active=True)

    brands = query.order_by(Brand.category_id.asc(), Brand.brand_name.asc()).all()
    return success_response(data=[b.to_dict() for b in brands], message="Brands retrieved.")


@brands_bp.post("/api/admin/brands")
@admin_required
def create_brand():
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form
        logo_file = request.files.get("logo")
    else:
        data = request.get_json(silent=True) or {}
        logo_file = None

    brand_name = sanitize_text(data.get("brand_name"), 120)
    description = sanitize_text(data.get("description"), 255)
    logo_path = sanitize_text(data.get("logo_path"), 255)
    is_active = str(data.get("is_active", "true")).lower() in ("true", "1", "yes")

    try:
        category_id = int(data.get("category_id"))
    except (TypeError, ValueError):
        return error_response("Valid category_id is required.", 400)

    category = db.session.get(ProductCategory, category_id)
    if not category:
        return error_response("Selected product category does not exist.", 404)

    if not brand_name:
        return error_response("Brand name is required.", 400)

    duplicate = Brand.query.filter(
        Brand.category_id == category_id,
        db.func.lower(Brand.brand_name) == brand_name.lower(),
    ).first()
    if duplicate:
        return error_response("This brand already exists in the selected category.", 409)

    if logo_file:
        try:
            logo_path = _save_uploaded_logo(logo_file)
        except ValueError as exc:
            return error_response(str(exc), 400)

    brand = Brand(
        category_id=category_id,
        brand_name=brand_name,
        description=description,
        logo_path=logo_path,
        is_active=is_active,
    )
    db.session.add(brand)
    db.session.commit()
    return success_response(data=brand.to_dict(), message="Brand created.", status_code=201)


@brands_bp.put("/api/admin/brands/<int:brand_id>")
@admin_required
def update_brand(brand_id: int):
    brand = db.session.get(Brand, brand_id)
    if not brand:
        return error_response("Brand not found.", 404)

    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form
        logo_file = request.files.get("logo")
    else:
        data = request.get_json(silent=True) or {}
        logo_file = None

    target_category_id = brand.category_id
    if "category_id" in data and data.get("category_id") not in (None, ""):
        try:
            target_category_id = int(data.get("category_id"))
        except (TypeError, ValueError):
            return error_response("Invalid category_id.", 400)
        if not db.session.get(ProductCategory, target_category_id):
            return error_response("Target category does not exist.", 404)

    target_name = brand.brand_name
    if "brand_name" in data:
        target_name = sanitize_text(data.get("brand_name"), 120)
        if not target_name:
            return error_response("Brand name cannot be empty.", 400)

    duplicate = Brand.query.filter(
        Brand.category_id == target_category_id,
        db.func.lower(Brand.brand_name) == target_name.lower(),
        Brand.id != brand_id,
    ).first()
    if duplicate:
        return error_response("Another brand with this name already exists in that category.", 409)

    brand.category_id = target_category_id
    brand.brand_name = target_name

    if "description" in data:
        brand.description = sanitize_text(data.get("description"), 255)
    if "logo_path" in data:
        brand.logo_path = sanitize_text(data.get("logo_path"), 255)
    if "is_active" in data:
        brand.is_active = str(data.get("is_active")).lower() in ("true", "1", "yes")

    if logo_file:
        try:
            brand.logo_path = _save_uploaded_logo(logo_file)
        except ValueError as exc:
            return error_response(str(exc), 400)

    db.session.commit()
    return success_response(data=brand.to_dict(), message="Brand updated.")


@brands_bp.delete("/api/admin/brands/<int:brand_id>")
@admin_required
def delete_brand(brand_id: int):
    brand = db.session.get(Brand, brand_id)
    if not brand:
        return error_response("Brand not found.", 404)

    hard_delete = request.args.get("hard", "false").lower() == "true"
    if hard_delete:
        db.session.delete(brand)
        db.session.commit()
        return success_response(message="Brand permanently deleted.")

    brand.is_active = False
    db.session.commit()
    return success_response(data=brand.to_dict(), message="Brand deactivated.")
