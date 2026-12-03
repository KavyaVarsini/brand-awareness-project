import uuid
from datetime import datetime, timezone

from app.extensions import db
from app.models.answer import SurveyAnswer
from app.models.question import SurveyQuestion
from app.models.response import SurveyResponse
from app.models.settings import ResearchSettings
from app.utils.validators import sanitize_text


def get_active_survey_version() -> int:
    setting = ResearchSettings.query.filter_by(setting_name="active_survey_version").first()
    if setting and setting.setting_value:
        try:
            return int(setting.setting_value)
        except ValueError:
            pass
    return 1


def get_survey_questions(version: int | None = None, active_only: bool = True) -> list[SurveyQuestion]:
    query = SurveyQuestion.query
    if version is not None:
        query = query.filter_by(survey_version=version)
    if active_only:
        query = query.filter_by(is_active=True)
    return query.order_by(SurveyQuestion.section.asc(), SurveyQuestion.display_order.asc(), SurveyQuestion.id.asc()).all()


def generate_submission_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uid = uuid.uuid4().hex[:6].upper()
    return f"BRZ-{stamp}-{short_uid}"


def submit_survey_response(payload: dict) -> tuple[dict, int]:
    """Validate and store a complete multi-step survey response in PostgreSQL."""
    if not isinstance(payload, dict):
        return {"success": False, "message": "Invalid JSON payload."}, 400

    idempotency_token = sanitize_text(payload.get("idempotency_token"), 128)
    if idempotency_token:
        existing = SurveyResponse.query.filter_by(idempotency_token=idempotency_token).first()
        if existing:
            return {
                "success": True,
                "message": "Survey response already recorded.",
                "data": {
                    "submission_id": existing.submission_id,
                    "submitted_at": existing.submitted_at.isoformat(),
                    "duplicate_prevented": True,
                },
            }, 200

    profile = payload.get("profile") or {}
    errors: dict[str, str] = {}

    respondent_name = sanitize_text(profile.get("respondent_name"), 120)
    gender = sanitize_text(profile.get("gender"), 40)
    college_name = sanitize_text(profile.get("college_name"), 180)
    course = sanitize_text(profile.get("course"), 120)
    study_year = sanitize_text(profile.get("study_year"), 60)
    state = sanitize_text(profile.get("state"), 100)
    monthly_spending = sanitize_text(profile.get("monthly_spending"), 80)
    consent = bool(profile.get("consent"))

    raw_age = profile.get("age")
    age = None
    try:
        age = int(raw_age)
        if age < 16 or age > 35:
            errors["age"] = "Age must be between 16 and 35 for college student respondents."
    except (TypeError, ValueError):
        errors["age"] = "Please provide a valid numeric age."

    if not gender:
        errors["gender"] = "Gender is required."
    if not college_name:
        errors["college_name"] = "College name is required."
    if not course:
        errors["course"] = "Course or department is required."
    if not study_year:
        errors["study_year"] = "Year of study is required."
    if not state:
        errors["state"] = "State is required."
    if not consent:
        errors["consent"] = "Research consent is required before submitting."

    survey_version = payload.get("survey_version") or get_active_survey_version()
    try:
        survey_version = int(survey_version)
    except (TypeError, ValueError):
        survey_version = get_active_survey_version()

    active_questions = get_survey_questions(version=survey_version, active_only=True)
    if not active_questions:
        active_questions = get_survey_questions(version=None, active_only=True)

    question_map = {q.id: q for q in active_questions}
    raw_answers = payload.get("answers") or {}
    if not isinstance(raw_answers, dict):
        errors["answers"] = "Answers must be a JSON object keyed by question ID."

    if errors:
        return {
            "success": False,
            "message": "Please fix the validation errors in your submission.",
            "errors": errors,
        }, 400

    # Normalize answers keyed by str(question_id) or question_key
    key_to_id = {q.question_key: q.id for q in active_questions if q.question_key}
    normalized_answers: dict[int, object] = {}
    for k, v in raw_answers.items():
        qid = None
        if str(k).isdigit():
            qid = int(k)
        elif k in key_to_id:
            qid = key_to_id[k]
        if qid and qid in question_map:
            normalized_answers[qid] = v

    # Validate required questions
    for q in active_questions:
        if not q.is_required:
            continue
        val = normalized_answers.get(q.id)
        is_empty = False
        if val is None:
            is_empty = True
        elif isinstance(val, str) and not val.strip():
            is_empty = True
        elif isinstance(val, list) and len(val) == 0:
            is_empty = True
        elif isinstance(val, dict):
            # For category_brand_select_map / category_brand_multiselect, require at least one selection
            has_any = any(bool(item) for item in val.values())
            if not has_any:
                is_empty = True
        if is_empty:
            errors[f"question_{q.id}"] = f"Response required: {q.question_text}"

    if errors:
        return {
            "success": False,
            "message": "Please complete all required survey questions.",
            "errors": errors,
        }, 400

    try:
        response_record = SurveyResponse(
            submission_id=generate_submission_id(),
            idempotency_token=idempotency_token,
            respondent_name=respondent_name,
            age=age,
            gender=gender,
            college_name=college_name,
            course=course,
            study_year=study_year,
            state=state,
            monthly_spending=monthly_spending,
            consent=True,
            survey_version=survey_version,
            is_demo=bool(payload.get("is_demo", False)),
        )
        db.session.add(response_record)
        db.session.flush()

        for qid, val in normalized_answers.items():
            answer_text = None
            answer_json = None
            if isinstance(val, (list, dict)):
                answer_json = val
                if isinstance(val, list):
                    answer_text = ", ".join(str(x) for x in val if x is not None)
                elif isinstance(val, dict) and "brand" in val:
                    answer_text = sanitize_text(val.get("brand"), 200)
            else:
                answer_text = sanitize_text(val, 2000)

            if answer_text is not None or answer_json is not None:
                db.session.add(
                    SurveyAnswer(
                        response_id=response_record.id,
                        question_id=qid,
                        answer_text=answer_text,
                        answer_json=answer_json,
                    )
                )

        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return {
        "success": True,
        "message": "Survey response submitted successfully.",
        "data": {
            "id": response_record.id,
            "submission_id": response_record.submission_id,
            "submitted_at": response_record.submitted_at.isoformat(),
            "duplicate_prevented": False,
        },
    }, 201
