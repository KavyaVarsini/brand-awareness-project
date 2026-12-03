from flask import Blueprint, request
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.middleware.auth import admin_required
from app.models.category import ProductCategory
from app.utils.responses import error_response, success_response
from app.utils.validators import sanitize_text

categories_bp = Blueprint("categories", __name__)


@categories_bp.get("/api/categories")
def list_categories():
    include_brands = request.args.get("include_brands", "true").lower() == "true"
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"

    query = ProductCategory.query.options(joinedload(ProductCategory.brands))
    if not include_inactive:
        query = query.filter_by(is_active=True)

    categories = query.order_by(ProductCategory.id.asc()).all()
    data = [
        c.to_dict(include_brands=include_brands, active_brands_only=not include_inactive)
        for c in categories
    ]
    return success_response(data=data, message="Product categories retrieved.")


@categories_bp.post("/api/admin/categories")
@admin_required
def create_category():
    data = request.get_json(silent=True) or {}
    category_name = sanitize_text(data.get("category_name"), 120)
    description = sanitize_text(data.get("description"), 1000)
    image_path = sanitize_text(data.get("image_path"), 255)
    is_active = bool(data.get("is_active", True))

    if not category_name:
        return error_response("Category name is required.", 400)

    existing = ProductCategory.query.filter(
        db.func.lower(ProductCategory.category_name) == category_name.lower()
    ).first()
    if existing:
        return error_response("A product category with this name already exists.", 409)

    category = ProductCategory(
        category_name=category_name,
        description=description,
        image_path=image_path,
        is_active=is_active,
    )
    db.session.add(category)
    db.session.commit()
    return success_response(data=category.to_dict(include_brands=True), message="Category created.", status_code=201)


@categories_bp.put("/api/admin/categories/<int:category_id>")
@admin_required
def update_category(category_id: int):
    category = db.session.get(ProductCategory, category_id)
    if not category:
        return error_response("Category not found.", 404)

    data = request.get_json(silent=True) or {}
    if "category_name" in data:
        new_name = sanitize_text(data.get("category_name"), 120)
        if not new_name:
            return error_response("Category name cannot be empty.", 400)
        duplicate = ProductCategory.query.filter(
            db.func.lower(ProductCategory.category_name) == new_name.lower(),
            ProductCategory.id != category_id,
        ).first()
        if duplicate:
            return error_response("Another category already uses this name.", 409)
        category.category_name = new_name

    if "description" in data:
        category.description = sanitize_text(data.get("description"), 1000)
    if "image_path" in data:
        category.image_path = sanitize_text(data.get("image_path"), 255)
    if "is_active" in data:
        category.is_active = bool(data.get("is_active"))

    db.session.commit()
    return success_response(data=category.to_dict(include_brands=True, active_brands_only=False), message="Category updated.")


@categories_bp.delete("/api/admin/categories/<int:category_id>")
@admin_required
def delete_category(category_id: int):
    category = db.session.get(ProductCategory, category_id)
    if not category:
        return error_response("Category not found.", 404)

    hard_delete = request.args.get("hard", "false").lower() == "true"
    if hard_delete:
        db.session.delete(category)
        db.session.commit()
        return success_response(message="Category permanently deleted.")

    category.is_active = False
    for brand in category.brands:
        brand.is_active = False
    db.session.commit()
    return success_response(data=category.to_dict(include_brands=True, active_brands_only=False), message="Category deactivated.")
