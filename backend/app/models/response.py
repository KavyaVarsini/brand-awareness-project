from datetime import datetime, timezone

from app.extensions import db


class SurveyResponse(db.Model):
    """Primary survey response metadata and respondent profile."""

    __tablename__ = "survey_responses"

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    idempotency_token = db.Column(db.String(128), unique=True, nullable=True, index=True)
    respondent_name = db.Column(db.String(120), nullable=True)
    age = db.Column(db.Integer, nullable=False, index=True)
    gender = db.Column(db.String(40), nullable=False, index=True)
    college_name = db.Column(db.String(180), nullable=False, index=True)
    course = db.Column(db.String(120), nullable=False)
    study_year = db.Column(db.String(60), nullable=False)
    state = db.Column(db.String(100), nullable=False, index=True)
    monthly_spending = db.Column(db.String(80), nullable=True)
    consent = db.Column(db.Boolean, nullable=False, default=False)
    survey_version = db.Column(db.Integer, nullable=False, default=1)
    is_demo = db.Column(db.Boolean, nullable=False, default=False, index=True)
    submitted_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    answers = db.relationship(
        "SurveyAnswer",
        back_populates="response",
        cascade="all, delete-orphan",
        order_by="SurveyAnswer.id",
    )

    def to_dict(self, include_answers: bool = False) -> dict:
        data = {
            "id": self.id,
            "submission_id": self.submission_id,
            "respondent_name": self.respondent_name or "Anonymous",
            "age": self.age,
            "gender": self.gender,
            "college_name": self.college_name,
            "course": self.course,
            "study_year": self.study_year,
            "state": self.state,
            "monthly_spending": self.monthly_spending,
            "consent": self.consent,
            "survey_version": self.survey_version,
            "is_demo": self.is_demo,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
        }
        if include_answers:
            data["answers"] = [a.to_dict() for a in self.answers]
        return data
