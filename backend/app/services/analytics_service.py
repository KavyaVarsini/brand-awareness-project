from collections import Counter, defaultdict

from sqlalchemy.orm import joinedload

from app.models.answer import SurveyAnswer
from app.models.brand import Brand
from app.models.category import ProductCategory
from app.models.question import SurveyQuestion
from app.models.response import SurveyResponse
from app.models.settings import ResearchSettings
from app.utils.validators import parse_iso_date

FAMILIARITY_SCORES = {
    "Very familiar": 100.0,
    "Familiar": 75.0,
    "Neutral": 50.0,
    "Slightly familiar": 25.0,
    "Not familiar": 0.0,
}

TOP_OF_MIND_KEY_TO_CATEGORY = {
    "top_of_mind_smartphones": "Smartphones",
    "top_of_mind_fashion": "Fashion and Apparel",
    "top_of_mind_personal_care": "Personal Care and Beauty",
    "top_of_mind_food_beverages": "Food and Beverages",
    "top_of_mind_footwear": "Footwear",
    "top_of_mind_ecommerce": "E-commerce",
}


def get_min_sample_threshold() -> int:
    setting = ResearchSettings.query.filter_by(setting_name="min_sample_for_findings").first()
    if setting and setting.setting_value:
        try:
            return max(1, int(setting.setting_value))
        except ValueError:
            pass
    return 5


def _filter_responses(filters: dict | None = None) -> list[SurveyResponse]:
    filters = filters or {}
    query = SurveyResponse.query.options(
        joinedload(SurveyResponse.answers).joinedload(SurveyAnswer.question)
    )

    include_demo = str(filters.get("include_demo", "false")).lower() == "true"
    if not include_demo:
        query = query.filter(SurveyResponse.is_demo.is_(False))

    start_dt = parse_iso_date(filters.get("start_date"), end_of_day=False)
    end_dt = parse_iso_date(filters.get("end_date"), end_of_day=True)
    if start_dt:
        query = query.filter(SurveyResponse.submitted_at >= start_dt)
    if end_dt:
        query = query.filter(SurveyResponse.submitted_at <= end_dt)

    college = (filters.get("college") or "").strip()
    if college and college.lower() != "all":
        query = query.filter(SurveyResponse.college_name == college)

    gender = (filters.get("gender") or "").strip()
    if gender and gender.lower() != "all":
        query = query.filter(SurveyResponse.gender == gender)

    age_group = (filters.get("age_group") or "").strip()
    if age_group and age_group.lower() != "all":
        if age_group == "17-19":
            query = query.filter(SurveyResponse.age.between(16, 19))
        elif age_group == "20-22":
            query = query.filter(SurveyResponse.age.between(20, 22))
        elif age_group == "23-25":
            query = query.filter(SurveyResponse.age.between(23, 25))
        elif age_group == "26+":
            query = query.filter(SurveyResponse.age >= 26)

    return query.order_by(SurveyResponse.submitted_at.desc()).all()


def _extract_answers_by_key(response: SurveyResponse) -> dict[str, SurveyAnswer]:
    result = {}
    for ans in response.answers:
        if ans.question and ans.question.question_key:
            result[ans.question.question_key] = ans
    return result


def _get_category_scope(filters: dict | None = None) -> list[ProductCategory]:
    filters = filters or {}
    query = ProductCategory.query.filter_by(is_active=True).options(joinedload(ProductCategory.brands))
    category_id = filters.get("category_id")
    category_name = (filters.get("category") or filters.get("category_name") or "").strip()
    if category_id and str(category_id).isdigit():
        query = query.filter(ProductCategory.id == int(category_id))
    elif category_name and category_name.lower() != "all":
        query = query.filter(ProductCategory.category_name == category_name)
    return query.order_by(ProductCategory.id.asc()).all()


