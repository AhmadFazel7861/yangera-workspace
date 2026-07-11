document.addEventListener("DOMContentLoaded", function () {
    const fileInput = document.getElementById("chat-file-input");
    const preview = document.getElementById("chat-file-preview");

    if (!fileInput || !preview) return;

    fileInput.addEventListener("change", function () {
        if (fileInput.files.length > 0) {
            preview.textContent = `Attached: ${fileInput.files[0].name}`;
            preview.classList.remove("d-none");
        } else {
            preview.classList.add("d-none");
        }
    });
});