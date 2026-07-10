document.addEventListener("DOMContentLoaded", function () {
    const bellBtn = document.getElementById("notif-bell-btn");
    const dropdownBody = document.getElementById("notif-dropdown-body");

    if (!bellBtn) return;

    let loaded = false;

    bellBtn.addEventListener("click", function () {
        if (loaded) return; // Only fetch once per page load — avoids refetching every click
        loaded = true;

        fetch("/notifications/dropdown/")
            .then((response) => response.text())
            .then((html) => {
                dropdownBody.innerHTML = html;
            })
            .catch(() => {
                dropdownBody.innerHTML = '<div class="notif-empty">Could not load notifications.</div>';
            });
    });
});