def _extract_top_of_mind_brand(ans: SurveyAnswer | None) -> str | None:
    if not ans:
        return None
    if isinstance(ans.answer_json, dict) and ans.answer_json.get("brand"):
        return str(ans.answer_json["brand"]).strip()
    if ans.answer_text:
        return ans.answer_text.strip()
    return None


def _compute_brand_metrics_for_categories(
    responses: list[SurveyResponse], categories: list[ProductCategory]
) -> dict[str, list[dict]]:
    """Compute transparent, separate-denominator brand metrics per category."""
    results: dict[str, list[dict]] = {}

    for category in categories:
        cat_name = category.category_name
        active_brands = [b for b in category.brands if b.is_active]

        # Find matching top_of_mind question key if any
        recall_key = None
        for k, mapped_cat in TOP_OF_MIND_KEY_TO_CATEGORY.items():
            if mapped_cat.lower() == cat_name.lower():
                recall_key = k
                break

        recall_counts: Counter[str] = Counter()
        recall_denom = 0

        heard_counts: Counter[str] = Counter()
        heard_denom = 0

        logo_counts: Counter[str] = Counter()
        logo_denom = 0

        unaided_counts: Counter[str] = Counter()
        unaided_denom = 0

        used_counts: Counter[str] = Counter()
        used_denom = 0

        pref_counts: Counter[str] = Counter()
        pref_denom = 0

        rec_counts: Counter[str] = Counter()
        rec_denom = 0

        for resp in responses:
            by_key = _extract_answers_by_key(resp)

            # 1. Recall (Top-of-mind)
            if recall_key and recall_key in by_key:
                brand_val = _extract_top_of_mind_brand(by_key[recall_key])
                if brand_val:
                    recall_denom += 1
                    recall_counts[brand_val] += 1

            # 2. Recognition (Heard)
            if "recognition_heard" in by_key and isinstance(by_key["recognition_heard"].answer_json, dict):
                cat_map = by_key["recognition_heard"].answer_json
                if cat_name in cat_map and isinstance(cat_map[cat_name], list):
                    heard_denom += 1
                    for bname in set(str(x).strip() for x in cat_map[cat_name] if x):
                        heard_counts[bname] += 1

            # 3. Logo Identification
            if "recognition_logo" in by_key and isinstance(by_key["recognition_logo"].answer_json, dict):
                cat_map = by_key["recognition_logo"].answer_json
                if cat_name in cat_map and isinstance(cat_map[cat_name], list):
                    logo_denom += 1
                    for bname in set(str(x).strip() for x in cat_map[cat_name] if x):
                        logo_counts[bname] += 1

            # 4. Unaided Recognition
            if "recognition_unaided" in by_key and isinstance(by_key["recognition_unaided"].answer_json, dict):
                cat_map = by_key["recognition_unaided"].answer_json
                if cat_name in cat_map and isinstance(cat_map[cat_name], list):
                    unaided_denom += 1
                    for bname in set(str(x).strip() for x in cat_map[cat_name] if x):
                        unaided_counts[bname] += 1

            # 5. Brand Usage
            if "recognition_used" in by_key and isinstance(by_key["recognition_used"].answer_json, dict):
                cat_map = by_key["recognition_used"].answer_json
                if cat_name in cat_map and isinstance(cat_map[cat_name], list):
                    used_denom += 1
                    for bname in set(str(x).strip() for x in cat_map[cat_name] if x):
                        used_counts[bname] += 1

            # 6. Brand Preference
            if "preferred_brands" in by_key and isinstance(by_key["preferred_brands"].answer_json, dict):
                cat_map = by_key["preferred_brands"].answer_json
                pref_val = cat_map.get(cat_name)
                if pref_val:
                    pref_denom += 1
                    pref_counts[str(pref_val).strip()] += 1

            # 7. Brand Recommendation (explicit category matrix OR preferred brand + recommend_preferred_brand)
            if "recommended_brands_by_category" in by_key and isinstance(
                by_key["recommended_brands_by_category"].answer_json, dict
            ):
                cat_map = by_key["recommended_brands_by_category"].answer_json
                if cat_name in cat_map and isinstance(cat_map[cat_name], list):
                    rec_denom += 1
                    for bname in set(str(x).strip() for x in cat_map[cat_name] if x):
                        rec_counts[bname] += 1
            elif "recommend_preferred_brand" in by_key and "preferred_brands" in by_key:
                rec_ans = (by_key["recommend_preferred_brand"].answer_text or "").strip()
                pref_map = by_key["preferred_brands"].answer_json
                if rec_ans and isinstance(pref_map, dict) and pref_map.get(cat_name):
                    rec_denom += 1
                    if rec_ans.lower().startswith("yes"):
                        rec_counts[str(pref_map[cat_name]).strip()] += 1

        brand_rows = []
        for brand in active_brands:
            bname = brand.brand_name
            r_cnt = recall_counts.get(bname, 0)
            h_cnt = heard_counts.get(bname, 0)
            l_cnt = logo_counts.get(bname, 0)
            u_cnt = unaided_counts.get(bname, 0)
            use_cnt = used_counts.get(bname, 0)
            p_cnt = pref_counts.get(bname, 0)
            rec_cnt = rec_counts.get(bname, 0)

            recall_pct = round((r_cnt / recall_denom) * 100, 1) if recall_denom else 0.0
            recognition_pct = round((h_cnt / heard_denom) * 100, 1) if heard_denom else 0.0
            logo_pct = round((l_cnt / logo_denom) * 100, 1) if logo_denom else 0.0
            unaided_pct = round((u_cnt / unaided_denom) * 100, 1) if unaided_denom else 0.0
            usage_pct = round((use_cnt / used_denom) * 100, 1) if used_denom else 0.0
            preference_pct = round((p_cnt / pref_denom) * 100, 1) if pref_denom else 0.0
            recommendation_pct = round((rec_cnt / rec_denom) * 100, 1) if rec_denom else 0.0

            # Awareness percentage combines recognition (heard) & unaided/recall presence safely
            awareness_pct = recognition_pct if heard_denom else recall_pct

            brand_rows.append(
                {
                    "brand_id": brand.id,
                    "brand_name": bname,
                    "category_id": category.id,
                    "category_name": cat_name,
                    "awareness_percentage": awareness_pct,
                    "recall_percentage": recall_pct,
                    "recognition_percentage": recognition_pct,
                    "logo_recognition_percentage": logo_pct,
                    "unaided_recognition_percentage": unaided_pct,
                    "preference_percentage": preference_pct,
                    "usage_percentage": usage_pct,
                    "recommendation_percentage": recommendation_pct,
                    "counts": {
                        "recall": {"numerator": r_cnt, "denominator": recall_denom},
                        "recognition": {"numerator": h_cnt, "denominator": heard_denom},
                        "logo": {"numerator": l_cnt, "denominator": logo_denom},
                        "unaided": {"numerator": u_cnt, "denominator": unaided_denom},
                        "usage": {"numerator": use_cnt, "denominator": used_denom},
                        "preference": {"numerator": p_cnt, "denominator": pref_denom},
                        "recommendation": {"numerator": rec_cnt, "denominator": rec_denom},
                    },
                }
            )

        brand_rows.sort(key=lambda x: (x["recognition_percentage"], x["preference_percentage"], x["recall_percentage"]), reverse=True)
        results[cat_name] = brand_rows

    return results


