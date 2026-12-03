from datetime import datetime, timezone

from app.extensions import db


class ProductCategory(db.Model):
    """Selected product categories studied in the research."""

    __tablename__ = "product_categories"

    id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    image_path = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    brands = db.relationship(
        "Brand",
        back_populates="category",
        cascade="all, delete-orphan",
        order_by="Brand.brand_name",
    )

    def to_dict(self, include_brands: bool = False, active_brands_only: bool = True) -> dict:
        brand_list = self.brands
        if active_brands_only:
            brand_list = [b for b in self.brands if b.is_active]

        data = {
            "id": self.id,
            "category_name": self.category_name,
            "description": self.description,
            "image_path": self.image_path,
            "is_active": self.is_active,
            "brand_count": len(brand_list),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_brands:
            data["brands"] = [b.to_dict() for b in brand_list]
        return data
