/**
 * Admin Authentication & Session Guard
 */
(function () {
  async function initLoginPage() {
    const form = document.getElementById("admin-login-form");
    if (!form) return;

    const params = new URLSearchParams(window.location.search);
    const alertBox = document.getElementById("login-alert");
    if (params.get("expired") === "1" && alertBox) {
      alertBox.className = "alert alert-warning";
      alertBox.textContent = "Your session expired. Please sign in again.";
      alertBox.classList.remove("d-none");
    }

    // If already authenticated, verify token and redirect
    const existingToken = ApiClient.getAuthToken();
    if (existingToken) {
      try {
        await ApiClient.apiFetch("/api/auth/me", { auth: true, skipAuthRedirect: true });
        window.location.href = "admin/dashboard.html";
        return;
      } catch (_e) {
        ApiClient.clearAuthToken();
      }
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;
      const submitBtn = document.getElementById("login-submit-btn");

      alertBox.classList.add("d-none");
      submitBtn.disabled = true;
      submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2"></span>Signing in...`;

      try {
        const res = await ApiClient.apiFetch("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        });
        ApiClient.setAuthToken(res.data.access_token, res.data.admin);
        window.location.href = "admin/dashboard.html";
      } catch (err) {
        alertBox.className = "alert alert-danger";
        alertBox.textContent = err.message || "Authentication failed.";
        alertBox.classList.remove("d-none");
        submitBtn.disabled = false;
        submitBtn.innerHTML = `<i class="fa-solid fa-right-to-bracket me-2"></i>Sign In to Admin Portal`;
      }
    });
  }

  async function requireAdminSession() {
    const token = ApiClient.getAuthToken();
    if (!token) {
      window.location.href = "../login.html";
      return null;
    }
    try {
      const res = await ApiClient.apiFetch("/api/auth/me", { auth: true });
      const nameEl = document.getElementById("admin-user-name");
      if (nameEl && res.data) {
        nameEl.textContent = res.data.name || res.data.email;
      }
      return res.data;
    } catch (err) {
      if (err && (err.status === 401 || err.status === 403)) {
        ApiClient.clearAuthToken();
        window.location.href = "../login.html";
        return null;
      }
      // On transient network error, preserve session and return cached profile if available
      try {
        const cached = JSON.parse(sessionStorage.getItem("admin_profile") || "null");
        if (cached) return cached;
      } catch (_e) {
        // ignore
      }
      return { role: "admin" };
    }
  }

  async function logoutAdmin() {
    try {
      await ApiClient.apiFetch("/api/auth/logout", {
        method: "POST",
        auth: true,
        skipAuthRedirect: true,
      });
    } catch (_e) {
      // ignore network error on logout
    }
    ApiClient.clearAuthToken();
    window.location.href = "../login.html";
  }

  document.addEventListener("DOMContentLoaded", () => {
    initLoginPage();
    document.querySelectorAll("[data-admin-logout]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        logoutAdmin();
      });
    });
  });

  window.AuthHelper = {
    requireAdminSession,
    logoutAdmin,
  };
})();
