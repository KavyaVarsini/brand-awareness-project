import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.extensions import db
from app.models.answer import SurveyAnswer
from app.models.category import ProductCategory
from app.models.question import SurveyQuestion
from app.models.response import SurveyResponse
from app.services.survey_service import generate_submission_id

RESPONDENTS = [
    ("Dharshini", "Female", 19, "KPR", "Bcom CA", "2nd Year UG"),
    ("Durga", "Female", 20, "Kargapam", "Bcom PA", "3rd Year UG"),
    ("Dharaneesh", "Male", 21, "PSG", "Bsc CSDA", "3rd Year UG"),
    ("Vignesh", "Male", 20, "Krishna College", "BCA", "2nd Year UG"),
    ("Dhanush", "Male", 19, "Rathinam", "Bsc AIML", "2nd Year UG"),
    ("Mahalakshmi", "Female", 21, "GRD", "BBA", "3rd Year UG"),
    ("Vijay", "Male", 22, "NGP", "Bcom IT", "Postgraduate (PG)"),
    ("Vishnu", "Male", 18, "KPR", "Bsc CSDA", "1st Year UG"),
    ("Varsshini", "Female", 20, "PSG", "Bcom", "3rd Year UG"),
    ("Priya", "Female", 19, "Kargapam", "Bcom BA", "2nd Year UG"),
    ("Sanjay", "Male", 21, "Krishna College", "BBA", "3rd Year UG"),
    ("Prakash", "Male", 22, "Rathinam", "Bcom CA", "Postgraduate (PG)"),
    ("Senthil", "Male", 20, "GRD", "Bcom PA", "2nd Year UG"),
    ("Kisoth", "Male", 19, "NGP", "BCA", "2nd Year UG"),
    ("Kumar", "Male", 21, "KPR", "Bcom", "3rd Year UG"),
    ("Nitheesh", "Male", 20, "PSG", "Bsc AIML", "2nd Year UG"),
    ("Sudhir", "Male", 19, "Kargapam", "Bcom IT", "1st Year UG"),
    ("Kamalika", "Female", 20, "Krishna College", "Bcom BA", "3rd Year UG"),
    ("Harshini", "Female", 18, "Rathinam", "BBA", "1st Year UG"),
    ("Dhanushree", "Female", 21, "GRD", "Bsc CSDA", "3rd Year UG"),
    ("Hiruthick", "Male", 20, "NGP", "Bsc AIML", "2nd Year UG"),
    ("Pranesh", "Male", 19, "KPR", "BCA", "2nd Year UG"),
    ("Kishore", "Male", 22, "PSG", "Bcom CA", "Postgraduate (PG)"),
    ("Yuvashree", "Female", 20, "Kargapam", "Bcom PA", "3rd Year UG"),
    ("Mithun", "Male", 19, "Krishna College", "Bcom", "2nd Year UG"),
    ("Hari", "Male", 21, "Rathinam", "Bcom IT", "3rd Year UG"),
    ("Meghaa", "Female", 20, "GRD", "Bcom BA", "2nd Year UG"),
    ("Nikithaa", "Female", 19, "NGP", "BBA", "2nd Year UG"),
    ("Keerthi", "Female", 21, "PSG", "Bsc CSDA", "3rd Year UG"),
]

SPENDING_BRACKETS = [
    "Below ₹2,000",
    "₹2,000 – ₹5,000",
    "₹5,001 – ₹10,000",
    "Above ₹10,000",
]

CATEGORY_WEIGHTS = {
    "Smartphones": [("Apple", 34), ("Samsung", 28), ("OnePlus", 18), ("Redmi", 10), ("Vivo", 6), ("Oppo", 4)],
    "Fashion and Apparel": [("Nike", 26), ("Zara", 22), ("Adidas", 18), ("H&M", 16), ("Puma", 10), ("Levi's", 8)],
    "Personal Care and Beauty": [("Minimalist", 24), ("Dove", 22), ("Nivea", 18), ("Mamaearth", 15), ("Lakme", 12), ("Maybelline", 9)],
    "Food and Beverages": [("Amul", 26), ("Cadbury", 24), ("Coca-Cola", 18), ("Starbucks", 14), ("Nestle", 10), ("Pepsi", 8)],
    "Footwear": [("Nike", 30), ("Adidas", 22), ("Puma", 18), ("Crocs", 14), ("Skechers", 9), ("Bata", 7)],
    "E-commerce": [("Amazon", 36), ("Flipkart", 26), ("Myntra", 22), ("Meesho", 10), ("Ajio", 6)],
}

