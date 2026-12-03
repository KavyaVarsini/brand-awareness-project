from datetime import datetime, timezone

from app.extensions import db


class Brand(db.Model):
    """Brands evaluated within each product category."""

    __tablename__ = "brands"
    __table_args__ = (
        db.UniqueConstraint("category_id", "brand_name", name="uq_category_brand_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("product_categories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    brand_name = db.Column(db.String(120), nullable=False, index=True)
    description = db.Column(db.String(255), nullable=True)
    logo_path = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    category = db.relationship("ProductCategory", back_populates="brands")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category_id": self.category_id,
            "category_name": self.category.category_name if self.category else None,
            "brand_name": self.brand_name,
            "description": self.description,
            "logo_path": self.logo_path,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
