document.addEventListener("DOMContentLoaded", function () {
    // --- Sidebar typing indicator: works on the inbox page AND inside an open chat ---
    function pollSidebarTyping() {
        const list = document.getElementById("chat-conv-list");
        if (!list) return;

        fetch("/chat/typing-summary/")
            .then((r) => r.json())
            .then((data) => {
                const convStatus = data.conversations || {};
                const groupStatus = data.groups || {};

                list.querySelectorAll("[data-conversation-id]").forEach((item) => {
                    const id = item.dataset.conversationId;
                    const previewEl = item.querySelector("[data-preview-text]");
                    if (!previewEl) return;
                    if (convStatus[id]) {
                        previewEl.textContent = "typing...";
                        previewEl.classList.add("is-typing-preview");
                    } else {
                        previewEl.classList.remove("is-typing-preview");
                    }
                });

                list.querySelectorAll("[data-group-id]").forEach((item) => {
                    const id = item.dataset.groupId;
                    const previewEl = item.querySelector("[data-preview-text]");
                    if (!previewEl) return;
                    const names = groupStatus[id] || [];
                    if (names.length > 0) {
                        previewEl.textContent = names.length === 1
                            ? `${names[0]} is typing...`
                            : `${names.length} people are typing...`;
                        previewEl.classList.add("is-typing-preview");
                    } else {
                        previewEl.classList.remove("is-typing-preview");
                    }
                });
            })
            .catch((error) => console.error("Sidebar typing poll failed:", error));
    }
    setInterval(pollSidebarTyping, 2000);

    const messagesContainer = document.getElementById("chat-messages");
    const sendForm = document.getElementById("chat-send-form");

    if (!messagesContainer || !sendForm) return;

    const mode = messagesContainer.dataset.mode === "group" ? "group" : "private";
    const threadId = mode === "group" ? messagesContainer.dataset.groupId : messagesContainer.dataset.conversationId;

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

    function pollUrl(afterId) {
        return mode === "group"
            ? `/chat/group/${threadId}/poll/?after_id=${afterId}`
            : `/chat/${threadId}/poll/?after_id=${afterId}`;
    }

    function pollForNewMessages() {
        const afterId = getLastMessageId();
        return fetch(pollUrl(afterId))
            .then((response) => response.text())
            .then((html) => {
                if (html.trim()) {
                    messagesContainer.insertAdjacentHTML("beforeend", html);
                    scrollToBottom();
                }
            })
            .catch((error) => console.error("Chat poll failed:", error));
    }

    const replyPreviewBar = document.getElementById("reply-preview-bar");
    const replyPreviewSender = document.getElementById("reply-preview-sender");
    const replyPreviewText = document.getElementById("reply-preview-text");
    const replyPreviewCancel = document.getElementById("reply-preview-cancel");
    const replyToIdInput = document.getElementById("reply-to-id-input");

    function clearReplyPreview() {
        if (replyToIdInput) replyToIdInput.value = "";
        if (replyPreviewBar) replyPreviewBar.classList.add("d-none");
    }

    if (replyPreviewCancel) {
        replyPreviewCancel.addEventListener("click", clearReplyPreview);
    }

    sendForm.addEventListener("submit", function (event) {
        event.preventDefault();
        const formData = new FormData(sendForm);
        const submitBtn = sendForm.querySelector('button[type="submit"]');
        if (submitBtn) submitBtn.disabled = true;

        fetch(sendForm.action || window.location.href, {
            method: "POST",
            headers: { "X-CSRFToken": getCsrfToken() },
            body: formData,
        })
            .then(() => {
                sendForm.reset();
                clearReplyPreview();
                return pollForNewMessages(); // fetch immediately, not on the next 4s cycle
            })
            .catch((error) => console.error("Failed to send message:", error))
            .finally(() => {
                if (submitBtn) submitBtn.disabled = false;
            });
    });

    const textarea = sendForm.querySelector("textarea");
    if (textarea) {
        textarea.addEventListener("keydown", function (event) {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                sendForm.requestSubmit();
            }
        });
    }

    function pinnedBannerUrl() {
        return mode === "group"
            ? `/chat/group/${threadId}/pinned/`
            : `/chat/${threadId}/pinned/`;
    }

    function refreshPinnedBanner() {
        const container = document.getElementById("pinned-banner-container");
        if (!container) return;
        fetch(pinnedBannerUrl())
            .then((r) => r.text())
            .then((html) => { container.innerHTML = html; })
            .catch((error) => console.error("Pinned banner refresh failed:", error));
    }

    scrollToBottom();
    refreshPinnedBanner();
    setInterval(pollForNewMessages, 4000);
    setInterval(refreshPinnedBanner, 5000);
    function pollReadStatus() {
        if (mode !== "private") return; // read receipts only implemented for private chat currently
        fetch(`/chat/${threadId}/read-status/`)
            .then((r) => r.json())
            .then((data) => {
                if (!data.read_ids) return;
                data.read_ids.forEach((id) => {
                    const row = messagesContainer.querySelector(`.chat-bubble-row[data-message-id="${id}"]`);
                    if (!row) return;
                    const tick = row.querySelector(".chat-read-tick");
                    if (tick && !tick.classList.contains("read")) {
                        tick.classList.add("read");
                        tick.classList.remove("fa-check");
                        tick.classList.add("fa-check-double");
                        tick.title = "Read";
                    }
                });
            })
            .catch((error) => console.error("Read status poll failed:", error));
    }

    setInterval(pollReadStatus, 3000);

    // --- Edit / Delete / Forward ---
    function getCsrf() {
        const cookies = document.cookie.split(";");
        for (let c of cookies) {
            c = c.trim();
            if (c.startsWith("csrftoken=")) return c.substring("csrftoken=".length);
        }
        return "";
    }

    function editUrl(scope, id) {
        return scope === "group" ? `/chat/group/message/${id}/edit/` : `/chat/message/${id}/edit/`;
    }
    function deleteUrl(scope, id) {
        return scope === "group" ? `/chat/group/message/${id}/delete/` : `/chat/message/${id}/delete/`;
    }

    document.addEventListener("click", function (e) {
        if (e.target.classList.contains("edit-btn")) {
            const id = e.target.dataset.messageId;
            const scope = e.target.dataset.scope;
            const row = document.querySelector(`.chat-bubble-row[data-message-id="${id}"]`);
            const bubble = row.querySelector(".chat-bubble");
            const currentText = bubble.dataset.body;
            const newText = prompt("Edit message:", currentText);
            if (newText === null || newText.trim() === "") return;

            const formData = new FormData();
            formData.append("body", newText);
            fetch(editUrl(scope, id), {
                method: "POST",
                headers: { "X-CSRFToken": getCsrf() },
                body: formData,
            }).then((r) => r.json()).then((data) => {
                if (data.success) {
                    bubble.querySelector(".chat-bubble-text").textContent = data.body;
                    bubble.dataset.body = data.body;
                } else {
                    alert(data.error || "Could not edit message.");
                }
            });
        }

        if (e.target.classList.contains("delete-btn")) {
            if (!confirm("Delete this message?")) return;
            const id = e.target.dataset.messageId;
            const scope = e.target.dataset.scope;
            fetch(deleteUrl(scope, id), {
                method: "POST",
                headers: { "X-CSRFToken": getCsrf() },
            }).then((r) => r.json()).then((data) => {
                if (data.success) {
                    const row = document.querySelector(`.chat-bubble-row[data-message-id="${id}"]`);
                    const bubble = row.querySelector(".chat-bubble");
                    bubble.innerHTML = '<em class="text-muted">This message was deleted</em>';
                    const menu = row.querySelector(".chat-bubble-menu");
                    if (menu) menu.remove();
                }
            });
        }

        if (e.target.classList.contains("forward-btn")) {
            window.currentForwardMessageId = e.target.dataset.messageId;
            fetch("/chat/forward-targets/")
                .then((r) => r.text())
                .then((html) => {
                    let modal = document.getElementById("forward-modal");
                    if (!modal) {
                        modal = document.createElement("div");
                        modal.id = "forward-modal";
                        modal.className = "modal fade";
                        modal.innerHTML = `<div class="modal-dialog"><div class="modal-content">
                            <div class="modal-header"><h6 class="modal-title">Forward to...</h6><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                            <div class="modal-body" id="forward-modal-body"></div>
                        </div></div>`;
                        document.body.appendChild(modal);
                    }
                    document.getElementById("forward-modal-body").innerHTML = html;
                    new bootstrap.Modal(modal).show();
                });
        }

                if (e.target.classList.contains("forward-target-option")) {
            const formData = new FormData();
            formData.append("target_type", e.target.dataset.targetType);
            formData.append("target_id", e.target.dataset.targetId);
            fetch(`/chat/message/${window.currentForwardMessageId}/forward/`, {
                method: "POST",
                headers: { "X-CSRFToken": getCsrf() },
                body: formData,
            }).then((r) => r.json()).then((data) => {
                if (data.success) {
                    bootstrap.Modal.getInstance(document.getElementById("forward-modal")).hide();
                    alert("Message forwarded.");
                } else {
                    alert(data.error || "Could not forward message.");
                }
            });
        }
        // --- Reply ---
        if (e.target.classList.contains("reply-btn")) {
            const id = e.target.dataset.messageId;
            const row = document.querySelector(`.chat-bubble-row[data-message-id="${id}"]`);
            if (!row) return;
            const bubble = row.querySelector(".chat-bubble");
            const senderEl = row.querySelector(".chat-bubble-sender");
            const senderName = senderEl ? senderEl.textContent.trim() : "You";
            const text = bubble.dataset.body || "📎 Attachment";

            if (replyToIdInput) replyToIdInput.value = id;
            if (replyPreviewSender) replyPreviewSender.textContent = senderName;
            if (replyPreviewText) replyPreviewText.textContent = text;
            if (replyPreviewBar) replyPreviewBar.classList.remove("d-none");
            const inputEl = sendForm.querySelector("textarea");
            if (inputEl) inputEl.focus();
        }

        // --- Jump to quoted message ---
        if (e.target.closest(".chat-reply-quote")) {
            const quote = e.target.closest(".chat-reply-quote");
            const targetId = quote.dataset.jumpTo;
            const targetRow = document.querySelector(`.chat-bubble-row[data-message-id="${targetId}"]`);
            if (targetRow) {
                targetRow.scrollIntoView({ behavior: "smooth", block: "center" });
                targetRow.classList.add("chat-highlight");
                setTimeout(() => targetRow.classList.remove("chat-highlight"), 1200);
            }
        }

        // --- Pin / Unpin ---
        if (e.target.classList.contains("pin-btn")) {
            const id = e.target.dataset.messageId;
            const scope = e.target.dataset.scope;
            const pinUrl = scope === "group" ? `/chat/group/message/${id}/pin/` : `/chat/message/${id}/pin/`;

            fetch(pinUrl, {
                method: "POST",
                headers: { "X-CSRFToken": getCsrf() },
            }).then((r) => r.json()).then((data) => {
                if (data.success) {
                    refreshPinnedBanner();
                } else {
                    alert(data.error || "Could not update pin.");
                }
            });
        }

        if (e.target.closest(".pinned-unpin-btn")) {
            const btn = e.target.closest(".pinned-unpin-btn");
            const id = btn.dataset.messageId;
            const scope = btn.dataset.scope;
            const pinUrl = scope === "group" ? `/chat/group/message/${id}/pin/` : `/chat/message/${id}/pin/`;

            fetch(pinUrl, {
                method: "POST",
                headers: { "X-CSRFToken": getCsrf() },
            }).then(() => refreshPinnedBanner());
        }


        // --- Emoji reactions ---
        if (e.target.classList.contains("react-emoji")) {
            const messageId = e.target.dataset.messageId;
            const scope = e.target.dataset.scope || "private";
            const emoji = e.target.textContent;

            const reactUrl = scope === "group"
                ? `/chat/group/message/${messageId}/react/`
                : `/chat/message/${messageId}/react/`;

            const formData = new FormData();
            formData.append("emoji", emoji);

            fetch(reactUrl, {
                method: "POST",
                headers: { "X-CSRFToken": getCsrf() },
                body: formData,
            })
            .then((r) => r.json())
            .then((data) => {
                const container = document.querySelector(
                    `.chat-reactions[data-message-id="${messageId}"]`
                );

                if (container) {
                    container.innerHTML = data.reactions
                        .map((r) => `<span class="reaction-pill">${r.emoji}</span>`)
                        .join("");
                }
            });
        }
    });

    // --- Auto refresh sidebar ---
    function refreshSidebar() {
        const list = document.getElementById("chat-conv-list");
        if (!list) return;

        fetch("/chat/sidebar-refresh/")
            .then((r) => r.text())
            .then((html) => {
                list.outerHTML = html;
            })
            .catch((error) => console.error("Sidebar refresh failed:", error));
    }

    setInterval(refreshSidebar, 5000);
    const typingIndicator = document.getElementById("typing-indicator");
    const typingAvatars = document.getElementById("typing-avatars");
    const typingText = document.getElementById("typing-text");
    const messageInput = sendForm ? sendForm.querySelector("textarea") : null;

    function typingSetUrl() {
        return mode === "group"
            ? `/chat/group/${threadId}/typing/set/`
            : `/chat/${threadId}/typing/set/`;
    }

    function typingCheckUrl() {
        return mode === "group"
            ? `/chat/group/${threadId}/typing/check/`
            : `/chat/${threadId}/typing/check/`;
    }

    if (messageInput) {
        messageInput.addEventListener("input", function () {
            fetch(typingSetUrl(), {
                method: "POST",
                headers: { "X-CSRFToken": getCsrfToken() },
            });
        });
    }

    function formatTypingText(typers) {
        const names = typers.map((t) => t.name);
        if (names.length === 0) return "";
        if (names.length === 1) return `${names[0]} is typing`;
        if (names.length === 2) return `${names[0]} and ${names[1]} are typing`;
        if (names.length === 3) return `${names[0]}, ${names[1]} and ${names[2]} are typing`;
        return `${names[0]}, ${names[1]} and ${names.length - 2} others are typing`;
    }

    function pollTypingStatus() {
        fetch(typingCheckUrl())
            .then((r) => r.json())
            .then((data) => {
                if (!typingIndicator) return;

                if (mode === "group") {
                    const typers = data.typers || [];
                    if (typers.length === 0) {
                        typingIndicator.classList.add("d-none");
                        return;
                    }
                    if (typingAvatars) {
                        typingAvatars.innerHTML = typers
                            .slice(0, 3)
                            .map((t) => `<img src="${t.avatar_url}" class="typing-avatar" title="${t.name}">`)
                            .join("");
                    }
                    if (typingText) {
                        typingText.textContent = formatTypingText(typers) + "...";
                    }
                    typingIndicator.classList.remove("d-none");
                } else {
                    typingIndicator.classList.toggle("d-none", !data.typing);
                }
            });
    }
    setInterval(pollTypingStatus, 2000);
});