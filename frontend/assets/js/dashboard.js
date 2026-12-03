/**
 * Admin Analytics Dashboard Controller (10 Chart.js Visualizations + 6 KPI Cards + Filters)
 */
(function () {
  function getFiltersFromDom() {
    return {
      start_date: document.getElementById("flt-start-date")?.value || "",
      end_date: document.getElementById("flt-end-date")?.value || "",
      category_id: document.getElementById("flt-category")?.value || "",
      college: document.getElementById("flt-college")?.value || "",
      age_group: document.getElementById("flt-age")?.value || "",
      gender: document.getElementById("flt-gender")?.value || "",
    };
  }

  function populateFilterSelects(options) {
    const catSel = document.getElementById("flt-category");
    const colSel = document.getElementById("flt-college");
    if (catSel && catSel.options.length <= 1 && options.categories) {
      options.categories.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c.id;
        opt.textContent = c.category_name;
        catSel.appendChild(opt);
      });
    }
    if (colSel && colSel.options.length <= 1 && options.colleges) {
      options.colleges.forEach((col) => {
        const opt = document.createElement("option");
        opt.value = col;
        opt.textContent = col;
        colSel.appendChild(opt);
      });
    }
  }

  async function loadDashboardAnalytics() {
    const loadingEl = document.getElementById("dash-loading");
    const errEl = document.getElementById("dash-error");
    const bodyEl = document.getElementById("dash-content");
    const emptyEl = document.getElementById("dash-empty");

    errEl.classList.add("d-none");
    loadingEl.classList.remove("d-none");

    try {
      const qs = ApiClient.buildQuery(getFiltersFromDom());
      const [ovRes, awRes, recRes, prefRes, socRes, purRes, colRes] = await Promise.all([
        ApiClient.apiFetch(`/api/analytics/overview${qs}`, { auth: true }),
        ApiClient.apiFetch(`/api/analytics/brand-awareness${qs}`, { auth: true }),
        ApiClient.apiFetch(`/api/analytics/brand-recognition${qs}`, { auth: true }),
        ApiClient.apiFetch(`/api/analytics/brand-preference${qs}`, { auth: true }),
        ApiClient.apiFetch(`/api/analytics/social-media${qs}`, { auth: true }),
        ApiClient.apiFetch(`/api/analytics/purchase-behaviour${qs}`, { auth: true }),
        ApiClient.apiFetch(`/api/analytics/college-participation${qs}`, { auth: true }),
      ]);

      const ov = ovRes.data;
      populateFilterSelects(ov.filter_options || {});

      const k = ov.kpis;
      document.getElementById("kpi-total-responses").textContent = k.total_responses;
      document.getElementById("kpi-colleges").textContent = k.participating_colleges;
      document.getElementById("kpi-awareness").textContent = `${k.average_brand_awareness}%`;
      document.getElementById("kpi-recognized-brand").textContent = k.most_recognized_brand
        ? `${k.most_recognized_brand.brand_name} (${k.most_recognized_brand.recognition_percentage}%)`
        : "No data";
      document.getElementById("kpi-preferred-category").textContent = k.most_preferred_category
        ? k.most_preferred_category.category_name
        : "No data";
      document.getElementById("kpi-leading-platform").textContent = k.leading_social_media_platform
        ? `${k.leading_social_media_platform.platform} (${k.leading_social_media_platform.percentage}%)`
        : "No data";

      loadingEl.classList.add("d-none");
      bodyEl.classList.remove("d-none");

      if (k.total_responses === 0) {
        emptyEl.classList.remove("d-none");
      } else {
        emptyEl.classList.add("d-none");
      }

      // 1. Brand Awareness by Product Category – Bar Chart
      const catAw = awRes.data.category_awareness || [];
      ChartHelper.renderBarChart(
        "chart-awareness-category",
        catAw.map((c) => c.category_name),
        catAw.map((c) => c.average_recognition_percentage),
        "Avg Recognition %",
        false,
        "%"
      );

      // 2. Most Recognized Brands – Horizontal Bar Chart
      const topRec = (recRes.data.top_recognized_brands || []).slice(0, 10);
      ChartHelper.renderBarChart(
        "chart-most-recognized",
        topRec.map((b) => `${b.brand_name} (${b.category_name.split(" ")[0]})`),
        topRec.map((b) => b.recognition_percentage),
        "Recognition %",
        true,
        "%"
      );

      // 3. Gender Distribution – Doughnut Chart
      const genderDist = colRes.data.gender_distribution || [];
      ChartHelper.renderDoughnutChart(
        "chart-gender",
        genderDist.map((g) => g.label),
        genderDist.map((g) => g.count),
        false
      );

      // 4. Age Distribution – Bar Chart
      const ageDist = colRes.data.age_distribution || [];
      ChartHelper.renderBarChart(
        "chart-age",
        ageDist.map((a) => `${a.label} yrs`),
        ageDist.map((a) => a.count),
        "Students"
      );

      // 5. Social Media Influence – Doughnut Chart
      const socPlat = socRes.data.most_influential_platform || [];
      ChartHelper.renderDoughnutChart(
        "chart-social-influence",
        socPlat.map((p) => p.label),
        socPlat.map((p) => p.count),
        false
      );

      // 6. Brand Preference – Bar Chart
      const topPref = (prefRes.data.top_preferred_brands || []).slice(0, 10);
      ChartHelper.renderBarChart(
        "chart-brand-preference",
        topPref.map((b) => `${b.brand_name}`),
        topPref.map((b) => b.preference_percentage),
        "Preference %",
        false,
        "%"
      );

      // 7. Purchase Frequency – Pie Chart
      const purFreq = purRes.data.purchase_frequency || [];
      ChartHelper.renderDoughnutChart(
        "chart-purchase-frequency",
        purFreq.map((x) => x.label),
        purFreq.map((x) => x.count),
        true
      );

      // 8. Factors Influencing Purchase Decisions – Horizontal Bar Chart
      const factors = purRes.data.primary_purchase_factors || [];
      ChartHelper.renderBarChart(
        "chart-purchase-factors",
        factors.map((f) => f.label),
        factors.map((f) => f.count),
        "Respondents",
        true
      );

      // 9. College-wise Participation – Bar Chart
      const colleges = colRes.data.college_participation || [];
      ChartHelper.renderBarChart(
        "chart-college-participation",
        colleges.map((c) => c.label),
        colleges.map((c) => c.count),
        "Participants"
      );

      // 10. Brand Recognition vs Brand Preference – Comparative Bar Chart
      const compBrands = (recRes.data.top_recognized_brands || []).slice(0, 8);
      ChartHelper.renderGroupedBarChart(
        "chart-recognition-vs-preference",
        compBrands.map((b) => b.brand_name),
        [
          { label: "Recognition %", data: compBrands.map((b) => b.recognition_percentage), color: "#2563EB" },
          { label: "Preference %", data: compBrands.map((b) => b.preference_percentage), color: "#38BDF8" },
        ],
        "%"
      );
    } catch (err) {
      loadingEl.classList.add("d-none");
      errEl.textContent = `Error loading analytics: ${err.message}`;
      errEl.classList.remove("d-none");
    }
  }

  document.addEventListener("DOMContentLoaded", async () => {
    if (!document.getElementById("admin-dashboard-page")) return;
    const session = await AuthHelper.requireAdminSession();
    if (!session) return;

    await loadDashboardAnalytics();

    document.getElementById("btn-apply-filters")?.addEventListener("click", loadDashboardAnalytics);
    document.getElementById("btn-refresh-analytics")?.addEventListener("click", loadDashboardAnalytics);
    document.getElementById("btn-reset-filters")?.addEventListener("click", () => {
      ["flt-start-date", "flt-end-date", "flt-category", "flt-college", "flt-age", "flt-gender"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.value = "";
      });
      loadDashboardAnalytics();
    });
  });
})();
