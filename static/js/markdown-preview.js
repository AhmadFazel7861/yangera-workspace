document.addEventListener("DOMContentLoaded", function () {
    const contentField = document.getElementById("markdown-content");
    const previewBox = document.getElementById("markdown-preview");

    if (!contentField || !previewBox) return;

    // Minimal client-side Markdown-to-HTML preview — intentionally basic
    // (headings, bold, italic, links, lists) rather than a full parser,
    // since the AUTHORITATIVE render happens server-side via Python's
    // markdown library on save. This is a rough visual aid only.
    function renderPreview(text) {
        let html = text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");

        html = html
            .replace(/^### (.*$)/gim, "<h5>$1</h5>")
            .replace(/^## (.*$)/gim, "<h4>$1</h4>")
            .replace(/^# (.*$)/gim, "<h3>$1</h3>")
            .replace(/\*\*(.*?)\*\*/gim, "<strong>$1</strong>")
            .replace(/\*(.*?)\*/gim, "<em>$1</em>")
            .replace(/\[(.*?)\]\((.*?)\)/gim, '<a href="$2">$1</a>')
            .replace(/^- (.*$)/gim, "<li>$1</li>")
            .replace(/\n/gim, "<br>");

        previewBox.innerHTML = html;
    }

    contentField.addEventListener("input", function () {
        renderPreview(contentField.value);
    });

    renderPreview(contentField.value);
});