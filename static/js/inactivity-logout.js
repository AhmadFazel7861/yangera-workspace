document.addEventListener("DOMContentLoaded", function () {
    const timeoutMinutes = parseInt(document.body.dataset.sessionTimeout || "30", 10);
    const timeoutMs = timeoutMinutes * 60 * 1000;
    let inactivityTimer;

    function resetTimer() {
        clearTimeout(inactivityTimer);
        inactivityTimer = setTimeout(logoutDueToInactivity, timeoutMs);
    }

    function logoutDueToInactivity() {
        window.location.href = "/accounts/logout/";
    }

    ["mousemove", "keydown", "click", "scroll", "touchstart"].forEach((eventName) => {
        document.addEventListener(eventName, resetTimer, { passive: true });
    });

    resetTimer();
});