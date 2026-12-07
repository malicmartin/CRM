/**
 * "Stop outreach" modal on the contact page.
 *
 * Markup: partials/stop-outreach-modal.html (included by contact.html).
 *   - #stopOutreachOpen  button in the page header. Its data-stop-url
 *     is the POST endpoint: /automation/outreach/<lead_id>/stop
 *   - #stopOutreachOverlay  the modal.
 *
 * Safe to run on every page: it does nothing if the elements are missing.
 */
export function initStopOutreach() {
    const openButton = document.getElementById("stopOutreachOpen");
    const overlay = document.getElementById("stopOutreachOverlay");

    if (!openButton || !overlay) {
        return;
    }

    // Move the modal to <body> so it can never sit inside another <form>
    // (nested forms are invalid HTML and would break submit).
    document.body.appendChild(overlay);

    const form = overlay.querySelector("#stopOutreachForm");
    const closeButton = overlay.querySelector("#stopOutreachClose");
    const cancelButton = overlay.querySelector("#stopOutreachCancel");
    const submitButton = overlay.querySelector("#stopOutreachSubmit");
    const errorBox = overlay.querySelector("#stopOutreachError");

    let busy = false;

    function selectedStatus() {
        const checked = form.querySelector(
            'input[name="stop-status"]:checked'
        );

        return checked ? checked.value : null;
    }

    function showError(message) {
        errorBox.textContent = message;
        errorBox.hidden = false;
    }

    function hideError() {
        errorBox.textContent = "";
        errorBox.hidden = true;
    }

    function setBusy(value) {
        busy = value;
        submitButton.disabled = value;
        cancelButton.disabled = value;
        submitButton.textContent = value ? "Stopping\u2026" : "Stop outreach";
    }

    function openModal() {
        form.reset();
        hideError();
        setBusy(false);
        overlay.hidden = false;
        form.querySelector("input").focus();
    }

    function closeModal() {
        if (busy) {
            return;
        }

        overlay.hidden = true;
        openButton.focus();
    }

    async function submit(event) {
        event.preventDefault();

        if (busy) {
            return;
        }

        hideError();

        const status = selectedStatus();

        if (!status) {
            showError("Choose a reason.");
            return;
        }

        setBusy(true);

        try {
            const response = await fetch(openButton.dataset.stopUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                body: JSON.stringify({ status }),
            });

            let data = null;

            try {
                data = await response.json();
            } catch (parseError) {
                data = null;
            }

            if (!response.ok || !data || !data.success) {
                showError(
                    (data && data.message) ||
                    "Request failed (" + response.status + ")."
                );
                setBusy(false);
                return;
            }

            // Reload so the page shows the new status. The button stays
            // busy until then, which prevents a double submit.
            window.location.reload();
        } catch (networkError) {
            showError("Could not reach the server. Please try again.");
            setBusy(false);
        }
    }

    openButton.addEventListener("click", openModal);
    closeButton.addEventListener("click", closeModal);
    cancelButton.addEventListener("click", closeModal);
    form.addEventListener("submit", submit);

    // Click on the dark backdrop closes it.
    overlay.addEventListener("click", function (event) {
        if (event.target === overlay) {
            closeModal();
        }
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && !overlay.hidden) {
            closeModal();
        }
    });
}