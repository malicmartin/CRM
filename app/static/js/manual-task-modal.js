/**
 * "New task" modal for manual (user-created) tasks.
 *
 * Markup lives in the page template (see contact.html):
 *   - any element with  data-manual-task-open  opens the modal. It carries
 *     data-outreach-id and data-lead-name.
 *   - <dialog id="manual-task-dialog" data-create-url="..."> is the modal.
 *
 * Reuse from other pages (e.g. the Today view):
 *   - add a button with the data attributes above, or
 *   - call window.ManualTaskModal.open(outreachId, leadName)
 *   - listen for the "manual-task:created" event on document to refresh
 *     whatever list the page shows (event.detail is the created task).
 */
(function () {
    "use strict";

    var dialog = document.getElementById("manual-task-dialog");

    if (!dialog || typeof dialog.showModal !== "function") {
        return;
    }

    // Re-parent to <body> so the dialog can never end up inside another
    // <form> (its inputs would otherwise be submitted with that form).
    document.body.appendChild(dialog);

    var createUrl = dialog.dataset.createUrl;
    var subtitle = dialog.querySelector("#mt-subtitle");
    var dueInput = dialog.querySelector("#mt-due-at");
    var subjectInput = dialog.querySelector("#mt-subject");
    var messageInput = dialog.querySelector("#mt-message");
    var errorBox = dialog.querySelector("#mt-error");
    var submitButton = dialog.querySelector("#mt-submit");
    var cancelButton = dialog.querySelector("#mt-cancel");
    var typeInputs = dialog.querySelectorAll('input[name="mt-task-type"]');

    var currentOutreachId = null;
    var busy = false;

    // ---------- helpers ----------

    function pad(n) {
        return String(n).padStart(2, "0");
    }

    // Tomorrow 09:00 in the browser's local time, formatted for
    // <input type="datetime-local"> ("YYYY-MM-DDTHH:MM").
    function defaultDueValue() {
        var d = new Date();
        d.setDate(d.getDate() + 1);
        d.setHours(9, 0, 0, 0);
        return (
            d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" +
            pad(d.getDate()) + "T" + pad(d.getHours()) + ":" +
            pad(d.getMinutes())
        );
    }

    function selectedType() {
        for (var i = 0; i < typeInputs.length; i += 1) {
            if (typeInputs[i].checked) {
                return typeInputs[i].value;
            }
        }
        return null;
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
        submitButton.textContent = value ? "Scheduling\u2026" : "Schedule task";
    }

    function resetForm() {
        typeInputs[0].checked = true;
        dueInput.value = defaultDueValue();
        subjectInput.value = "";
        messageInput.value = "";
        hideError();
        setBusy(false);
    }

    // Backend returns "YYYY-MM-DD HH:MM" (server-local).
    function formatDue(due) {
        var parsed = new Date(String(due).replace(" ", "T"));

        if (isNaN(parsed.getTime())) {
            return due;
        }

        return parsed.toLocaleString(undefined, {
            dateStyle: "medium",
            timeStyle: "short"
        });
    }

    function showToast(text) {
        var toast = document.createElement("div");
        toast.className = "mt-toast";
        toast.setAttribute("role", "status");
        toast.textContent = text;
        document.body.appendChild(toast);

        setTimeout(function () {
            toast.classList.add("mt-toast-hide");
        }, 4000);

        setTimeout(function () {
            toast.remove();
        }, 4500);
    }

    // ---------- open / close ----------

    function openModal(outreachId, leadName) {
        currentOutreachId = Number(outreachId);
        resetForm();

        subtitle.textContent = leadName ? "For " + leadName : "";

        dialog.showModal();
        subjectInput.focus();
    }

    function closeModal() {
        dialog.close();
    }

    // ---------- submit ----------

    async function submit() {
        if (busy) {
            return;
        }

        hideError();

        if (!currentOutreachId) {
            showError("This page has no outreach record to attach the task to.");
            return;
        }

        if (!dueInput.value) {
            showError("Choose a date and time.");
            return;
        }

        if (!subjectInput.value.trim()) {
            showError("Enter a subject.");
            subjectInput.focus();
            return;
        }

        var payload = {
            outreach_id: currentOutreachId,
            task_type: selectedType(),
            due_at: dueInput.value,
            subject: subjectInput.value,
            message: messageInput.value
        };

        setBusy(true);

        try {
            var response = await fetch(createUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                body: JSON.stringify(payload)
            });

            var data = null;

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
                return;
            }

            closeModal();
            showToast("Task scheduled for " + formatDue(data.result.due_at) + ".");

            document.dispatchEvent(
                new CustomEvent("manual-task:created", { detail: data.result })
            );
        } catch (networkError) {
            showError("Could not reach the server. Please try again.");
        } finally {
            setBusy(false);
        }
    }

    // ---------- wiring ----------

    // Delegated, so buttons added later (e.g. rows on the Today view) work.
    document.addEventListener("click", function (event) {
        var trigger = event.target.closest("[data-manual-task-open]");

        if (!trigger || trigger.disabled) {
            return;
        }

        openModal(trigger.dataset.outreachId, trigger.dataset.leadName);
    });

    submitButton.addEventListener("click", submit);
    cancelButton.addEventListener("click", closeModal);

    // Click on the backdrop (the <dialog> element itself) closes it.
    dialog.addEventListener("click", function (event) {
        if (event.target === dialog) {
            closeModal();
        }
    });

    // Enter in a single-line field submits (not in the textarea).
    dialog.addEventListener("keydown", function (event) {
        if (
            event.key === "Enter" &&
            event.target.matches('input[type="text"], input[type="datetime-local"]')
        ) {
            event.preventDefault();
            submit();
        }
    });

    window.ManualTaskModal = { open: openModal };
})();