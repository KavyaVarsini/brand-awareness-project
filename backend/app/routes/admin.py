from flask import Blueprint, Response, request
from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.middleware.auth import admin_required
from app.models.answer import SurveyAnswer
from app.models.question import SurveyQuestion
from app.models.response import SurveyResponse
from app.models.settings import ResearchSettings
from app.services.report_service import generate_report_summary, generate_responses_csv
from app.utils.responses import error_response, success_response
from app.utils.validators import parse_iso_date, sanitize_text

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

ALLOWED_QUESTION_TYPES = {
    "radio",
    "checkbox",
    "dropdown",
    "multiselect",
    "text",
    "textarea",
    "category_brand_select",
    "category_brand_select_map",
    "category_brand_multiselect",
}


# ---------------- QUESTIONNAIRE MANAGEMENT ----------------

@admin_bp.get("/questions")
@admin_required
def list_questions():
    section = request.args.get("section")
    version = request.args.get("version")
    query = SurveyQuestion.query
    if section:
        query = query.filter_by(section=section)
    if version and str(version).isdigit():
        query = query.filter_by(survey_version=int(version))

    questions = query.order_by(
        SurveyQuestion.survey_version.desc(),
        SurveyQuestion.section.asc(),
        SurveyQuestion.display_order.asc(),
        SurveyQuestion.id.asc(),
    ).all()
    return success_response(data=[q.to_dict() for q in questions], message="Survey questions retrieved.")


@admin_bp.post("/questions")
@admin_required
def create_question():
    data = request.get_json(silent=True) or {}
    section = sanitize_text(data.get("section"), 100)
    question_text = sanitize_text(data.get("question_text"), 1000)
    question_type = sanitize_text(data.get("question_type"), 50)
    question_key = sanitize_text(data.get("question_key"), 100)
    options = data.get("options") if isinstance(data.get("options"), list) else []
    is_required = bool(data.get("is_required", True))
    is_active = bool(data.get("is_active", True))

    try:
        display_order = int(data.get("display_order", 1))
        survey_version = int(data.get("survey_version", 1))
    except (TypeError, ValueError):
        return error_response("display_order and survey_version must be integers.", 400)

    if not section or not question_text or not question_type:
        return error_response("section, question_text, and question_type are required.", 400)
    if question_type not in ALLOWED_QUESTION_TYPES:
        return error_response(f"Unsupported question_type. Allowed: {', '.join(sorted(ALLOWED_QUESTION_TYPES))}", 400)

    question = SurveyQuestion(
        section=section,
        question_key=question_key,
        question_text=question_text,
        question_type=question_type,
        options=options,
        is_required=is_required,
        display_order=display_order,
        survey_version=survey_version,
        is_active=is_active,
    )
    db.session.add(question)
    db.session.commit()
    return success_response(data=question.to_dict(), message="Survey question created.", status_code=201)


@admin_bp.put("/questions/<int:question_id>")
@admin_required
def update_question(question_id: int):
    question = db.session.get(SurveyQuestion, question_id)
    if not question:
        return error_response("Question not found.", 404)

    data = request.get_json(silent=True) or {}

    # If answers already exist and admin requests creating a new version to preserve historical interpretation:
    preserve_version = bool(data.get("create_new_version", False))
    has_answers = SurveyAnswer.query.filter_by(question_id=question_id).first() is not None

    if preserve_version and has_answers:
        new_version = int(data.get("survey_version") or (question.survey_version + 1))
        new_q = SurveyQuestion(
            section=sanitize_text(data.get("section"), 100) or question.section,
            question_key=sanitize_text(data.get("question_key"), 100) or question.question_key,
            question_text=sanitize_text(data.get("question_text"), 1000) or question.question_text,
            question_type=sanitize_text(data.get("question_type"), 50) or question.question_type,
            options=data.get("options") if isinstance(data.get("options"), list) else question.options,
            is_required=bool(data.get("is_required", question.is_required)),
            display_order=int(data.get("display_order", question.display_order)),
            survey_version=new_version,
            is_active=bool(data.get("is_active", True)),
        )
        question.is_active = False
        db.session.add(new_q)
        db.session.commit()
        return success_response(
            data=new_q.to_dict(),
            message="New question version created to preserve historical response interpretation.",
        )

    if "section" in data:
        question.section = sanitize_text(data.get("section"), 100) or question.section
    if "question_text" in data:
        text = sanitize_text(data.get("question_text"), 1000)
        if not text:
            return error_response("question_text cannot be empty.", 400)
        question.question_text = text
    if "question_type" in data:
        qtype = sanitize_text(data.get("question_type"), 50)
        if qtype not in ALLOWED_QUESTION_TYPES:
            return error_response("Unsupported question_type.", 400)
        question.question_type = qtype
    if "options" in data and isinstance(data.get("options"), list):
        question.options = data.get("options")
    if "is_required" in data:
        question.is_required = bool(data.get("is_required"))
    if "is_active" in data:
        question.is_active = bool(data.get("is_active"))
    if "display_order" in data:
        question.display_order = int(data.get("display_order"))
    if "survey_version" in data:
        question.survey_version = int(data.get("survey_version"))

    db.session.commit()
    return success_response(data=question.to_dict(), message="Survey question updated.")


