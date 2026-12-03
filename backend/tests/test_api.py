import csv
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.config import Config
from app.extensions import db
from app.models.admin import Admin
from scripts.seed_categories import CATEGORIES_DATA
from scripts.seed_questions import QUESTIONS_DATA


class BrandAwarenessAPITestCase(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")

        class TestConfig(Config):
            TESTING = True
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{self.db_path}"

        self.app = create_app(TestConfig)
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            admin = Admin(name="Test Admin", email="admin@brandresearch.edu", role="admin")
            admin.set_password("StrongTestPass123!")
            db.session.add(admin)

            from app.models.brand import Brand
            from app.models.category import ProductCategory
            from app.models.question import SurveyQuestion
            from app.models.settings import ResearchSettings

            db.session.add(ResearchSettings(setting_name="active_survey_version", setting_value="1"))
            db.session.add(ResearchSettings(setting_name="min_sample_for_findings", setting_value="2"))

            for item in CATEGORIES_DATA:
                cat = ProductCategory(category_name=item["category_name"], description=item["description"], is_active=True)
                db.session.add(cat)
                db.session.flush()
                for bname, bdesc in item["brands"]:
                    db.session.add(Brand(category_id=cat.id, brand_name=bname, description=bdesc, is_active=True))

            for q in QUESTIONS_DATA:
                db.session.add(SurveyQuestion(**q, survey_version=1, is_active=True))

            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def _login_admin(self) -> str:
        res = self.client.post(
            "/api/auth/login",
            json={"email": "admin@brandresearch.edu", "password": "StrongTestPass123!"},
        )
        self.assertEqual(res.status_code, 200)
        return res.get_json()["data"]["access_token"]

    def _submit_sample(self, college="ABC College", token="tok-1", smartphone_pref="Apple"):
        payload = {
            "idempotency_token": token,
            "survey_version": 1,
            "profile": {
                "respondent_name": "=CMD|'/C calc'!A0",  # Test CSV formula injection defense
                "age": 20,
                "gender": "Female",
                "college_name": college,
                "course": "B.Com",
                "study_year": "3rd Year UG",
                "state": "Tamil Nadu",
                "monthly_spending": "₹2,000–₹5,000",
                "consent": True,
            },
            "answers": {
                "overall_familiarity": "Very familiar",
                "top_of_mind_smartphones": {"brand": "Apple", "is_other": False},
                "top_of_mind_fashion": {"brand": "Nike", "is_other": False},
                "top_of_mind_personal_care": {"brand": "Dove", "is_other": False},
                "top_of_mind_food_beverages": {"brand": "Amul", "is_other": False},
                "top_of_mind_footwear": {"brand": "Nike", "is_other": False},
                "top_of_mind_ecommerce": {"brand": "Amazon", "is_other": False},
                "recognition_heard": {
                    "Smartphones": ["Apple", "Samsung"],
                    "Fashion and Apparel": ["Nike", "Zara"],
                },
                "recognition_logo": {"Smartphones": ["Apple"]},
                "recognition_used": {"Smartphones": ["Samsung"]},
                "preferred_brands": {"Smartphones": smartphone_pref, "Fashion and Apparel": "Nike"},
                "preference_reason": ["Product Quality & Durability"],
                "prefer_popular_brands": "Yes, always",
                "switch_brands": "Maybe, after comparing reviews",
                "discovery_channels": ["Instagram", "YouTube"],
                "influencer_effect": "Agree",
                "ad_influence": "Often",
                "follow_brands": "Yes, a few favourite brands",
                "most_influential_platform": "Instagram",
                "ad_frequency": "Daily",
                "purchase_frequency": "Monthly",
                "primary_purchase_factor": "Quality",
                "purchased_for_popularity": "Yes, occasionally",
                "willing_pay_more": "Depends on the product category",
                "recommend_preferred_brand": "Yes, definitely",
            },
        }
        return self.client.post("/api/survey/submit", json=payload)

    def test_full_research_workflow(self):
        # 1. Public endpoints
        res_cat = self.client.get("/api/categories")
        self.assertEqual(res_cat.status_code, 200)
        self.assertEqual(len(res_cat.get_json()["data"]), 6)

        res_q = self.client.get("/api/survey/questions")
        self.assertEqual(res_q.status_code, 200)
        self.assertGreaterEqual(len(res_q.get_json()["data"]["questions"]), 25)

        # 2. Protected routes block unauthenticated requests
        self.assertEqual(self.client.get("/api/analytics/overview").status_code, 401)

        # 3. Survey submission + idempotency
        r1 = self._submit_sample(college="PSG College", token="unique-tok-1", smartphone_pref="Apple")
        self.assertEqual(r1.status_code, 201)
        sub_id = r1.get_json()["data"]["submission_id"]

        r_dup = self._submit_sample(college="PSG College", token="unique-tok-1", smartphone_pref="Apple")
        self.assertEqual(r_dup.status_code, 200)
        self.assertTrue(r_dup.get_json()["data"]["duplicate_prevented"])
        self.assertEqual(r_dup.get_json()["data"]["submission_id"], sub_id)

        # 4. Insufficient data findings with 1 response (min threshold is 2)
        token = self._login_admin()
        headers = {"Authorization": f"Bearer {token}"}

        f1 = self.client.get("/api/analytics/findings", headers=headers).get_json()["data"]
        self.assertTrue(f1["insufficient_data"])
        self.assertEqual(f1["message"], "Insufficient data to generate reliable research findings.")

        # 5. Second submission triggers automated findings
        r2 = self._submit_sample(college="Loyola College", token="unique-tok-2", smartphone_pref="Samsung")
        self.assertEqual(r2.status_code, 201)

        ov = self.client.get("/api/analytics/overview", headers=headers).get_json()["data"]
        self.assertEqual(ov["kpis"]["total_responses"], 2)

        dash = self.client.get("/api/analytics/dashboard", headers=headers).get_json()["data"]
        self.assertEqual(dash["overview"]["kpis"]["total_responses"], 2)
        self.assertIn("college_participation", dash)
        self.assertEqual(ov["kpis"]["participating_colleges"], 2)
        self.assertEqual(ov["kpis"]["average_brand_awareness"], 100.0)
        self.assertEqual(ov["kpis"]["leading_social_media_platform"]["platform"], "Instagram")

        comp = self.client.get("/api/analytics/brand-comparison?category=Smartphones", headers=headers).get_json()["data"]
        apple = next(b for b in comp["categories"][0]["brands"] if b["brand_name"] == "Apple")
        self.assertEqual(apple["recall_percentage"], 100.0)
        self.assertEqual(apple["recognition_percentage"], 100.0)
        self.assertEqual(apple["preference_percentage"], 50.0)
        self.assertEqual(apple["recommendation_percentage"], 50.0)

        f2 = self.client.get("/api/analytics/findings", headers=headers).get_json()["data"]
        self.assertFalse(f2["insufficient_data"])
        self.assertGreater(len(f2["findings"]["key_findings"]), 0)

        # 6. CSV export prevents formula injection
        csv_res = self.client.get("/api/admin/responses/export", headers=headers)
        self.assertEqual(csv_res.status_code, 200)
        csv_text = csv_res.data.decode("utf-8")
        rows = list(csv.reader(io.StringIO(csv_text)))
        self.assertEqual(len(rows), 3)
        self.assertTrue(rows[1][2].startswith("'=CMD"))

        # 7. Admin CRUD: Category, Brand, Question versioning, Settings, Report, Logout
        cat_create = self.client.post(
            "/api/admin/categories",
            headers=headers,
            json={"category_name": "Laptops", "description": "Student laptops"},
        )
        self.assertEqual(cat_create.status_code, 201)
        new_cat_id = cat_create.get_json()["data"]["id"]

        brand_create = self.client.post(
            "/api/admin/brands",
            headers=headers,
            json={"category_id": new_cat_id, "brand_name": "Dell", "description": "XPS & Inspiron"},
        )
        self.assertEqual(brand_create.status_code, 201)

        rep_res = self.client.get("/api/admin/report-summary", headers=headers)
        self.assertEqual(rep_res.status_code, 200)
        self.assertEqual(rep_res.get_json()["data"]["sample_information"]["total_respondents"], 2)

        set_res = self.client.put(
            "/api/admin/settings",
            headers=headers,
            json={"settings": {"min_sample_for_findings": "3"}},
        )
        self.assertEqual(set_res.status_code, 200)

        logout_res = self.client.post("/api/auth/logout", headers=headers)
        self.assertEqual(logout_res.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me", headers=headers).status_code, 401)


if __name__ == "__main__":
    unittest.main()
