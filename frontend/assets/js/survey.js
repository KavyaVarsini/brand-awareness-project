/**
 * Multi-Step Survey Questionnaire Engine (Sections A – G)
 * Loads live questions and categories/brands from Flask API, saves progress in sessionStorage,
 * validates required fields, prevents accidental duplicate submissions with idempotency token.
 */
(function () {
  const STORAGE_KEY = "brandpulse_survey_draft_v1";
  const TOKEN_KEY = "brandpulse_survey_idempotency";

  const SECTIONS_ORDER = [
    "Section A – Respondent Profile",
    "Section B – Brand Awareness",
    "Section C – Brand Recognition",
    "Section D – Brand Preference",
    "Section E – Social Media and Advertising Influence",
    "Section F – Purchasing Behaviour",
    "Section G – Feedback",
  ];

  const INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Delhi (NCT)",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jammu & Kashmir", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Puducherry", "Punjab", "Rajasthan", "Sikkim",
    "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal", "Other",
  ];

  let surveyMeta = {
    survey_version: 1,
    questions: [],
    categories: [],
  };

  let state = {
    step: 0,
    profile: {
      respondent_name: "",
      age: "",
      gender: "",
      college_name: "",
      course: "",
      study_year: "",
      state: "",
      monthly_spending: "",
      consent: false,
    },
    answers: {},
  };

  function getOrCreateIdempotencyToken() {
    let tok = sessionStorage.getItem(TOKEN_KEY);
    if (!tok) {
      tok = (window.crypto && crypto.randomUUID)
        ? crypto.randomUUID()
        : `idemp-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
      sessionStorage.setItem(TOKEN_KEY, tok);
    }
    return tok;
  }

  function loadDraft() {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object") {
          state = {
            step: Number.isInteger(parsed.step) ? parsed.step : 0,
            profile: Object.assign({}, state.profile, parsed.profile || {}),
            answers: parsed.answers || {},
          };
        }
      }
    } catch (_e) {
      // ignore corrupted draft
    }
  }

  function saveDraft() {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (_e) {
      // ignore storage quota errors
    }
  }

  function getAvailableSections() {
    const dynamicSections = [];
    surveyMeta.questions.forEach((q) => {
      if (!dynamicSections.includes(q.section)) {
        dynamicSections.push(q.section);
      }
    });
    const ordered = ["Section A – Respondent Profile"];
    SECTIONS_ORDER.slice(1).forEach((sec) => {
      if (dynamicSections.includes(sec)) ordered.push(sec);
    });
    dynamicSections.forEach((sec) => {
      if (!ordered.includes(sec)) ordered.push(sec);
    });
    return ordered;
  }

  function renderProgressBar(sections) {
    const progressEl = document.getElementById("survey-progress-header");
    if (!progressEl) return;
    const totalSteps = sections.length;
    const pct = Math.round(((state.step + 1) / totalSteps) * 100);
    const currentTitle = sections[state.step] || "";

    const dotsHtml = sections
      .map((sec, idx) => {
        const cls = idx === state.step ? "active" : idx < state.step ? "done" : "";
        const shortLetter = sec.replace("Section ", "").charAt(0) || String(idx + 1);
        return `
          <div class="d-flex flex-column align-items-center text-center" style="min-width:44px">
            <div class="step-dot ${cls}">${idx < state.step ? '<i class="fa-solid fa-check"></i>' : UIUtils.escapeHtml(shortLetter)}</div>
          </div>
        `;
      })
      .join("");

    progressEl.innerHTML = `
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
          <span class="ai-sub-badge mb-1">STEP ${state.step + 1} OF ${totalSteps}</span>
          <h5 class="mb-0">${UIUtils.escapeHtml(currentTitle)}</h5>
        </div>
        <div class="text-end">
          <div class="fw-bold text-primary">${pct}% Completed</div>
          <small class="text-muted-custom">Estimated time: 5–7 mins</small>
        </div>
      </div>
      <div class="progress mb-3" style="height: 8px; background: var(--surface-subtle);">
        <div class="progress-bar bg-primary" role="progressbar" style="width: ${pct}%" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"></div>
      </div>
      <div class="d-flex justify-content-between align-items-center gap-1 overflow-auto pb-1">${dotsHtml}</div>
    `;
  }

  function renderSectionA() {
    const p = state.profile;
    const stateOptions = INDIAN_STATES.map(
      (s) => `<option value="${UIUtils.escapeHtml(s)}" ${p.state === s ? "selected" : ""}>${UIUtils.escapeHtml(s)}</option>`
    ).join("");

    return `
      <div class="row g-3">
        <div class="col-md-6">
          <label class="form-label fw-semibold" for="prof_name">1. Name <span class="text-muted-custom fw-normal">(Optional)</span></label>
          <input type="text" class="form-control" id="prof_name" placeholder="Leave blank to remain anonymous" value="${UIUtils.escapeHtml(p.respondent_name)}">
        </div>
        <div class="col-md-3">
          <label class="form-label fw-semibold" for="prof_age">2. Age <span class="required-star">*</span></label>
          <input type="number" class="form-control" id="prof_age" min="16" max="35" placeholder="Enter age (16–35)" value="${UIUtils.escapeHtml(p.age)}" required>
          <div class="invalid-feedback" id="err_age"></div>
        </div>
        <div class="col-md-3">
          <label class="form-label fw-semibold" for="prof_gender">3. Gender <span class="required-star">*</span></label>
          <select class="form-select" id="prof_gender" required>
            <option value="">Select gender</option>
            ${["Male", "Female", "Non-binary", "Prefer not to say"]
              .map((g) => `<option value="${g}" ${p.gender === g ? "selected" : ""}>${g}</option>`)
              .join("")}
          </select>
          <div class="invalid-feedback" id="err_gender"></div>
        </div>
        <div class="col-md-6">
          <label class="form-label fw-semibold" for="prof_college">4. College / University Name <span class="required-star">*</span></label>
          <input type="text" class="form-control" id="prof_college" placeholder="Enter your college or university name" value="${UIUtils.escapeHtml(p.college_name)}" required>
          <div class="invalid-feedback" id="err_college_name"></div>
        </div>
        <div class="col-md-6">
          <label class="form-label fw-semibold" for="prof_course">5. Course / Department <span class="required-star">*</span></label>
          <input type="text" class="form-control" id="prof_course" placeholder="Enter your course or department" value="${UIUtils.escapeHtml(p.course)}" required>
          <div class="invalid-feedback" id="err_course"></div>
        </div>
        <div class="col-md-4">
          <label class="form-label fw-semibold" for="prof_year">6. Year of Study <span class="required-star">*</span></label>
          <select class="form-select" id="prof_year" required>
            <option value="">Select year</option>
            ${["1st Year UG", "2nd Year UG", "3rd Year UG", "4th Year UG", "Postgraduate (PG)", "Other"]
              .map((y) => `<option value="${y}" ${p.study_year === y ? "selected" : ""}>${y}</option>`)
              .join("")}
          </select>
          <div class="invalid-feedback" id="err_study_year"></div>
        </div>
        <div class="col-md-4">
          <label class="form-label fw-semibold" for="prof_state">7. State <span class="required-star">*</span></label>
          <select class="form-select" id="prof_state" required>
            <option value="">Select state</option>
            ${stateOptions}
          </select>
          <div class="invalid-feedback" id="err_state"></div>
        </div>
        <div class="col-md-4">
          <label class="form-label fw-semibold" for="prof_spending">8. Monthly Spending Capacity <span class="text-muted-custom fw-normal">(Optional)</span></label>
          <select class="form-select" id="prof_spending">
            <option value="">Prefer not to specify</option>
            ${["Below ₹2,000", "₹2,000 – ₹5,000", "₹5,001 – ₹10,000", "Above ₹10,000"]
              .map((sp) => `<option value="${sp}" ${p.monthly_spending === sp ? "selected" : ""}>${sp}</option>`)
              .join("")}
          </select>
        </div>
        <div class="col-12 mt-3">
          <div class="p-3 rounded-3 border" style="background: var(--surface-subtle); border-color: var(--border-color) !important;">
            <div class="form-check">
              <input class="form-check-input" type="checkbox" id="prof_consent" ${p.consent ? "checked" : ""}>
              <label class="form-check-label fw-medium" for="prof_consent">
                <strong>Informed Research Consent <span class="required-star">*</span>:</strong>
                The information collected through this questionnaire will be used exclusively for academic research purposes. Participation is voluntary, and responses will be handled confidentially.
              </label>
              <div class="invalid-feedback" id="err_consent"></div>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function getCategoryBrands(catName) {
    const cat = surveyMeta.categories.find(
      (c) => c.category_name.toLowerCase() === String(catName).toLowerCase()
    );
    return cat && Array.isArray(cat.brands) ? cat.brands : [];
  }

  function renderQuestionHtml(q, indexInSec) {
    const ansKey = String(q.id);
    const val = state.answers[ansKey];
    const reqMark = q.is_required ? '<span class="required-star">*</span>' : '<span class="text-muted-custom small fw-normal">(Optional)</span>';

    let inputHtml = "";

    if (q.question_type === "radio") {
      inputHtml = `<div class="row g-2 mt-1">` +
        (q.options || [])
          .map((opt, idx) => {
            const checked = val === opt ? "checked" : "";
            return `
              <div class="col-md-6">
                <label class="choice-tile">
                  <input type="radio" class="form-check-input m-0" name="q_${q.id}" value="${UIUtils.escapeHtml(opt)}" id="q_${q.id}_${idx}" ${checked}>
                  <span>${UIUtils.escapeHtml(opt)}</span>
                </label>
              </div>`;
          })
          .join("") +
        `</div>`;
    } else if (q.question_type === "checkbox" || q.question_type === "multiselect") {
      const selectedArr = Array.isArray(val) ? val : [];
      inputHtml = `<div class="row g-2 mt-1">` +
        (q.options || [])
          .map((opt, idx) => {
            const checked = selectedArr.includes(opt) ? "checked" : "";
            return `
              <div class="col-md-6">
                <label class="choice-tile">
                  <input type="checkbox" class="form-check-input m-0" name="q_${q.id}" value="${UIUtils.escapeHtml(opt)}" id="q_${q.id}_${idx}" ${checked}>
                  <span>${UIUtils.escapeHtml(opt)}</span>
                </label>
              </div>`;
          })
          .join("") +
        `</div>`;
    } else if (q.question_type === "dropdown") {
      inputHtml = `
        <select class="form-select mt-2" id="q_select_${q.id}" data-qid="${q.id}">
          <option value="">-- Select an option --</option>
          ${(q.options || [])
            .map((opt) => `<option value="${UIUtils.escapeHtml(opt)}" ${val === opt ? "selected" : ""}>${UIUtils.escapeHtml(opt)}</option>`)
            .join("")}
        </select>`;
    } else if (q.question_type === "text") {
      inputHtml = `<input type="text" class="form-control mt-2" id="q_text_${q.id}" value="${UIUtils.escapeHtml(val || "")}" placeholder="Enter your response">`;
    } else if (q.question_type === "textarea") {
      inputHtml = `<textarea class="form-control mt-2" rows="3" id="q_textarea_${q.id}" placeholder="Share your thoughts...">${UIUtils.escapeHtml(val || "")}</textarea>`;
    } else if (q.question_type === "category_brand_select") {
      const catName = (q.options && q.options[0]) || "";
      const brands = getCategoryBrands(catName);
      const selectedBrand = val && typeof val === "object" ? val.brand || "" : typeof val === "string" ? val : "";
      const isOther = Boolean(val && typeof val === "object" && val.is_other);
      const selectVal = isOther ? "__OTHER__" : selectedBrand;

      inputHtml = `
        <div class="row g-2 mt-1">
          <div class="col-md-7">
            <select class="form-select" id="q_cat_brand_${q.id}" data-cat-brand-select="${q.id}">
              <option value="">-- Select a ${UIUtils.escapeHtml(catName)} brand --</option>
              ${brands.map((b) => `<option value="${UIUtils.escapeHtml(b.brand_name)}" ${selectVal === b.brand_name ? "selected" : ""}>${UIUtils.escapeHtml(b.brand_name)}</option>`).join("")}
              <option value="__OTHER__" ${isOther ? "selected" : ""}>Other (Specify)</option>
            </select>
          </div>
          <div class="col-md-5 ${isOther ? "" : "d-none"}" id="q_other_wrap_${q.id}">
            <input type="text" class="form-control" id="q_other_input_${q.id}" placeholder="Enter brand name" value="${isOther ? UIUtils.escapeHtml(selectedBrand) : ""}">
          </div>
        </div>`;
    } else if (q.question_type === "category_brand_multiselect") {
      const currentMap = val && typeof val === "object" && !Array.isArray(val) ? val : {};
      inputHtml = surveyMeta.categories
        .map((cat) => {
          const checkedBrands = Array.isArray(currentMap[cat.category_name]) ? currentMap[cat.category_name] : [];
          return `
            <div class="category-matrix-box">
              <div class="fw-bold text-primary mb-2 small text-uppercase">${UIUtils.escapeHtml(cat.category_name)}</div>
              <div class="d-flex flex-wrap gap-2">
                ${(cat.brands || [])
                  .map((b) => {
                    const isChecked = checkedBrands.includes(b.brand_name) ? "checked" : "";
                    return `
                      <label class="choice-tile py-1 px-2" style="font-size:0.88rem;">
                        <input type="checkbox" class="form-check-input m-0" data-matrix-q="${q.id}" data-cat="${UIUtils.escapeHtml(cat.category_name)}" value="${UIUtils.escapeHtml(b.brand_name)}" ${isChecked}>
                        <span>${UIUtils.escapeHtml(b.brand_name)}</span>
                      </label>`;
                  })
                  .join("")}
              </div>
            </div>`;
        })
        .join("");
    } else if (q.question_type === "category_brand_select_map") {
      const currentMap = val && typeof val === "object" && !Array.isArray(val) ? val : {};
      inputHtml = `<div class="row g-3 mt-1">` +
        surveyMeta.categories
          .map((cat) => {
            const selected = currentMap[cat.category_name] || "";
            return `
              <div class="col-md-6">
                <div class="category-matrix-box mb-0 h-100">
                  <label class="form-label fw-bold text-primary small text-uppercase mb-1">${UIUtils.escapeHtml(cat.category_name)}</label>
                  <select class="form-select" data-pref-map-q="${q.id}" data-cat="${UIUtils.escapeHtml(cat.category_name)}">
                    <option value="">-- Select preferred brand --</option>
                    ${(cat.brands || [])
                      .map((b) => `<option value="${UIUtils.escapeHtml(b.brand_name)}" ${selected === b.brand_name ? "selected" : ""}>${UIUtils.escapeHtml(b.brand_name)}</option>`)
                      .join("")}
                  </select>
                </div>
              </div>`;
          })
          .join("") +
        `</div>`;
    }

    return `
      <div class="question-block" id="qblock_${q.id}">
        <div class="fw-semibold mb-1">${indexInSec + 1}. ${UIUtils.escapeHtml(q.question_text)} ${reqMark}</div>
        ${inputHtml}
        <div class="text-danger small mt-1 d-none" id="qerr_${q.id}"></div>
      </div>
    `;
  }

  function renderCurrentStep() {
    const sections = getAvailableSections();
    if (state.step >= sections.length) state.step = sections.length - 1;
    if (state.step < 0) state.step = 0;

    renderProgressBar(sections);
    const bodyEl = document.getElementById("survey-step-body");
    const currentSection = sections[state.step];

    if (state.step === 0) {
      bodyEl.innerHTML = renderSectionA();
    } else {
      const sectionQuestions = surveyMeta.questions.filter((q) => q.section === currentSection);
      bodyEl.innerHTML = sectionQuestions.map((q, idx) => renderQuestionHtml(q, idx)).join("");
    }

    // Bind dynamic "Other" toggle for category_brand_select
    bodyEl.querySelectorAll("[data-cat-brand-select]").forEach((sel) => {
      sel.addEventListener("change", () => {
        const qid = sel.getAttribute("data-cat-brand-select");
        const wrap = document.getElementById(`q_other_wrap_${qid}`);
        if (wrap) {
          wrap.classList.toggle("d-none", sel.value !== "__OTHER__");
        }
      });
    });

    // Update buttons
    const prevBtn = document.getElementById("btn-prev-step");
    const nextBtn = document.getElementById("btn-next-step");
    const submitBtn = document.getElementById("btn-submit-survey");

    prevBtn.disabled = state.step === 0;
    const isLast = state.step === sections.length - 1;
    nextBtn.classList.toggle("d-none", isLast);
    submitBtn.classList.toggle("d-none", !isLast);
  }

  function collectCurrentStepInputs() {
    const sections = getAvailableSections();
    const currentSection = sections[state.step];

    if (state.step === 0) {
      state.profile = {
        respondent_name: document.getElementById("prof_name").value.trim(),
        age: document.getElementById("prof_age").value.trim(),
        gender: document.getElementById("prof_gender").value,
        college_name: document.getElementById("prof_college").value.trim(),
        course: document.getElementById("prof_course").value.trim(),
        study_year: document.getElementById("prof_year").value,
        state: document.getElementById("prof_state").value,
        monthly_spending: document.getElementById("prof_spending").value,
        consent: document.getElementById("prof_consent").checked,
      };
      saveDraft();
      return;
    }

    const sectionQuestions = surveyMeta.questions.filter((q) => q.section === currentSection);
    sectionQuestions.forEach((q) => {
      const key = String(q.id);
      if (q.question_type === "radio") {
        const checked = document.querySelector(`input[name="q_${q.id}"]:checked`);
        state.answers[key] = checked ? checked.value : "";
      } else if (q.question_type === "checkbox" || q.question_type === "multiselect") {
        const checked = Array.from(document.querySelectorAll(`input[name="q_${q.id}"]:checked`)).map((el) => el.value);
        state.answers[key] = checked;
      } else if (q.question_type === "dropdown") {
        const sel = document.getElementById(`q_select_${q.id}`);
        state.answers[key] = sel ? sel.value : "";
      } else if (q.question_type === "text") {
        const inp = document.getElementById(`q_text_${q.id}`);
        state.answers[key] = inp ? inp.value.trim() : "";
      } else if (q.question_type === "textarea") {
        const ta = document.getElementById(`q_textarea_${q.id}`);
        state.answers[key] = ta ? ta.value.trim() : "";
      } else if (q.question_type === "category_brand_select") {
        const sel = document.getElementById(`q_cat_brand_${q.id}`);
        const otherInp = document.getElementById(`q_other_input_${q.id}`);
        if (sel && sel.value === "__OTHER__") {
          state.answers[key] = { brand: otherInp ? otherInp.value.trim() : "", is_other: true };
        } else {
          state.answers[key] = { brand: sel ? sel.value : "", is_other: false };
        }
      } else if (q.question_type === "category_brand_multiselect") {
        const mapVal = {};
        surveyMeta.categories.forEach((cat) => {
          mapVal[cat.category_name] = [];
        });
        document.querySelectorAll(`[data-matrix-q="${q.id}"]:checked`).forEach((cb) => {
          const cat = cb.getAttribute("data-cat");
          if (!mapVal[cat]) mapVal[cat] = [];
          mapVal[cat].push(cb.value);
        });
        state.answers[key] = mapVal;
      } else if (q.question_type === "category_brand_select_map") {
        const mapVal = {};
        document.querySelectorAll(`[data-pref-map-q="${q.id}"]`).forEach((sel) => {
          const cat = sel.getAttribute("data-cat");
          if (sel.value) mapVal[cat] = sel.value;
        });
        state.answers[key] = mapVal;
      }
    });

    saveDraft();
  }

  function validateCurrentStep() {
    collectCurrentStepInputs();
    const sections = getAvailableSections();
    const currentSection = sections[state.step];
    let isValid = true;

    if (state.step === 0) {
      const p = state.profile;
      const checks = [
        ["prof_age", "err_age", () => {
          const n = Number(p.age);
          return Number.isInteger(n) && n >= 16 && n <= 35 ? "" : "Enter a valid student age (16–35).";
        }],
        ["prof_gender", "err_gender", () => (p.gender ? "" : "Please select your gender.")],
        ["prof_college", "err_college_name", () => (p.college_name ? "" : "College name is required.")],
        ["prof_course", "err_course", () => (p.course ? "" : "Course / department is required.")],
        ["prof_year", "err_study_year", () => (p.study_year ? "" : "Year of study is required.")],
        ["prof_state", "err_state", () => (p.state ? "" : "State is required.")],
        ["prof_consent", "err_consent", () => (p.consent ? "" : "You must provide consent before continuing.")],
      ];
      checks.forEach(([inputId, errId, fn]) => {
        const msg = fn();
        const inputEl = document.getElementById(inputId);
        const errEl = document.getElementById(errId);
        if (msg) {
          isValid = false;
          if (inputEl) inputEl.classList.add("is-invalid");
          if (errEl) errEl.textContent = msg;
        } else {
          if (inputEl) inputEl.classList.remove("is-invalid");
          if (errEl) errEl.textContent = "";
        }
      });
      return isValid;
    }

    const sectionQuestions = surveyMeta.questions.filter((q) => q.section === currentSection);
    sectionQuestions.forEach((q) => {
      const block = document.getElementById(`qblock_${q.id}`);
      const errEl = document.getElementById(`qerr_${q.id}`);
      const val = state.answers[String(q.id)];
      let missing = false;

      if (q.is_required) {
        if (val === undefined || val === null) missing = true;
        else if (typeof val === "string" && !val.trim()) missing = true;
        else if (Array.isArray(val) && val.length === 0) missing = true;
        else if (typeof val === "object") {
          if ("brand" in val) {
            if (!val.brand || !val.brand.trim()) missing = true;
          } else {
            const hasAny = Object.values(val).some((v) => (Array.isArray(v) ? v.length > 0 : Boolean(v)));
            if (!hasAny) missing = true;
          }
        }
      }

      if (missing) {
        isValid = false;
        if (block) block.classList.add("has-error");
        if (errEl) {
          errEl.textContent = "This question is required. Please provide a response.";
          errEl.classList.remove("d-none");
        }
      } else {
        if (block) block.classList.remove("has-error");
        if (errEl) errEl.classList.add("d-none");
      }
    });

    return isValid;
  }

  async function submitSurvey() {
    if (!validateCurrentStep()) {
      UIUtils.showToast("Please complete all required fields before submitting.", "error");
      return;
    }

    const submitBtn = document.getElementById("btn-submit-survey");
    const originalHtml = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2"></span>Submitting...`;

    try {
      const payload = {
        idempotency_token: getOrCreateIdempotencyToken(),
        survey_version: surveyMeta.survey_version,
        profile: {
          respondent_name: state.profile.respondent_name || null,
          age: Number(state.profile.age),
          gender: state.profile.gender,
          college_name: state.profile.college_name,
          course: state.profile.course,
          study_year: state.profile.study_year,
          state: state.profile.state,
          monthly_spending: state.profile.monthly_spending || null,
          consent: Boolean(state.profile.consent),
        },
        answers: state.answers,
      };

      const res = await ApiClient.apiFetch("/api/survey/submit", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      sessionStorage.removeItem(STORAGE_KEY);
      sessionStorage.removeItem(TOKEN_KEY);

      const subId = encodeURIComponent(res.data.submission_id);
      window.location.href = `thank-you.html?submission_id=${subId}`;
    } catch (err) {
      UIUtils.showToast(err.message || "Submission failed. Please check your inputs.", "error");
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalHtml;
    }
  }

  async function initSurveyPage() {
    const container = document.getElementById("survey-wizard-container");
    if (!container) return;

    loadDraft();

    try {
      const res = await ApiClient.apiFetch("/api/survey/questions");
      surveyMeta = res.data;
      document.getElementById("survey-loading-state").classList.add("d-none");
      document.getElementById("survey-form-card").classList.remove("d-none");
      renderCurrentStep();
    } catch (err) {
      document.getElementById("survey-loading-state").innerHTML = `
        <div class="alert alert-danger">
          <i class="fa-solid fa-triangle-exclamation me-2"></i>
          Unable to load survey questionnaire from server (${UIUtils.escapeHtml(err.message)}).
          Please ensure the Flask backend is running.
        </div>`;
      return;
    }

    document.getElementById("btn-prev-step").addEventListener("click", () => {
      collectCurrentStepInputs();
      if (state.step > 0) {
        state.step -= 1;
        saveDraft();
        renderCurrentStep();
        window.scrollTo({ top: 140, behavior: "smooth" });
      }
    });

    document.getElementById("btn-next-step").addEventListener("click", () => {
      if (!validateCurrentStep()) {
        UIUtils.showToast("Please complete the required fields highlighted in red.", "error");
        return;
      }
      const sections = getAvailableSections();
      if (state.step < sections.length - 1) {
        state.step += 1;
        saveDraft();
        renderCurrentStep();
        window.scrollTo({ top: 140, behavior: "smooth" });
      }
    });

    document.getElementById("btn-submit-survey").addEventListener("click", submitSurvey);

    document.getElementById("btn-reset-draft").addEventListener("click", () => {
      if (confirm("Clear your current unsaved survey draft?")) {
        sessionStorage.removeItem(STORAGE_KEY);
        sessionStorage.removeItem(TOKEN_KEY);
        window.location.reload();
      }
    });
  }

  document.addEventListener("DOMContentLoaded", initSurveyPage);
})();
