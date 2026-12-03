from flask import Blueprint, request

from app.models.category import ProductCategory
from app.services.survey_service import (
    get_active_survey_version,
    get_survey_questions,
    submit_survey_response,
)
from app.utils.responses import error_response, success_response

survey_bp = Blueprint("survey", __name__, url_prefix="/api/survey")


@survey_bp.get("/questions")
def get_questions():
    active_version = get_active_survey_version()
    questions = get_survey_questions(version=active_version, active_only=True)
    if not questions:
        questions = get_survey_questions(version=None, active_only=True)

    categories = ProductCategory.query.filter_by(is_active=True).order_by(ProductCategory.id.asc()).all()
    return success_response(
        data={
            "survey_version": active_version,
            "questions": [q.to_dict() for q in questions],
            "categories": [c.to_dict(include_brands=True, active_brands_only=True) for c in categories],
        },
        message="Active survey questionnaire retrieved.",
    )


@survey_bp.post("/submit")
def submit_survey():
    payload = request.get_json(silent=True)
    if payload is None:
        return error_response("Request body must be valid JSON.", 400)

    result, status_code = submit_survey_response(payload)
    if not result["success"]:
        return error_response(result["message"], status_code, errors=result.get("errors"))
    return success_response(data=result["data"], message=result["message"], status_code=status_code)