def get_overview_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)
    categories = _get_category_scope(filters)
    all_categories = ProductCategory.query.filter_by(is_active=True).order_by(ProductCategory.id.asc()).all()
    all_colleges = sorted(
        {r.college_name for r in SurveyResponse.query.filter_by(is_demo=False).all() if r.college_name}
    )

    total_responses = len(responses)
    participating_colleges = len({r.college_name.strip().lower() for r in responses if r.college_name})

    # Average Brand Awareness (from Section B overall_familiarity scale)
    familiarity_scores = []
    platform_counter: Counter[str] = Counter()

    for resp in responses:
        by_key = _extract_answers_by_key(resp)
        fam_ans = by_key.get("overall_familiarity")
        if fam_ans and fam_ans.answer_text in FAMILIARITY_SCORES:
            familiarity_scores.append(FAMILIARITY_SCORES[fam_ans.answer_text])

        plat_ans = by_key.get("most_influential_platform")
        if plat_ans and plat_ans.answer_text:
            platform_counter[plat_ans.answer_text.strip()] += 1

    avg_awareness = round(sum(familiarity_scores) / len(familiarity_scores), 1) if familiarity_scores else 0.0

    brand_metrics_map = _compute_brand_metrics_for_categories(responses, categories)
    all_brand_rows = [row for rows in brand_metrics_map.values() for row in rows]

    most_recognized = None
    if all_brand_rows:
        top_rec = max(all_brand_rows, key=lambda r: (r["counts"]["recognition"]["numerator"], r["recognition_percentage"]))
        if top_rec["counts"]["recognition"]["numerator"] > 0:
            most_recognized = {
                "brand_name": top_rec["brand_name"],
                "category_name": top_rec["category_name"],
                "recognition_percentage": top_rec["recognition_percentage"],
                "count": top_rec["counts"]["recognition"]["numerator"],
            }

    # Most Preferred / Aware Category
    category_avg_awareness = []
    for cat_name, rows in brand_metrics_map.items():
        if rows:
            avg_rec = round(sum(r["recognition_percentage"] for r in rows) / len(rows), 1)
            total_pref = sum(r["counts"]["preference"]["numerator"] for r in rows)
            category_avg_awareness.append((cat_name, avg_rec, total_pref))

    most_preferred_category = None
    if category_avg_awareness and total_responses > 0:
        best_cat = max(category_avg_awareness, key=lambda x: (x[1], x[2]))
        if best_cat[1] > 0 or best_cat[2] > 0:
            most_preferred_category = {
                "category_name": best_cat[0],
                "average_recognition_percentage": best_cat[1],
                "preference_responses": best_cat[2],
            }

    leading_platform = None
    if platform_counter:
        plat_name, plat_cnt = platform_counter.most_common(1)[0]
        plat_total = sum(platform_counter.values())
        leading_platform = {
            "platform": plat_name,
            "count": plat_cnt,
            "percentage": round((plat_cnt / plat_total) * 100, 1) if plat_total else 0.0,
        }

    return {
        "kpis": {
            "total_responses": total_responses,
            "participating_colleges": participating_colleges,
            "average_brand_awareness": avg_awareness,
            "most_recognized_brand": most_recognized,
            "most_preferred_category": most_preferred_category,
            "leading_social_media_platform": leading_platform,
        },
        "filter_options": {
            "colleges": all_colleges,
            "categories": [{"id": c.id, "category_name": c.category_name} for c in all_categories],
            "genders": ["Male", "Female", "Non-binary", "Prefer not to say"],
            "age_groups": ["17-19", "20-22", "23-25", "26+"],
        },
    }