@admin_bp.delete("/questions/<int:question_id>")
@admin_required
def delete_question(question_id: int):
    question = db.session.get(SurveyQuestion, question_id)
    if not question:
        return error_response("Question not found.", 404)

    has_answers = SurveyAnswer.query.filter_by(question_id=question_id).first() is not None
    if has_answers:
        question.is_active = False
        db.session.commit()
        return success_response(
            data=question.to_dict(),
            message="Question has existing responses and was deactivated to preserve historical data.",
        )

    db.session.delete(question)
    db.session.commit()
    return success_response(message="Question deleted.")


# ---------------- SURVEY RESPONSE MANAGEMENT ----------------

def _build_response_query(args):
    query = SurveyResponse.query.options(
        joinedload(SurveyResponse.answers).joinedload(SurveyAnswer.question)
    )
    include_demo = args.get("include_demo", "false").lower() == "true"
    if not include_demo:
        query = query.filter(SurveyResponse.is_demo.is_(False))

    search = (args.get("search") or "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                SurveyResponse.college_name.ilike(pattern),
                SurveyResponse.submission_id.ilike(pattern),
                SurveyResponse.course.ilike(pattern),
                SurveyResponse.state.ilike(pattern),
            )
        )

    start_dt = parse_iso_date(args.get("start_date"), end_of_day=False)
    end_dt = parse_iso_date(args.get("end_date"), end_of_day=True)
    if start_dt:
        query = query.filter(SurveyResponse.submitted_at >= start_dt)
    if end_dt:
        query = query.filter(SurveyResponse.submitted_at <= end_dt)

    gender = (args.get("gender") or "").strip()
    if gender and gender.lower() != "all":
        query = query.filter(SurveyResponse.gender == gender)

    return query


@admin_bp.get("/responses")
@admin_required
def list_responses():
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 15))))
    category_filter = (request.args.get("category") or "").strip()

    query = _build_response_query(request.args).order_by(SurveyResponse.submitted_at.desc())

    if category_filter and category_filter.lower() != "all":
        all_rows = query.all()
        filtered = []
        for resp in all_rows:
            matched = False
            for ans in resp.answers:
                if isinstance(ans.answer_json, dict) and category_filter in ans.answer_json and ans.answer_json[category_filter]:
                    matched = True
                    break
            if matched:
                filtered.append(resp)
        total = len(filtered)
        start_idx = (page - 1) * per_page
        items = filtered[start_idx : start_idx + per_page]
    else:
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        total = pagination.total
        items = pagination.items

    return success_response(
        data=[r.to_dict(include_answers=False) for r in items],
        message="Survey responses retrieved.",
        meta={
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max(1, (total + per_page - 1) // per_page),
        },
    )


@admin_bp.get("/responses/export")
@admin_required
def export_responses_csv():
    filters = {
        "start_date": request.args.get("start_date"),
        "end_date": request.args.get("end_date"),
        "college": request.args.get("college"),
        "gender": request.args.get("gender"),
        "age_group": request.args.get("age_group"),
        "include_demo": request.args.get("include_demo", "false"),
    }
    csv_data = generate_responses_csv(filters)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=brand_awareness_survey_responses.csv"},
    )


@admin_bp.get("/responses/<int:response_id>")
@admin_required
def get_response_detail(response_id: int):
    resp = (
        SurveyResponse.query.options(joinedload(SurveyResponse.answers).joinedload(SurveyAnswer.question))
        .filter_by(id=response_id)
        .first()
    )
    if not resp:
        return error_response("Survey response not found.", 404)
    return success_response(data=resp.to_dict(include_answers=True), message="Survey response details retrieved.")


@admin_bp.delete("/responses/<int:response_id>")
@admin_required
def delete_response(response_id: int):
    resp = db.session.get(SurveyResponse, response_id)
    if not resp:
        return error_response("Survey response not found.", 404)
    db.session.delete(resp)
    db.session.commit()
    return success_response(message="Survey response deleted.")


# ---------------- REPORTS & SETTINGS ----------------

@admin_bp.get("/report-summary")
@admin_required
def report_summary():
    filters = {
        "start_date": request.args.get("start_date"),
        "end_date": request.args.get("end_date"),
        "category_id": request.args.get("category_id"),
        "category": request.args.get("category"),
        "college": request.args.get("college"),
        "age_group": request.args.get("age_group"),
        "gender": request.args.get("gender"),
        "include_demo": request.args.get("include_demo", "false"),
    }
    return success_response(data=generate_report_summary(filters), message="Research report summary generated.")


@admin_bp.get("/settings")
@admin_required
def get_settings():
    settings = ResearchSettings.query.order_by(ResearchSettings.setting_name.asc()).all()
    return success_response(data=[s.to_dict() for s in settings], message="Research settings retrieved.")


@admin_bp.put("/settings")
@admin_required
def update_settings():
    data = request.get_json(silent=True) or {}
    updates = data.get("settings") if isinstance(data.get("settings"), dict) else data
    if not isinstance(updates, dict) or not updates:
        return error_response("Provide settings key-value pairs to update.", 400)

    updated = []
    for key, value in updates.items():
        clean_key = sanitize_text(key, 100)
        if not clean_key:
            continue
        setting = ResearchSettings.query.filter_by(setting_name=clean_key).first()
        if not setting:
            setting = ResearchSettings(setting_name=clean_key)
            db.session.add(setting)
        setting.setting_value = "" if value is None else str(value).strip()
        updated.append(setting)

    db.session.commit()
    return success_response(data=[s.to_dict() for s in updated], message="Settings updated successfully.")
