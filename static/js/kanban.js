document.addEventListener("DOMContentLoaded", function () {
    const board = document.querySelector(".kanban-board");
    if (!board) return;

    const columnBodies = board.querySelectorAll(".kanban-column-body");
    let draggedCard = null;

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

    function updateTaskStatus(taskId, newStatus, cardEl) {
        const formData = new FormData();
        formData.append("status", newStatus);

        fetch(`/tasks/${taskId}/update-status-ajax/`, {
            method: "POST",
            headers: { "X-CSRFToken": getCsrfToken() },
            body: formData,
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.success) {
                    cardEl.classList.toggle("kanban-card-overdue", data.is_overdue);
                    updateColumnCounts();
                } else {
                    console.error("Status update failed:", data.error);
                }
            })
            .catch((error) => console.error("Failed to update task status:", error));
    }

    function updateColumnCounts() {
        columnBodies.forEach((body) => {
            const column = body.closest(".kanban-column");
            const badge = column.querySelector(".kanban-column-header .badge");
            const count = body.querySelectorAll(".kanban-card").length;
            badge.textContent = count;
        });
    }

    board.querySelectorAll(".kanban-card").forEach((card) => {
        card.addEventListener("dragstart", function () {
            draggedCard = card;
            card.classList.add("dragging");
        });

        card.addEventListener("dragend", function () {
            card.classList.remove("dragging");
            draggedCard = null;
        });
    });

    columnBodies.forEach((body) => {
        body.addEventListener("dragover", function (event) {
            event.preventDefault();
            body.classList.add("kanban-column-dragover");
        });

        body.addEventListener("dragleave", function () {
            body.classList.remove("kanban-column-dragover");
        });

        body.addEventListener("drop", function (event) {
            event.preventDefault();
            body.classList.remove("kanban-column-dragover");

            if (!draggedCard) return;

            const newStatus = body.dataset.status;
            const taskId = draggedCard.dataset.taskId;

            body.appendChild(draggedCard);
            updateTaskStatus(taskId, newStatus, draggedCard);
        });
    });
});