def get_brand_awareness_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)
    categories = _get_category_scope(filters)
    brand_metrics = _compute_brand_metrics_for_categories(responses, categories)

    familiarity_counts: Counter[str] = Counter()
    for resp in responses:
        by_key = _extract_answers_by_key(resp)
        fam = by_key.get("overall_familiarity")
        if fam and fam.answer_text:
            familiarity_counts[fam.answer_text.strip()] += 1

    category_awareness = []
    for cat in categories:
        rows = brand_metrics.get(cat.category_name, [])
        avg_rec = round(sum(r["recognition_percentage"] for r in rows) / len(rows), 1) if rows else 0.0
        avg_recall = round(sum(r["recall_percentage"] for r in rows) / len(rows), 1) if rows else 0.0
        top_recall_brand = max(rows, key=lambda r: r["recall_percentage"]) if rows else None
        category_awareness.append(
            {
                "category_id": cat.id,
                "category_name": cat.category_name,
                "average_recognition_percentage": avg_rec,
                "average_recall_share": avg_recall,
                "top_recall_brand": top_recall_brand["brand_name"] if top_recall_brand and top_recall_brand["recall_percentage"] > 0 else None,
                "top_recall_percentage": top_recall_brand["recall_percentage"] if top_recall_brand else 0.0,
            }
        )

    familiarity_order = ["Very familiar", "Familiar", "Neutral", "Slightly familiar", "Not familiar"]
    familiarity_dist = [
        {"label": label, "count": familiarity_counts.get(label, 0)} for label in familiarity_order
    ]

    return {
        "total_responses": len(responses),
        "category_awareness": category_awareness,
        "familiarity_distribution": familiarity_dist,
    }


