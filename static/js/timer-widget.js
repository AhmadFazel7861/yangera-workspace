document.addEventListener("DOMContentLoaded", function () {
    const badge = document.getElementById("timer-running-badge");
    if (!badge) return;

    function checkTimerStatus() {
        fetch("/time/status/")
            .then((response) => response.json())
            .then((data) => {
                if (data.running) {
                    badge.classList.remove("d-none");
                    badge.querySelector(".timer-task-name").textContent = data.task_title;
                    badge.href = `/tasks/${data.task_id}/`;
                } else {
                    badge.classList.add("d-none");
                }
            })
            .catch((error) => console.error("Failed to check timer status:", error));
    }

    checkTimerStatus();
    setInterval(checkTimerStatus, 15000);
});