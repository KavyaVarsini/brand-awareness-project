from app.extensions import db


class SurveyAnswer(db.Model):
    """Normalized answer linked to a survey response and question."""

    __tablename__ = "survey_answers"
    __table_args__ = (
        db.Index("ix_survey_answers_resp_q", "response_id", "question_id"),
    )

    id = db.Column(db.Integer, primary_key=True)
    response_id = db.Column(
        db.Integer,
        db.ForeignKey("survey_responses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id = db.Column(
        db.Integer,
        db.ForeignKey("survey_questions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    answer_text = db.Column(db.Text, nullable=True)
    answer_json = db.Column(db.JSON, nullable=True)

    response = db.relationship("SurveyResponse", back_populates="answers")
    question = db.relationship("SurveyQuestion", back_populates="answers")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "response_id": self.response_id,
            "question_id": self.question_id,
            "section": self.question.section if self.question else None,
            "question_key": self.question.question_key if self.question else None,
            "question_text": self.question.question_text if self.question else None,
            "question_type": self.question.question_type if self.question else None,
            "answer_text": self.answer_text,
            "answer_json": self.answer_json,
        }