def get_brand_recognition_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)
    categories = _get_category_scope(filters)
    brand_metrics = _compute_brand_metrics_for_categories(responses, categories)

    flat_brands = []
    for cat_name, rows in brand_metrics.items():
        for r in rows:
            flat_brands.append(r)

    flat_brands.sort(key=lambda x: (x["recognition_percentage"], x["counts"]["recognition"]["numerator"]), reverse=True)

    return {
        "total_responses": len(responses),
        "top_recognized_brands": flat_brands[:15],
        "by_category": brand_metrics,
    }


def get_brand_preference_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)
    categories = _get_category_scope(filters)
    brand_metrics = _compute_brand_metrics_for_categories(responses, categories)

    reason_counts: Counter[str] = Counter()
    popular_pref_counts: Counter[str] = Counter()
    switch_counts: Counter[str] = Counter()

    for resp in responses:
        by_key = _extract_answers_by_key(resp)
        if "preference_reason" in by_key:
            ans = by_key["preference_reason"]
            if isinstance(ans.answer_json, list):
                for item in ans.answer_json:
                    reason_counts[str(item).strip()] += 1
            elif ans.answer_text:
                reason_counts[ans.answer_text.strip()] += 1

        if "prefer_popular_brands" in by_key and by_key["prefer_popular_brands"].answer_text:
            popular_pref_counts[by_key["prefer_popular_brands"].answer_text.strip()] += 1

        if "switch_brands" in by_key and by_key["switch_brands"].answer_text:
            switch_counts[by_key["switch_brands"].answer_text.strip()] += 1

    # Flatten top preferred brands + comparative recognition vs preference
    flat_brands = [row for rows in brand_metrics.values() for row in rows]
    top_preferred = sorted(
        flat_brands,
        key=lambda x: (x["preference_percentage"], x["counts"]["preference"]["numerator"]),
        reverse=True,
    )[:12]

    return {
        "total_responses": len(responses),
        "top_preferred_brands": top_preferred,
        "by_category": brand_metrics,
        "preference_reasons": [{"label": k, "count": v} for k, v in reason_counts.most_common()],
        "prefer_popular_brands": [{"label": k, "count": v} for k, v in popular_pref_counts.most_common()],
        "switch_willingness": [{"label": k, "count": v} for k, v in switch_counts.most_common()],
    }


