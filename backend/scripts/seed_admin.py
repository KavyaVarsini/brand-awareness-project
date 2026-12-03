import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from app.extensions import db
from app.models.admin import Admin
from app.models.settings import ResearchSettings


def seed_admin(name: str | None = None, email: str | None = None, password: str | None = None) -> None:
    app = create_app()
    with app.app_context():
        admin_name = name or os.getenv("ADMIN_NAME", "Research Administrator")
        admin_email = (email or os.getenv("ADMIN_EMAIL", "admin@brandresearch.edu")).strip().lower()
        admin_password = password or os.getenv("ADMIN_PASSWORD")

        if not admin_password:
            if app.config["IS_PRODUCTION"]:
                raise RuntimeError("ADMIN_PASSWORD environment variable must be set when seeding in production.")
            admin_password = "Admin@Research2026"

        existing = Admin.query.filter_by(email=admin_email).first()
        if existing:
            existing.name = admin_name
            existing.set_password(admin_password)
            print(f"Updated existing admin account: {admin_email}")
        else:
            admin = Admin(name=admin_name, email=admin_email, role="admin")
            admin.set_password(admin_password)
            db.session.add(admin)
            print(f"Created admin account: {admin_email}")

        # Seed default research settings if missing
        default_settings = {
            "project_title": "A Study on Brand Awareness of Selected Products Among College Students, with Special Reference to Generation Z.",
            "active_survey_version": "1",
            "min_sample_for_findings": "5",
            "survey_status": "open",
            "academic_institution": "Department of Commerce & Management Studies",
        }
        for key, val in default_settings.items():
            if not ResearchSettings.query.filter_by(setting_name=key).first():
                db.session.add(ResearchSettings(setting_name=key, setting_value=val))

        db.session.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed administrator account and research settings.")
    parser.add_argument("--name", help="Admin display name")
    parser.add_argument("--email", help="Admin email address")
    parser.add_argument("--password", help="Admin password")
    args = parser.parse_args()
    seed_admin(name=args.name, email=args.email, password=args.password)
