document.addEventListener("DOMContentLoaded", function () {
    const bellBtn = document.getElementById("notif-bell-btn");
    const dropdownBody = document.getElementById("notif-dropdown-body");

    // --- Global new-notification sound: works on every page, for every notification type ---
    const notificationSound = new Audio("/static/sounds/notification.wav");
    notificationSound.volume = 0.5;

    // Mobile browsers block sound until the page has been touched/clicked at least once.
    // This "primes" the audio silently on first interaction so later automatic plays are allowed.
    let audioUnlocked = false;
    function unlockAudioOnce() {
        if (audioUnlocked) return;
        audioUnlocked = true;
        notificationSound.play().then(() => {
            notificationSound.pause();
            notificationSound.currentTime = 0;
        }).catch(() => {});
        document.removeEventListener("click", unlockAudioOnce);
        document.removeEventListener("touchstart", unlockAudioOnce);
    }
    document.addEventListener("click", unlockAudioOnce);
    document.addEventListener("touchstart", unlockAudioOnce);

    function playNotificationSound() {
        notificationSound.currentTime = 0;
        notificationSound.play().catch(() => {});
    }

    function updateBadge(count) {
        const badge = document.getElementById("notif-badge-count");
        if (!badge) return;
        badge.textContent = count;
        badge.classList.toggle("d-none", count <= 0);
    }

    function pollUnreadCount() {
        if (!bellBtn) return;
        fetch("/notifications/unread-count/")
            .then((r) => r.json())
            .then((data) => {
                const newCount = data.count;
                const lastCount = parseInt(bellBtn.dataset.initialCount || "0", 10);

                if (newCount > lastCount) {
                    playNotificationSound();
                    loaded = false; // force the dropdown to refetch next time it's opened
                }

                bellBtn.dataset.initialCount = newCount;
                updateBadge(newCount);
            })
            .catch((error) => console.error("Notification count poll failed:", error));
    }

    if (bellBtn) {
        setInterval(pollUnreadCount, 4000);
    }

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