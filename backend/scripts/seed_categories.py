import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.extensions import db
from app.models.brand import Brand
from app.models.category import ProductCategory

CATEGORIES_DATA = [
    {
        "category_name": "Smartphones",
        "description": "Mobile devices and flagship ecosystems widely adopted by Generation Z for communication, content creation, and academic productivity.",
        "image_path": "assets/images/categories/smartphones.svg",
        "brands": [
            ("Apple", "Premium iOS ecosystem known for flagship hardware and brand prestige."),
            ("Samsung", "Global Android leader offering Galaxy flagship and mid-range series."),
            ("OnePlus", "Performance-focused smartphone brand popular among tech-savvy students."),
            ("Vivo", "Camera-centric smartphones with strong retail and campus visibility."),
            ("Oppo", "Design and photography-driven smartphone lineup."),
            ("Redmi", "Value-driven Xiaomi sub-brand widely adopted in student segments."),
        ],
    },
    {
        "category_name": "Fashion and Apparel",
        "description": "Athleisure, fast-fashion, and denim brands shaping Generation Z self-expression and campus lifestyle choices.",
        "image_path": "assets/images/categories/fashion.svg",
        "brands": [
            ("Nike", "Global sportswear and lifestyle apparel powerhouse."),
            ("Adidas", "Iconic athletic and streetwear apparel brand."),
            ("Puma", "Youth-oriented sportswear and casual fashion label."),
            ("Zara", "Trend-led international fast-fashion apparel retailer."),
            ("H&M", "Accessible contemporary fashion favoured by college students."),
            ("Levi's", "Heritage denim and casualwear brand."),
        ],
    },
    {
        "category_name": "Personal Care and Beauty",
        "description": "Skincare, grooming, and cosmetics brands driven by ingredient transparency and creator-led digital discovery.",
        "image_path": "assets/images/categories/personal-care.svg",
        "brands": [
            ("Nivea", "Trusted everyday skincare and body care brand."),
            ("Dove", "Gentle personal care label known for moisturizing products."),
            ("Lakme", "Leading Indian cosmetics and beauty brand."),
            ("Maybelline", "Global trend-driven makeup brand popular on social platforms."),
            ("Minimalist", "Science-backed active-ingredient skincare brand."),
            ("Mamaearth", "Digital-first natural personal care brand."),
        ],
    },
    {
        "category_name": "Food and Beverages",
        "description": "High-frequency FMCG beverages, dairy, confectionery, and café brands embedded in everyday student routines.",
        "image_path": "assets/images/categories/food-beverages.svg",
        "brands": [
            ("Coca-Cola", "Globally recognized sparkling beverage brand."),
            ("Pepsi", "Youth-focused carbonated beverage brand."),
            ("Nestle", "Multinational food, coffee, and nutrition brand."),
            ("Amul", "Iconic Indian dairy and food cooperative brand."),
            ("Cadbury", "Leading chocolate and confectionery brand."),
            ("Starbucks", "Specialty coffeehouse chain popular for social campus hangouts."),
        ],
    },
    {
        "category_name": "Footwear",
        "description": "Sneakers, sports footwear, and comfort clogs reflecting functional and aspirational youth preferences.",
        "image_path": "assets/images/categories/footwear.svg",
        "brands": [
            ("Nike", "Market-leading athletic and lifestyle sneaker brand."),
            ("Adidas", "Performance running and streetwear footwear."),
            ("Puma", "Sport-lifestyle sneakers with high youth engagement."),
            ("Bata", "Established everyday and formal footwear brand in India."),
            ("Skechers", "Comfort-focused walking and lifestyle footwear."),
            ("Crocs", "Distinctive molded casual clogs popular with Gen Z."),
        ],
    },
    {
        "category_name": "E-commerce",
        "description": "Online marketplaces and fashion commerce platforms where Gen Z discovers, compares, and purchases brands.",
        "image_path": "assets/images/categories/ecommerce.svg",
        "brands": [
            ("Amazon", "Broad-selection e-commerce marketplace with Prime delivery."),
            ("Flipkart", "Major Indian e-commerce platform across electronics and fashion."),
            ("Myntra", "Leading online fashion and lifestyle destination."),
            ("Meesho", "Value-oriented social and budget e-commerce marketplace."),
            ("Ajio", "Curated fashion and trend-forward online retailer."),
        ],
    },
]


def seed_categories() -> None:
    app = create_app()
    with app.app_context():
        created_cats = 0
        created_brands = 0

        for item in CATEGORIES_DATA:
            category = ProductCategory.query.filter_by(category_name=item["category_name"]).first()
            if not category:
                category = ProductCategory(
                    category_name=item["category_name"],
                    description=item["description"],
                    image_path=item["image_path"],
                    is_active=True,
                )
                db.session.add(category)
                db.session.flush()
                created_cats += 1
            else:
                category.description = item["description"]
                category.image_path = item["image_path"]

            for brand_name, brand_desc in item["brands"]:
                brand = Brand.query.filter_by(category_id=category.id, brand_name=brand_name).first()
                if not brand:
                    db.session.add(
                        Brand(
                            category_id=category.id,
                            brand_name=brand_name,
                            description=brand_desc,
                            is_active=True,
                        )
                    )
                    created_brands += 1

        db.session.commit()
        print(f"Seeded categories (new: {created_cats}) and brands (new: {created_brands}).")


if __name__ == "__main__":
    seed_categories()
