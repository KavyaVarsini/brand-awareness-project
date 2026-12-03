from flask import Blueprint, request

from app.middleware.auth import admin_required
from app.services.analytics_service import (
    get_automated_findings,
    get_brand_awareness_analytics,
    get_brand_comparison_analytics,
    get_brand_preference_analytics,
    get_brand_recognition_analytics,
    get_college_participation_analytics,
    get_overview_analytics,
    get_purchase_behaviour_analytics,
    get_social_media_analytics,
)
from app.utils.responses import success_response

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _extract_filters() -> dict:
    return {
        "start_date": request.args.get("start_date"),
        "end_date": request.args.get("end_date"),
        "category_id": request.args.get("category_id"),
        "category": request.args.get("category"),
        "college": request.args.get("college"),
        "age_group": request.args.get("age_group"),
        "gender": request.args.get("gender"),
        "include_demo": request.args.get("include_demo", "false"),
    }


@analytics_bp.get("/public-insights")
def public_insights():
    """Safe, anonymized aggregate statistics for the public Research Insights page (no PII)."""
    filters = {"include_demo": "false"}
    overview = get_overview_analytics(filters)
    awareness = get_brand_awareness_analytics(filters)
    social = get_social_media_analytics(filters)
    purchase = get_purchase_behaviour_analytics(filters)
    findings = get_automated_findings(filters)
    return success_response(
        data={
            "kpis": {
                "total_responses": overview["kpis"]["total_responses"],
                "participating_colleges": overview["kpis"]["participating_colleges"],
                "average_brand_awareness": overview["kpis"]["average_brand_awareness"],
                "most_recognized_brand": overview["kpis"]["most_recognized_brand"],
                "leading_social_media_platform": overview["kpis"]["leading_social_media_platform"],
            },
            "category_awareness": awareness["category_awareness"],
            "familiarity_distribution": awareness["familiarity_distribution"],
            "discovery_channels": social["discovery_channels"],
            "primary_purchase_factors": purchase["primary_purchase_factors"],
            "findings": findings,
        },
        message="Public anonymized research insights retrieved.",
    )


@analytics_bp.get("/dashboard")
@admin_required
def dashboard_bundle():
    """Return all dashboard KPIs and chart datasets in one request."""
    filters = _extract_filters()
    return success_response(
        data={
            "overview": get_overview_analytics(filters),
            "brand_awareness": get_brand_awareness_analytics(filters),
            "brand_recognition": get_brand_recognition_analytics(filters),
            "brand_preference": get_brand_preference_analytics(filters),
            "social_media": get_social_media_analytics(filters),
            "purchase_behaviour": get_purchase_behaviour_analytics(filters),
            "college_participation": get_college_participation_analytics(filters),
        },
        message="Dashboard analytics bundle retrieved.",
    )


@analytics_bp.get("/overview")
@admin_required
def overview():
    return success_response(data=get_overview_analytics(_extract_filters()), message="Overview analytics retrieved.")


@analytics_bp.get("/brand-awareness")
@admin_required
def brand_awareness():
    return success_response(
        data=get_brand_awareness_analytics(_extract_filters()),
        message="Brand awareness analytics retrieved.",
    )


@analytics_bp.get("/brand-recognition")
@admin_required
def brand_recognition():
    return success_response(
        data=get_brand_recognition_analytics(_extract_filters()),
        message="Brand recognition analytics retrieved.",
    )


@analytics_bp.get("/brand-preference")
@admin_required
def brand_preference():
    return success_response(
        data=get_brand_preference_analytics(_extract_filters()),
        message="Brand preference analytics retrieved.",
    )


@analytics_bp.get("/social-media")
@admin_required
def social_media():
    return success_response(
        data=get_social_media_analytics(_extract_filters()),
        message="Social media influence analytics retrieved.",
    )


@analytics_bp.get("/purchase-behaviour")
@admin_required
def purchase_behaviour():
    return success_response(
        data=get_purchase_behaviour_analytics(_extract_filters()),
        message="Purchase behaviour analytics retrieved.",
    )


@analytics_bp.get("/college-participation")
@admin_required
def college_participation():
    return success_response(
        data=get_college_participation_analytics(_extract_filters()),
        message="College and demographic participation analytics retrieved.",
    )


@analytics_bp.get("/findings")
@admin_required
def findings():
    return success_response(
        data=get_automated_findings(_extract_filters()),
        message="Automated research findings retrieved.",
    )


@analytics_bp.get("/brand-comparison")
@admin_required
def brand_comparison():
    return success_response(
        data=get_brand_comparison_analytics(_extract_filters()),
        message="Brand comparison analytics retrieved.",
    )