TOP_OF_MIND_MAP = {
    "top_of_mind_smartphones": "Smartphones",
    "top_of_mind_fashion": "Fashion and Apparel",
    "top_of_mind_personal_care": "Personal Care and Beauty",
    "top_of_mind_food_beverages": "Food and Beverages",
    "top_of_mind_footwear": "Footwear",
    "top_of_mind_ecommerce": "E-commerce",
}


def weighted_choice(rng: random.Random, options_weights: list[tuple[str, int]]) -> str:
    items = [x[0] for x in options_weights]
    weights = [x[1] for x in options_weights]
    return rng.choices(items, weights=weights, k=1)[0]


def seed_responses() -> None:
    app = create_app()
    with app.app_context():
        rng = random.Random(20261203)
        questions = SurveyQuestion.query.filter_by(survey_version=1, is_active=True).all()
        q_by_key = {q.question_key: q for q in questions if q.question_key}
        categories = ProductCategory.query.filter_by(is_active=True).all()
        brands_by_cat = {
            c.category_name: [b.brand_name for b in c.brands if b.is_active]
            for c in categories
        }

        now = datetime.now(timezone.utc)
        inserted = 0

        for idx, (name, gender, age, college, course, year) in enumerate(RESPONDENTS, start=1):
            idemp_token = f"seed-student-{idx:02d}"
            if SurveyResponse.query.filter_by(idempotency_token=idemp_token).first():
                continue

            submitted_at = now - timedelta(days=rng.randint(0, 13), hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
            resp = SurveyResponse(
                submission_id=generate_submission_id(),
                idempotency_token=idemp_token,
                respondent_name=name,
                age=age,
                gender=gender,
                college_name=college,
                course=course,
                study_year=year,
                state="Tamil Nadu",
                monthly_spending=rng.choices(SPENDING_BRACKETS, weights=[20, 45, 25, 10], k=1)[0],
                consent=True,
                survey_version=1,
                is_demo=False,
                submitted_at=submitted_at,
            )
            db.session.add(resp)
            db.session.flush()

            # Compute coherent category picks for this respondent
            heard_map = {}
            logo_map = {}
            used_map = {}
            pref_map = {}
            top_of_mind = {}

            for cat_name, available_brands in brands_by_cat.items():
                weights = CATEGORY_WEIGHTS.get(cat_name, [(b, 10) for b in available_brands])
                valid_weights = [(b, w) for b, w in weights if b in available_brands] or [(b, 10) for b in available_brands]

                # Top-of-mind recall & preference
                recall_brand = weighted_choice(rng, valid_weights)
                pref_brand = recall_brand if rng.random() < 0.65 else weighted_choice(rng, valid_weights)
                top_of_mind[cat_name] = recall_brand
                pref_map[cat_name] = pref_brand

                # Heard about (3 to all brands, always includes recall & preferred)
                k_heard = rng.randint(min(3, len(available_brands)), len(available_brands))
                heard_set = set(rng.sample(available_brands, k_heard))
                heard_set.add(recall_brand)
                heard_set.add(pref_brand)
                heard_map[cat_name] = sorted(heard_set)

                # Logo identification (subset of heard)
                heard_list = heard_map[cat_name]
                k_logo = rng.randint(max(2, len(heard_list) // 2), len(heard_list))
                logo_set = set(rng.sample(heard_list, k_logo))
                logo_set.add(recall_brand)
                logo_map[cat_name] = sorted(logo_set)

                # Used brands (1 to 3 of heard, always includes preferred most of the time)
                k_used = rng.randint(1, min(3, len(heard_list)))
                used_set = set(rng.sample(heard_list, k_used))
                if rng.random() < 0.85:
                    used_set.add(pref_brand)
                used_map[cat_name] = sorted(used_set)

            answers_payload = {
                "overall_familiarity": rng.choices(
                    ["Very familiar", "Familiar", "Neutral", "Slightly familiar", "Not familiar"],
                    weights=[38, 42, 12, 6, 2],
                    k=1,
                )[0],
                "recognition_heard": heard_map,
                "recognition_logo": logo_map,
                "recognition_used": used_map,
                "preferred_brands": pref_map,
                "preference_reason": rng.sample(
                    [
                        "Product Quality & Durability",
                        "Value for Money / Pricing",
                        "Brand Reputation & Trust",
                        "Design, Style & Innovation",
                        "Peer & Family Recommendations",
                        "Social Media & Creator Influence",
                        "Easy Availability & Discounts",
                    ],
                    k=rng.randint(2, 3),
                ),
                "prefer_popular_brands": rng.choices(
                    ["Yes, always", "Mostly yes", "Depends on the product", "No, I prefer alternatives"],
                    weights=[24, 38, 30, 8],
                    k=1,
                )[0],
                "switch_brands": rng.choices(
                    ["Yes, definitely", "Maybe, after comparing reviews", "No, I stay loyal to my preferred brand"],
                    weights=[34, 48, 18],
                    k=1,
                )[0],
                "discovery_channels": sorted(
                    set(
                        rng.choices(
                            ["Instagram", "YouTube", "Friends and Family", "Influencers", "Online Advertisements", "Facebook", "Television"],
                            weights=[35, 25, 14, 12, 8, 3, 3],
                            k=rng.randint(2, 4),
                        )
                    )
                ),
                "influencer_effect": rng.choices(
                    ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"],
                    weights=[22, 42, 20, 12, 4],
                    k=1,
                )[0],
                "ad_influence": rng.choices(
                    ["Always", "Often", "Sometimes", "Rarely", "Never"],
                    weights=[12, 34, 38, 12, 4],
                    k=1,
                )[0],
                "follow_brands": rng.choices(
                    ["Yes, regularly", "Yes, a few favourite brands", "Rarely", "No"],
                    weights=[22, 48, 20, 10],
                    k=1,
                )[0],
                "most_influential_platform": rng.choices(
                    ["Instagram", "YouTube", "Friends and Family", "Online Advertisements", "Television", "Facebook"],
                    weights=[46, 28, 11, 9, 4, 2],
                    k=1,
                )[0],
                "ad_frequency": rng.choices(
                    ["Multiple times a day", "Daily", "A few times a week", "Rarely"],
                    weights=[44, 36, 15, 5],
                    k=1,
                )[0],
                "purchase_frequency": rng.choices(
                    ["Weekly", "Monthly", "Every few months", "Only during sales or special occasions", "Rarely"],
                    weights=[10, 36, 30, 18, 6],
                    k=1,
                )[0],
                "primary_purchase_factor": rng.choices(
                    ["Quality", "Price", "Brand Reputation", "Offers and Discounts", "Social Media Influence", "Recommendations", "Product Availability"],
                    weights=[34, 24, 16, 12, 7, 5, 2],
                    k=1,
                )[0],
                "purchased_for_popularity": rng.choices(
                    ["Yes, frequently", "Yes, occasionally", "No"],
                    weights=[22, 52, 26],
                    k=1,
                )[0],
                "willing_pay_more": rng.choices(
                    ["Yes, definitely", "Depends on the product category", "No"],
                    weights=[26, 54, 20],
                    k=1,
                )[0],
                "recommend_preferred_brand": rng.choices(
                    ["Yes, definitely", "Maybe", "No"],
                    weights=[64, 28, 8],
                    k=1,
                )[0],
            }

            for qkey, cat_name in TOP_OF_MIND_MAP.items():
                answers_payload[qkey] = {"brand": top_of_mind[cat_name], "is_other": False}

            if idx % 3 == 0:
                answers_payload["overall_opinion"] = "Social media reels and peer reviews strongly shape which brands students notice first."
                answers_payload["suggestions"] = "Brands should offer transparent student pricing and consistent product quality."

            for qkey, val in answers_payload.items():
                q = q_by_key.get(qkey)
                if not q:
                    continue
                ans_text = None
                ans_json = None
                if isinstance(val, (list, dict)):
                    ans_json = val
                    if isinstance(val, list):
                        ans_text = ", ".join(str(x) for x in val)
                    elif isinstance(val, dict) and "brand" in val:
                        ans_text = str(val["brand"])
                else:
                    ans_text = str(val)

                db.session.add(
                    SurveyAnswer(
                        response_id=resp.id,
                        question_id=q.id,
                        answer_text=ans_text,
                        answer_json=ans_json,
                    )
                )
            inserted += 1

        db.session.commit()
        total = SurveyResponse.query.filter_by(is_demo=False).count()
        print(f"Inserted {inserted} new survey responses. Total recorded responses in DB: {total}")


def seed_responses_if_empty() -> None:
    """Seed the 29 student survey responses only if the database currently has 0 responses."""
    app = create_app()
    with app.app_context():
        existing_count = SurveyResponse.query.count()
        if existing_count > 0:
            print(f"Skipping response seed; database already has {existing_count} responses.")
            return
    seed_responses()


if __name__ == "__main__":
    seed_responses()
