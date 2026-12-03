/**
 * Admin Sidebar Drawer & Shared Management Helpers
 */
(function () {
  function initSidebarDrawer() {
    const toggleBtn = document.getElementById("sidebar-toggle-btn");
    const sidebar = document.getElementById("admin-sidebar");
    const backdrop = document.getElementById("admin-sidebar-backdrop");
    if (!toggleBtn || !sidebar || !backdrop) return;

    function closeDrawer() {
      sidebar.classList.remove("open");
      backdrop.classList.remove("show");
    }

    toggleBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      backdrop.classList.toggle("show");
    });

    backdrop.addEventListener("click", closeDrawer);
  }

  document.addEventListener("DOMContentLoaded", initSidebarDrawer);
})();
