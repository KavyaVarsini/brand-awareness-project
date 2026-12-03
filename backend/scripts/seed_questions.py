import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.extensions import db
from app.models.question import SurveyQuestion

QUESTIONS_DATA = [
    # SECTION B – BRAND AWARENESS
    {
        "section": "Section B – Brand Awareness",
        "question_key": "overall_familiarity",
        "question_text": "How familiar are you with different brands available in the market?",
        "question_type": "radio",
        "options": ["Very familiar", "Familiar", "Neutral", "Slightly familiar", "Not familiar"],
        "is_required": True,
        "display_order": 1,
    },
    {
        "section": "Section B – Brand Awareness",
        "question_key": "top_of_mind_smartphones",
        "question_text": "Which smartphone brand comes to your mind first?",
        "question_type": "category_brand_select",
        "options": ["Smartphones"],
        "is_required": True,
        "display_order": 2,
    },
    {
        "section": "Section B – Brand Awareness",
        "question_key": "top_of_mind_fashion",
        "question_text": "Which fashion brand comes to your mind first?",
        "question_type": "category_brand_select",
        "options": ["Fashion and Apparel"],
        "is_required": True,
        "display_order": 3,
    },
    {
        "section": "Section B – Brand Awareness",
        "question_key": "top_of_mind_personal_care",
        "question_text": "Which personal care brand comes to your mind first?",
        "question_type": "category_brand_select",
        "options": ["Personal Care and Beauty"],
        "is_required": True,
        "display_order": 4,
    },
    {
        "section": "Section B – Brand Awareness",
        "question_key": "top_of_mind_food_beverages",
        "question_text": "Which food and beverage brand comes to your mind first?",
        "question_type": "category_brand_select",
        "options": ["Food and Beverages"],
        "is_required": True,
        "display_order": 5,
    },
    {
        "section": "Section B – Brand Awareness",
        "question_key": "top_of_mind_footwear",
        "question_text": "Which footwear brand comes to your mind first?",
        "question_type": "category_brand_select",
        "options": ["Footwear"],
        "is_required": True,
        "display_order": 6,
    },
    {
        "section": "Section B – Brand Awareness",
        "question_key": "top_of_mind_ecommerce",
        "question_text": "Which e-commerce brand comes to your mind first?",
        "question_type": "category_brand_select",
        "options": ["E-commerce"],
        "is_required": True,
        "display_order": 7,
    },

    # SECTION C – BRAND RECOGNITION
    {
        "section": "Section C – Brand Recognition",
        "question_key": "recognition_heard",
        "question_text": "Which of the listed brands have you heard about?",
        "question_type": "category_brand_multiselect",
        "options": [],
        "is_required": True,
        "display_order": 1,
    },
    {
        "section": "Section C – Brand Recognition",
        "question_key": "recognition_logo",
        "question_text": "Which brand logos can you identify?",
        "question_type": "category_brand_multiselect",
        "options": [],
        "is_required": True,
        "display_order": 2,
    },
    {
        "section": "Section C – Brand Recognition",
        "question_key": "recognition_used",
        "question_text": "Have you used any of these brands?",
        "question_type": "category_brand_multiselect",
        "options": [],
        "is_required": True,
        "display_order": 3,
    },

    # SECTION D – BRAND PREFERENCE
    {
        "section": "Section D – Brand Preference",
        "question_key": "preferred_brands",
        "question_text": "Which brand do you prefer in each product category?",
        "question_type": "category_brand_select_map",
        "options": [],
        "is_required": True,
        "display_order": 1,
    },
    {
        "section": "Section D – Brand Preference",
        "question_key": "preference_reason",
        "question_text": "Why do you prefer that particular brand?",
        "question_type": "checkbox",
        "options": [
            "Product Quality & Durability",
            "Value for Money / Pricing",
            "Brand Reputation & Trust",
            "Design, Style & Innovation",
            "Peer & Family Recommendations",
            "Social Media & Creator Influence",
            "Easy Availability & Discounts",
        ],
        "is_required": True,
        "display_order": 2,
    },
    {
        "section": "Section D – Brand Preference",
        "question_key": "prefer_popular_brands",
        "question_text": "Do you prefer popular brands over lesser-known brands?",
        "question_type": "radio",
        "options": ["Yes, always", "Mostly yes", "Depends on the product", "No, I prefer alternatives"],
        "is_required": True,
        "display_order": 3,
    },
    {
        "section": "Section D – Brand Preference",
        "question_key": "switch_brands",
        "question_text": "Would you switch brands if another brand offered better quality or price?",
        "question_type": "radio",
        "options": ["Yes, definitely", "Maybe, after comparing reviews", "No, I stay loyal to my preferred brand"],
        "is_required": True,
        "display_order": 4,
    },

    # SECTION E – SOCIAL MEDIA AND ADVERTISING INFLUENCE
    {
        "section": "Section E – Social Media and Advertising Influence",
        "question_key": "discovery_channels",
        "question_text": "Where do you usually discover new brands?",
        "question_type": "checkbox",
        "options": [
            "Instagram",
            "YouTube",
            "Facebook",
            "Television",
            "Friends and Family",
            "Influencers",
            "Online Advertisements",
            "Other",
        ],
        "is_required": True,
        "display_order": 1,
    },
    {
        "section": "Section E – Social Media and Advertising Influence",
        "question_key": "influencer_effect",
        "question_text": "Do social media influencers affect your brand awareness?",
        "question_type": "radio",
        "options": ["Strongly Agree", "Agree", "Neutral", "Disagree", "Strongly Disagree"],
        "is_required": True,
        "display_order": 2,
    },
    {
        "section": "Section E – Social Media and Advertising Influence",
        "question_key": "ad_influence",
        "question_text": "Do advertisements influence your purchase decisions?",
        "question_type": "radio",
        "options": ["Always", "Often", "Sometimes", "Rarely", "Never"],
        "is_required": True,
        "display_order": 3,
    },
    {
        "section": "Section E – Social Media and Advertising Influence",
        "question_key": "follow_brands",
        "question_text": "Do you follow brands on social media?",
        "question_type": "radio",
        "options": ["Yes, regularly", "Yes, a few favourite brands", "Rarely", "No"],
        "is_required": True,
        "display_order": 4,
    },
    {
        "section": "Section E – Social Media and Advertising Influence",
        "question_key": "most_influential_platform",
        "question_text": "Which platform influences your brand choices the most?",
        "question_type": "dropdown",
        "options": [
            "Instagram",
            "YouTube",
            "Facebook",
            "Television",
            "Friends and Family",
            "Online Advertisements",
            "Other",
        ],
        "is_required": True,
        "display_order": 5,
    },
    {
        "section": "Section E – Social Media and Advertising Influence",
        "question_key": "ad_frequency",
        "question_text": "How frequently do you encounter brand advertisements online?",
        "question_type": "radio",
        "options": ["Multiple times a day", "Daily", "A few times a week", "Rarely", "Never"],
        "is_required": True,
        "display_order": 6,
    },

    # SECTION F – PURCHASING BEHAVIOUR
    {
        "section": "Section F – Purchasing Behaviour",
        "question_key": "purchase_frequency",
        "question_text": "How often do you purchase branded products?",
        "question_type": "radio",
        "options": ["Weekly", "Monthly", "Every few months", "Only during sales or special occasions", "Rarely"],
        "is_required": True,
        "display_order": 1,
    },
    {
        "section": "Section F – Purchasing Behaviour",
        "question_key": "primary_purchase_factor",
        "question_text": "What is your primary factor when choosing a brand?",
        "question_type": "radio",
        "options": [
            "Price",
            "Quality",
            "Brand Reputation",
            "Offers and Discounts",
            "Social Media Influence",
            "Recommendations",
            "Product Availability",
        ],
        "is_required": True,
        "display_order": 2,
    },
    {
        "section": "Section F – Purchasing Behaviour",
        "question_key": "purchased_for_popularity",
        "question_text": "Have you purchased a product because of its brand popularity?",
        "question_type": "radio",
        "options": ["Yes, frequently", "Yes, occasionally", "No"],
        "is_required": True,
        "display_order": 3,
    },
    {
        "section": "Section F – Purchasing Behaviour",
        "question_key": "willing_pay_more",
        "question_text": "Are you willing to pay more for a well-known brand?",
        "question_type": "radio",
        "options": ["Yes, definitely", "Depends on the product category", "No"],
        "is_required": True,
        "display_order": 4,
    },
    {
        "section": "Section F – Purchasing Behaviour",
        "question_key": "recommend_preferred_brand",
        "question_text": "Would you recommend your preferred brand to others?",
        "question_type": "radio",
        "options": ["Yes, definitely", "Maybe", "No"],
        "is_required": True,
        "display_order": 5,
    },

    # SECTION G – FEEDBACK
    {
        "section": "Section G – Feedback",
        "question_key": "overall_opinion",
        "question_text": "Overall opinion about brand awareness among college students",
        "question_type": "textarea",
        "options": [],
        "is_required": False,
        "display_order": 1,
    },
    {
        "section": "Section G – Feedback",
        "question_key": "suggestions",
        "question_text": "Suggestions for brands targeting Generation Z consumers",
        "question_type": "textarea",
        "options": [],
        "is_required": False,
        "display_order": 2,
    },
]

