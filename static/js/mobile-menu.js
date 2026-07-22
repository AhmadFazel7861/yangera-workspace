document.addEventListener("DOMContentLoaded", function () {
    const toggleBtn = document.getElementById("mobile-menu-toggle");
    const sidebar = document.querySelector(".app-sidebar");
    const overlay = document.getElementById("sidebar-overlay");

    function closeSidebar() {
        sidebar.classList.remove("mobile-open");
        overlay.classList.remove("visible");
    }

    if (toggleBtn) {
        toggleBtn.addEventListener("click", function () {
            sidebar.classList.toggle("mobile-open");
            overlay.classList.toggle("visible");
        });
    }
    if (overlay) {
        overlay.addEventListener("click", closeSidebar);
    }
    document.querySelectorAll(".sidebar-nav a").forEach((link) => {
        link.addEventListener("click", closeSidebar);
    });
});