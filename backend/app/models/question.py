from datetime import datetime, timezone

from app.extensions import db


class SurveyQuestion(db.Model):
    """Configurable survey questions organized by research section and version."""

    __tablename__ = "survey_questions"

    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(100), nullable=False, index=True)
    question_key = db.Column(db.String(100), nullable=True, index=True)
    question_text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(50), nullable=False)
    options = db.Column(db.JSON, nullable=True)
    is_required = db.Column(db.Boolean, nullable=False, default=True)
    display_order = db.Column(db.Integer, nullable=False, default=1, index=True)
    survey_version = db.Column(db.Integer, nullable=False, default=1, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    answers = db.relationship("SurveyAnswer", back_populates="question")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "section": self.section,
            "question_key": self.question_key,
            "question_text": self.question_text,
            "question_type": self.question_type,
            "options": self.options if self.options is not None else [],
            "is_required": self.is_required,
            "display_order": self.display_order,
            "survey_version": self.survey_version,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