def get_social_media_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)

    discovery_counts: Counter[str] = Counter()
    platform_counts: Counter[str] = Counter()
    influencer_counts: Counter[str] = Counter()
    ad_influence_counts: Counter[str] = Counter()
    follow_counts: Counter[str] = Counter()
    ad_freq_counts: Counter[str] = Counter()

    for resp in responses:
        by_key = _extract_answers_by_key(resp)

        if "discovery_channels" in by_key:
            ans = by_key["discovery_channels"]
            if isinstance(ans.answer_json, list):
                for ch in ans.answer_json:
                    if ch:
                        discovery_counts[str(ch).strip()] += 1
            elif ans.answer_text:
                for ch in ans.answer_text.split(","):
                    if ch.strip():
                        discovery_counts[ch.strip()] += 1

        for key, counter in [
            ("most_influential_platform", platform_counts),
            ("influencer_effect", influencer_counts),
            ("ad_influence", ad_influence_counts),
            ("follow_brands", follow_counts),
            ("ad_frequency", ad_freq_counts),
        ]:
            if key in by_key and by_key[key].answer_text:
                counter[by_key[key].answer_text.strip()] += 1

    return {
        "total_responses": len(responses),
        "discovery_channels": [{"label": k, "count": v} for k, v in discovery_counts.most_common()],
        "most_influential_platform": [{"label": k, "count": v} for k, v in platform_counts.most_common()],
        "influencer_effect": [{"label": k, "count": v} for k, v in influencer_counts.most_common()],
        "ad_influence": [{"label": k, "count": v} for k, v in ad_influence_counts.most_common()],
        "follow_brands": [{"label": k, "count": v} for k, v in follow_counts.most_common()],
        "ad_frequency": [{"label": k, "count": v} for k, v in ad_freq_counts.most_common()],
    }


def get_purchase_behaviour_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)

    freq_counts: Counter[str] = Counter()
    factor_counts: Counter[str] = Counter()
    popularity_counts: Counter[str] = Counter()
    pay_more_counts: Counter[str] = Counter()
    recommend_counts: Counter[str] = Counter()

    for resp in responses:
        by_key = _extract_answers_by_key(resp)
        for key, counter in [
            ("purchase_frequency", freq_counts),
            ("primary_purchase_factor", factor_counts),
            ("purchased_for_popularity", popularity_counts),
            ("willing_pay_more", pay_more_counts),
            ("recommend_preferred_brand", recommend_counts),
        ]:
            if key in by_key and by_key[key].answer_text:
                counter[by_key[key].answer_text.strip()] += 1

    return {
        "total_responses": len(responses),
        "purchase_frequency": [{"label": k, "count": v} for k, v in freq_counts.most_common()],
        "primary_purchase_factors": [{"label": k, "count": v} for k, v in factor_counts.most_common()],
        "purchased_for_popularity": [{"label": k, "count": v} for k, v in popularity_counts.most_common()],
        "willing_pay_more": [{"label": k, "count": v} for k, v in pay_more_counts.most_common()],
        "recommend_preferred_brand": [{"label": k, "count": v} for k, v in recommend_counts.most_common()],
    }


def get_college_participation_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)

    college_counts: Counter[str] = Counter()
    gender_counts: Counter[str] = Counter()
    age_counts: Counter[int] = Counter()
    year_counts: Counter[str] = Counter()
    state_counts: Counter[str] = Counter()

    for resp in responses:
        if resp.college_name:
            college_counts[resp.college_name.strip()] += 1
        if resp.gender:
            gender_counts[resp.gender.strip()] += 1
        if resp.age:
            age_counts[resp.age] += 1
        if resp.study_year:
            year_counts[resp.study_year.strip()] += 1
        if resp.state:
            state_counts[resp.state.strip()] += 1

    return {
        "total_responses": len(responses),
        "college_participation": [{"label": k, "count": v} for k, v in college_counts.most_common(15)],
        "gender_distribution": [{"label": k, "count": v} for k, v in gender_counts.most_common()],
        "age_distribution": [{"label": str(age), "count": cnt} for age, cnt in sorted(age_counts.items())],
        "study_year_distribution": [{"label": k, "count": v} for k, v in year_counts.most_common()],
        "state_distribution": [{"label": k, "count": v} for k, v in state_counts.most_common()],
    }


def get_brand_comparison_analytics(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)
    categories = _get_category_scope(filters)
    brand_metrics = _compute_brand_metrics_for_categories(responses, categories)

    return {
        "total_responses": len(responses),
        "categories": [
            {
                "id": c.id,
                "category_name": c.category_name,
                "brands": brand_metrics.get(c.category_name, []),
            }
            for c in categories
        ],
        "metric_definitions": {
            "brand_recall_percentage": "(Respondents naming brand first / Valid category recall respondents) × 100",
            "brand_recognition_percentage": "(Respondents recognizing brand / Valid recognition question respondents) × 100",
            "brand_preference_percentage": "(Respondents selecting brand as preferred / Valid category preference respondents) × 100",
            "brand_usage_percentage": "(Respondents reporting brand usage / Valid usage question respondents) × 100",
            "brand_recommendation_percentage": "(Respondents recommending brand / Valid recommendation respondents) × 100",
        },
    }


