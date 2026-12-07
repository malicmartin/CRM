// Modal on the Today dashboard: reschedule or complete a task.
//
// Rows are rendered by dashboard.html as
//     <tr class="today-task-row" data-task-id="..." ...>
// and this module reacts to clicks on them. It talks to the endpoints in
// app/main/manual_tasks.py:
//     PATCH /api/manual-tasks/<id>            { due_at }
//     POST  /api/manual-tasks/<id>/complete   { log_communication, ... }

const API_BASE = "/api/manual-tasks";

export function initTodayTaskModal() {
    const overlay = document.getElementById("taskModalOverlay");

    // This module is imported on EVERY page (via crm-shell.js), but the
    // modal markup only exists on the dashboard. Do nothing elsewhere.
    if (!overlay) {
        return;
    }

    const byId = (id) => document.getElementById(id);

    const titleEl = byId("taskModalTitle");
    const descriptionEl = byId("taskModalDescription");
    const errorEl = byId("taskModalError");
    const closeButton = byId("taskModalClose");

    const rescheduleForm = byId("taskRescheduleForm");
    const dueAtInput = byId("taskDueAt");

    const completeForm = byId("taskCompleteForm");
    const sequenceHint = byId("taskSequenceHint");
    const logCheckbox = byId("taskLogCommunication");
    const logDetails = byId("taskLogDetails");
    const directionSelect = byId("taskDirection");
    const logSubjectInput = byId("taskLogSubject");
    const logContentInput = byId("taskLogContent");
    const contactDatesCheckbox = byId("taskUpdateContactDates");

    let currentTask = null;   // { id, source, subject }
    let busy = false;
    let lastFocused = null;

    // ----------------------------------------------------------------
    // Open / close
    // ----------------------------------------------------------------

    function openModal(row) {
        currentTask = {
            id: row.dataset.taskId,
            source: row.dataset.source,
            subject: row.dataset.subject || "",
        };

        titleEl.textContent = row.dataset.leadName || "Task";
        descriptionEl.textContent = row.dataset.taskLabel || "";

        // Stored as "YYYY-MM-DD HH:MM"; datetime-local wants a "T".
        dueAtInput.value = (row.dataset.dueAt || "").replace(" ", "T");

        // Reset the completion form to its defaults.
        logCheckbox.checked = false;
        logDetails.hidden = true;
        directionSelect.value = "outbound";
        logSubjectInput.value = "";
        logSubjectInput.placeholder = currentTask.subject;
        logContentInput.value = "";
        contactDatesCheckbox.checked = false;

        sequenceHint.hidden = currentTask.source !== "sequence";

        showError("");
        setBusy(false);

        lastFocused = document.activeElement;
        overlay.hidden = false;
        dueAtInput.focus();
    }

    function closeModal() {
        overlay.hidden = true;
        currentTask = null;

        if (lastFocused && typeof lastFocused.focus === "function") {
            lastFocused.focus();
        }
    }

    // ----------------------------------------------------------------
    // Small helpers
    // ----------------------------------------------------------------

    function showError(message) {
        errorEl.textContent = message;   // textContent: never raw HTML
        errorEl.hidden = !message;
    }

    function setBusy(isBusy) {
        busy = isBusy;

        overlay
            .querySelectorAll("button, input, select, textarea")
            .forEach((element) => {
                element.disabled = isBusy;
            });
    }

    async function request(method, url, body) {
        let response;

        try {
            response = await fetch(url, {
                method,
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });
        } catch (networkError) {
            throw new Error("Could not reach the server. Try again.");
        }

        let payload = null;

        try {
            payload = await response.json();
        } catch (parseError) {
            // handled below
        }

        // The API answers {"success": bool, "message": str, "result": {...}}
        if (!response.ok || !payload || payload.success === false) {
            throw new Error(
                (payload && payload.message) ||
                `Request failed (${response.status}).`
            );
        }

        return payload.result;
    }

    // Run an API call; reload on success so the server re-renders Today.
    async function run(action) {
        if (busy || !currentTask) {
            return;
        }

        setBusy(true);
        showError("");

        try {
            await action();
            window.location.reload();
        } catch (error) {
            showError(error.message);
            setBusy(false);
        }
    }

    // ----------------------------------------------------------------
    // Events
    // ----------------------------------------------------------------

    // Delegated: works no matter when the rows were rendered.
    document.addEventListener("click", (event) => {
        const row = event.target.closest("tr.today-task-row");

        if (row) {
            openModal(row);
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !overlay.hidden) {
            closeModal();
            return;
        }

        if (
            event.key === "Enter" &&
            event.target.matches &&
            event.target.matches("tr.today-task-row")
        ) {
            openModal(event.target);
        }
    });

    closeButton.addEventListener("click", closeModal);

    // Click on the dark backdrop (not the dialog) closes the modal.
    overlay.addEventListener("click", (event) => {
        if (event.target === overlay) {
            closeModal();
        }
    });

    logCheckbox.addEventListener("change", () => {
        logDetails.hidden = !logCheckbox.checked;
    });

    rescheduleForm.addEventListener("submit", (event) => {
        event.preventDefault();

        run(() =>
            request("PATCH", `${API_BASE}/${currentTask.id}`, {
                due_at: dueAtInput.value,   // "YYYY-MM-DDTHH:MM" is accepted
            })
        );
    });

    completeForm.addEventListener("submit", (event) => {
        event.preventDefault();

        const payload = {
            log_communication: logCheckbox.checked,
            update_contact_dates: contactDatesCheckbox.checked,
        };

        // The API rejects direction/subject/content unless logging is on,
        // so only send them when it is.
        if (logCheckbox.checked) {
            payload.direction = directionSelect.value;

            const subject = logSubjectInput.value.trim();
            const content = logContentInput.value.trim();

            if (subject) {
                payload.subject = subject;   // blank -> task's own subject
            }
            if (content) {
                payload.content = content;
            }
        }

        run(() =>
            request(
                "POST",
                `${API_BASE}/${currentTask.id}/complete`,
                payload
            )
        );
    });
}