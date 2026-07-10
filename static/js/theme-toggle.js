document.addEventListener("DOMContentLoaded", function () {
    const toggleBtn = document.getElementById("theme-toggle-btn");
    const htmlEl = document.documentElement;

    if (!toggleBtn) return;

    function getCsrfToken() {
        const name = "csrftoken";
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + "=")) {
                return cookie.substring(name.length + 1);
            }
        }
        return "";
    }

    toggleBtn.addEventListener("click", function () {
        fetch("/branding/toggle-theme/", {
            method: "POST",
            headers: {
                "X-CSRFToken": getCsrfToken(),
                "Content-Type": "application/json",
            },
        })
            .then((response) => response.json())
            .then((data) => {
                const newTheme = data.theme.toLowerCase();
                htmlEl.setAttribute("data-theme", newTheme);
                updateToggleIcon(newTheme);
            })
            .catch((error) => console.error("Theme toggle failed:", error));
    });

    function updateToggleIcon(theme) {
        toggleBtn.innerHTML =
            theme === "dark"
                ? '<i class="fa-solid fa-sun"></i>'
                : '<i class="fa-solid fa-moon"></i>';
    }
});