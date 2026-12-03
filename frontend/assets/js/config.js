/**
 * Frontend Public Configuration
 * Update PRODUCTION_API_URL to your deployed Render Flask service URL before deploying to Vercel.
 * Never store secrets or credentials in this file.
 */
(function () {
  const PRODUCTION_API_URL = "https://brand-awareness-api.onrender.com";
  const host = window.location.hostname;
  const isLocal = host === "localhost" || host === "127.0.0.1" || host === "";

  window.APP_CONFIG = {
    API_BASE_URL: isLocal ? "http://127.0.0.1:5000" : PRODUCTION_API_URL,
  };
})();
