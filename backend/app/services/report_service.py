import csv
import io
import json

from app.models.question import SurveyQuestion
from app.services.analytics_service import (
    _filter_responses,
    get_automated_findings,
    get_brand_awareness_analytics,
    get_brand_comparison_analytics,
    get_brand_preference_analytics,
    get_college_participation_analytics,
    get_overview_analytics,
    get_purchase_behaviour_analytics,
    get_social_media_analytics,
)
from app.utils.validators import sanitize_csv_cell


def generate_responses_csv(filters: dict | None = None) -> str:
    """Export filtered survey responses to a formula-injection-safe CSV string."""
    responses = _filter_responses(filters)
    questions = (
        SurveyQuestion.query.order_by(SurveyQuestion.section.asc(), SurveyQuestion.display_order.asc(), SurveyQuestion.id.asc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)

    base_headers = [
        "Submission ID",
        "Submitted At (UTC)",
        "Respondent Name",
        "Age",
        "Gender",
        "College Name",
        "Course/Department",
        "Year of Study",
        "State",
        "Monthly Spending",
        "Consent",
        "Survey Version",
    ]
    q_headers = [f"[{q.section}] {q.question_text}" for q in questions]
    writer.writerow([sanitize_csv_cell(h) for h in (base_headers + q_headers)])

    for resp in responses:
        ans_by_qid = {a.question_id: a for a in resp.answers}
        row = [
            resp.submission_id,
            resp.submitted_at.isoformat() if resp.submitted_at else "",
            resp.respondent_name or "Anonymous",
            resp.age,
            resp.gender,
            resp.college_name,
            resp.course,
            resp.study_year,
            resp.state,
            resp.monthly_spending or "",
            "Yes" if resp.consent else "No",
            resp.survey_version,
        ]
        for q in questions:
            ans = ans_by_qid.get(q.id)
            if not ans:
                row.append("")
            elif ans.answer_json is not None:
                if isinstance(ans.answer_json, list):
                    row.append(", ".join(str(x) for x in ans.answer_json))
                else:
                    row.append(json.dumps(ans.answer_json, ensure_ascii=False))
            else:
                row.append(ans.answer_text or "")

        writer.writerow([sanitize_csv_cell(cell) for cell in row])

    return output.getvalue()


def generate_report_summary(filters: dict | None = None) -> dict:
    """Compile a comprehensive structured research report from actual database records."""
    responses = _filter_responses(filters)
    dates = [r.submitted_at for r in responses if r.submitted_at]
    period_start = min(dates).isoformat() if dates else None
    period_end = max(dates).isoformat() if dates else None

    overview = get_overview_analytics(filters)
    awareness = get_brand_awareness_analytics(filters)
    preference = get_brand_preference_analytics(filters)
    social = get_social_media_analytics(filters)
    purchase = get_purchase_behaviour_analytics(filters)
    demographics = get_college_participation_analytics(filters)
    comparison = get_brand_comparison_analytics(filters)
    findings = get_automated_findings(filters)

    return {
        "project_title": "A Study on Brand Awareness of Selected Products Among College Students, with Special Reference to Generation Z.",
        "research_objectives": [
            "To study the level of brand awareness among college students.",
            "To identify the most recognized brands across selected product categories.",
            "To understand the factors influencing brand preferences.",
            "To examine the impact of social media and digital advertising.",
            "To understand the relationship between brand awareness and purchasing decisions.",
        ],
        "methodology_summary": (
            "Descriptive and analytical research design using primary data collected via a structured "
            "multi-section online questionnaire administered to college students belonging to Generation Z. "
            "Brand recall, recognition, preference, usage, and recommendation percentages are computed "
            "with independent denominators excluding missing responses."
        ),
        "sampling_note": (
            "Findings summarize the respondents recorded in the platform database for the selected filters "
            "and should not be extrapolated as representative of all Generation Z students without formal probability sampling."
        ),
        "research_period": {
            "start": period_start,
            "end": period_end,
            "filter_start": (filters or {}).get("start_date"),
            "filter_end": (filters or {}).get("end_date"),
        },
        "sample_information": {
            "total_respondents": len(responses),
            "participating_colleges": overview["kpis"]["participating_colleges"],
            "demographics": demographics,
        },
        "overview": overview["kpis"],
        "brand_awareness_analysis": awareness,
        "brand_preference_analysis": preference,
        "social_media_analysis": social,
        "purchase_behaviour_analysis": purchase,
        "brand_comparison": comparison,
        "research_findings": findings,
    }
