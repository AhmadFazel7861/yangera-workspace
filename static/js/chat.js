document.addEventListener("DOMContentLoaded", function () {
    const messagesContainer = document.getElementById("chat-messages");
    const sendForm = document.getElementById("chat-send-form");

    if (!messagesContainer || !sendForm) return;

    const conversationId = messagesContainer.dataset.conversationId;
    const currentUserId = messagesContainer.dataset.currentUserId;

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

    function scrollToBottom() {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    function getLastMessageId() {
        const rows = messagesContainer.querySelectorAll(".chat-bubble-row");
        if (rows.length === 0) return 0;
        return rows[rows.length - 1].dataset.messageId;
    }

    function pollForNewMessages() {
        const afterId = getLastMessageId();
        fetch(`/chat/${conversationId}/poll/?after_id=${afterId}`)
            .then((response) => response.text())
            .then((html) => {
                if (html.trim()) {
                    messagesContainer.insertAdjacentHTML("beforeend", html);
                    scrollToBottom();
                }
            })
            .catch((error) => console.error("Chat poll failed:", error));
    }

    sendForm.addEventListener("submit", function (event) {
        event.preventDefault();
        const formData = new FormData(sendForm);

        fetch(sendForm.action || window.location.href, {
            method: "POST",
            headers: { "X-CSRFToken": getCsrfToken() },
            body: formData,
        })
            .then(() => {
                sendForm.reset();
                pollForNewMessages();
            })
            .catch((error) => console.error("Failed to send message:", error));
    });

    // Send on Enter, allow Shift+Enter for a new line.
    const textarea = sendForm.querySelector("textarea");
    if (textarea) {
        textarea.addEventListener("keydown", function (event) {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                sendForm.requestSubmit();
            }
        });
    }

    scrollToBottom();
    setInterval(pollForNewMessages, 4000);
});