REMOVED_DUPLICATE_KEYS = [
    "recognition_ads",
    "recognition_unaided",
    "brand_purchase_frequency_pref",
    "recommended_brands_by_category",
    "additional_comments",
]


def seed_questions() -> None:
    app = create_app()
    with app.app_context():
        # Deactivate or remove redundant/duplicate questions if previously seeded
        for dup_key in REMOVED_DUPLICATE_KEYS:
            dup_q = SurveyQuestion.query.filter_by(question_key=dup_key, survey_version=1).first()
            if dup_q:
                if dup_q.answers:
                    dup_q.is_active = False
                else:
                    db.session.delete(dup_q)

        created = 0
        for item in QUESTIONS_DATA:
            existing = SurveyQuestion.query.filter_by(
                question_key=item["question_key"],
                survey_version=1,
            ).first()
            if not existing:
                db.session.add(
                    SurveyQuestion(
                        section=item["section"],
                        question_key=item["question_key"],
                        question_text=item["question_text"],
                        question_type=item["question_type"],
                        options=item["options"],
                        is_required=item["is_required"],
                        display_order=item["display_order"],
                        survey_version=1,
                        is_active=True,
                    )
                )
                created += 1
            else:
                existing.display_order = item["display_order"]

        db.session.commit()
        print(f"Seeded survey questions (new: {created}).")


if __name__ == "__main__":
    seed_questions()