def get_automated_findings(filters: dict | None = None) -> dict:
    responses = _filter_responses(filters)
    categories = _get_category_scope(filters)
    total = len(responses)
    min_threshold = get_min_sample_threshold()

    if total < min_threshold:
        return {
            "insufficient_data": True,
            "message": "Insufficient data to generate reliable research findings.",
            "sample_size": total,
            "minimum_required": min_threshold,
            "findings": {
                "key_findings": [],
                "category_observations": [],
                "consumer_behaviour": [],
                "social_media_influence": [],
                "brand_comparison_summaries": [],
            },
        }

    brand_metrics = _compute_brand_metrics_for_categories(responses, categories)
    awareness = get_brand_awareness_analytics(filters)
    social = get_social_media_analytics(filters)
    purchase = get_purchase_behaviour_analytics(filters)

    key_findings = []
    category_observations = []
    consumer_behaviour = []
    social_media_influence = []
    brand_comparison_summaries = []

    # Category-wise recognition & preference leaders
    for cat_name, rows in brand_metrics.items():
        if not rows:
            continue
        top_rec = max(rows, key=lambda r: (r["counts"]["recognition"]["numerator"], r["recognition_percentage"]))
        if top_rec["counts"]["recognition"]["numerator"] > 0:
            c = top_rec["counts"]["recognition"]
            stmt = (
                f"The brand with the highest recognition in the {cat_name} category is "
                f"{top_rec['brand_name']} ({top_rec['recognition_percentage']}%)."
            )
            category_observations.append(
                {
                    "category": cat_name,
                    "title": f"{cat_name} Recognition Leader",
                    "statement": stmt,
                    "supporting_responses": c["numerator"],
                    "denominator": c["denominator"],
                    "percentage": top_rec["recognition_percentage"],
                }
            )

        top_pref = max(rows, key=lambda r: (r["counts"]["preference"]["numerator"], r["preference_percentage"]))
        if top_pref["counts"]["preference"]["numerator"] > 0:
            p = top_pref["counts"]["preference"]
            stmt = (
                f"The most preferred brand in {cat_name} is {top_pref['brand_name']} "
                f"({top_pref['preference_percentage']}% of valid category responses)."
            )
            brand_comparison_summaries.append(
                {
                    "category": cat_name,
                    "title": f"{cat_name} Preference Leader",
                    "statement": stmt,
                    "supporting_responses": p["numerator"],
                    "denominator": p["denominator"],
                    "percentage": top_pref["preference_percentage"],
                }
            )

            # Compare recognition vs preference gap
            if top_rec["brand_name"] != top_pref["brand_name"]:
                brand_comparison_summaries.append(
                    {
                        "category": cat_name,
                        "title": f"{cat_name} Recognition vs Preference Divergence",
                        "statement": (
                            f"In {cat_name}, {top_rec['brand_name']} leads in brand recognition "
                            f"({top_rec['recognition_percentage']}%), whereas {top_pref['brand_name']} leads in "
                            f"active brand preference ({top_pref['preference_percentage']}%)."
                        ),
                        "supporting_responses": p["denominator"],
                        "denominator": total,
                        "percentage": top_pref["preference_percentage"],
                    }
                )

    # Highest average awareness category
    cat_aw = [c for c in awareness["category_awareness"] if c["average_recognition_percentage"] > 0]
    if cat_aw:
        best_cat = max(cat_aw, key=lambda x: x["average_recognition_percentage"])
        key_findings.append(
            {
                "title": "Highest Brand Awareness Category",
                "statement": (
                    f"The product category with the highest average brand recognition is "
                    f"{best_cat['category_name']} ({best_cat['average_recognition_percentage']}% average recognition across listed brands)."
                ),
                "supporting_responses": total,
                "denominator": total,
                "percentage": best_cat["average_recognition_percentage"],
            }
        )

    # Leading discovery channel
    if social["discovery_channels"]:
        top_disc = social["discovery_channels"][0]
        pct = round((top_disc["count"] / total) * 100, 1)
        stmt = f"The leading source of brand discovery among respondents is {top_disc['label']} ({pct}%)."
        key_findings.append(
            {
                "title": "Primary Brand Discovery Channel",
                "statement": stmt,
                "supporting_responses": top_disc["count"],
                "denominator": total,
                "percentage": pct,
            }
        )
        social_media_influence.append(
            {
                "title": "Top Discovery Source",
                "statement": stmt,
                "supporting_responses": top_disc["count"],
                "denominator": total,
                "percentage": pct,
            }
        )

    # Leading influential platform
    if social["most_influential_platform"]:
        top_plat = social["most_influential_platform"][0]
        plat_denom = sum(x["count"] for x in social["most_influential_platform"])
        pct = round((top_plat["count"] / plat_denom) * 100, 1) if plat_denom else 0.0
        social_media_influence.append(
            {
                "title": "Most Influential Platform",
                "statement": (
                    f"{top_plat['label']} is reported as the most influential platform shaping brand choices "
                    f"({pct}% of respondents answering the platform question)."
                ),
                "supporting_responses": top_plat["count"],
                "denominator": plat_denom,
                "percentage": pct,
            }
        )

    # Leading purchase factor
    if purchase["primary_purchase_factors"]:
        top_fac = purchase["primary_purchase_factors"][0]
        fac_denom = sum(x["count"] for x in purchase["primary_purchase_factors"])
        pct = round((top_fac["count"] / fac_denom) * 100, 1) if fac_denom else 0.0
        stmt = f"The most influential factor when choosing a brand is {top_fac['label']} ({pct}%)."
        key_findings.append(
            {
                "title": "Primary Purchase Decision Factor",
                "statement": stmt,
                "supporting_responses": top_fac["count"],
                "denominator": fac_denom,
                "percentage": pct,
            }
        )
        consumer_behaviour.append(
            {
                "title": "Dominant Purchasing Criterion",
                "statement": stmt,
                "supporting_responses": top_fac["count"],
                "denominator": fac_denom,
                "percentage": pct,
            }
        )

    # Willingness to pay more
    if purchase["willing_pay_more"]:
        top_pay = purchase["willing_pay_more"][0]
        pay_denom = sum(x["count"] for x in purchase["willing_pay_more"])
        pct = round((top_pay["count"] / pay_denom) * 100, 1) if pay_denom else 0.0
        consumer_behaviour.append(
            {
                "title": "Price Premium Attitude",
                "statement": (
                    f"Regarding paying more for well-known brands, '{top_pay['label']}' was the most common response "
                    f"({pct}% of respondents)."
                ),
                "supporting_responses": top_pay["count"],
                "denominator": pay_denom,
                "percentage": pct,
            }
        )

    # Add top smartphone / fashion findings explicitly into key_findings if available
    for cat_obs in category_observations[:2]:
        key_findings.append(cat_obs)

    return {
        "insufficient_data": False,
        "message": "Automated rule-based statistical findings generated from recorded responses.",
        "sample_size": total,
        "minimum_required": min_threshold,
        "disclaimer": (
            "Observations reflect descriptive statistical distributions within the collected sample only "
            "and do not imply causal relationships or universal generalization beyond participating respondents."
        ),
        "findings": {
            "key_findings": key_findings,
            "category_observations": category_observations,
            "consumer_behaviour": consumer_behaviour,
            "social_media_influence": social_media_influence,
            "brand_comparison_summaries": brand_comparison_summaries,
        },
    }
