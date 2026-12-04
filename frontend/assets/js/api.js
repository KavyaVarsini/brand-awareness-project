/**
 * API Client for BrandPulse AI Research Platform
 */
(function () {
  function getApiBase() {
    if (window.APP_CONFIG && window.APP_CONFIG.API_BASE_URL) {
      return window.APP_CONFIG.API_BASE_URL.replace(/\/$/, "");
    }
    return "http://127.0.0.1:5000";
  }

  function getAuthToken() {
    return sessionStorage.getItem("admin_jwt_token") || localStorage.getItem("admin_jwt_token");
  }

  function setAuthToken(token, adminInfo) {
    sessionStorage.setItem("admin_jwt_token", token);
    if (adminInfo) {
      sessionStorage.setItem("admin_profile", JSON.stringify(adminInfo));
    }
  }

  function clearAuthToken() {
    sessionStorage.removeItem("admin_jwt_token");
    sessionStorage.removeItem("admin_profile");
    localStorage.removeItem("admin_jwt_token");
  }

  function buildQuery(params) {
    if (!params) return "";
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && String(val).trim() !== "" && String(val).toLowerCase() !== "all") {
        qs.append(key, String(val).trim());
      }
    });
    const str = qs.toString();
    return str ? `?${str}` : "";
  }

  async function apiFetch(endpoint, options = {}) {
    const url = `${getApiBase()}${endpoint}`;
    const headers = Object.assign({}, options.headers || {});
    const method = (options.method || "GET").toUpperCase();

    const isFormData = options.body instanceof FormData;
    if (options.body !== undefined && options.body !== null && !isFormData && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    if (options.auth) {
      const token = getAuthToken();
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }
    }

    const attempt = options._attempt || 0;
    const maxGetRetries = 3;
    let response;
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timeoutId = controller ? setTimeout(() => controller.abort(), 35000) : null;

    try {
      response = await fetch(url, {
        ...options,
        headers,
        signal: controller ? controller.signal : options.signal,
      });
    } catch (networkErr) {
      if (timeoutId) clearTimeout(timeoutId);
      if (method === "GET" && attempt < maxGetRetries) {
        const delayMs = 2000 * (attempt + 1);
        await new Promise((r) => setTimeout(r, delayMs));
        return apiFetch(endpoint, { ...options, _attempt: attempt + 1 });
      }
      throw networkErr;
    }
    if (timeoutId) clearTimeout(timeoutId);

    if (response.status === 401 && options.auth && !options.skipAuthRedirect) {
      clearAuthToken();
      const loginPath = window.location.pathname.includes("/admin/") ? "../login.html" : "login.html";
      window.location.href = `${loginPath}?expired=1`;
      throw new Error("Session expired. Redirecting to login.");
    }

    const contentType = response.headers.get("Content-Type") || "";
    if (contentType.includes("application/json")) {
      const data = await response.json();
      if (!response.ok) {
        const err = new Error(data.message || `Request failed (${response.status})`);
        err.status = response.status;
        err.errors = data.errors || null;
        throw err;
      }
      return data;
    }

    if (!response.ok) {
      throw new Error(`Request failed (${response.status})`);
    }
    return response;
  }

  async function downloadWithAuth(endpoint, filename) {
    const token = getAuthToken();
    const res = await fetch(`${getApiBase()}${endpoint}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      if (res.status === 401) {
        clearAuthToken();
        window.location.href = "../login.html?expired=1";
      }
      throw new Error("Failed to download file.");
    }
    const blob = await res.blob();
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = blobUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(blobUrl);
  }

  window.ApiClient = {
    getApiBase,
    getAuthToken,
    setAuthToken,
    clearAuthToken,
    buildQuery,
    apiFetch,
    downloadWithAuth,
  };
})();
