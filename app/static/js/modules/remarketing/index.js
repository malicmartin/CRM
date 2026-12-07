import {createRemarketingApi} from "./api.js";
import {createResultView, fillSelect} from "./view.js";

// Remarketing modal.
//
// Two steps by design: Preview shows exactly who would be re-entered,
// and only then can the confirm button be used. Changing any input
// after a preview disables confirm again, so what you confirm is
// always what you previewed.
//
// Endpoint URLs come from data-* attributes on #remarketing-modal
// (rendered by Jinja in crm-shell.html).
const FILTER_FIELDS = [
    "language",
    "area",
    "service",
    "website_status",
    "gbp_status"
];

export function initRemarketing() {
    const modal = document.getElementById("remarketing-modal");
    const form = document.getElementById("remarketing-form");
    const openButton = document.getElementById("remarketing-button");
    const closeButton =
        document.getElementById("close-remarketing-button");
    const cancelButton =
        document.getElementById("cancel-remarketing-button");
    const previewButton =
        document.getElementById("remarketing-preview-button");
    const confirmButton =
        document.getElementById("remarketing-confirm-button");
    const resultBox = document.getElementById("remarketing-result");
    const campaignSelect =
        document.getElementById("remarketing-campaign");

    const api = createRemarketingApi({
        options: modal.dataset.optionsUrl,
        preview: modal.dataset.previewUrl,
        run: modal.dataset.runUrl
    });
    const view = createResultView(resultBox);

    let previewedPayload = null;
    let previewedCount = 0;

    function filterSelect(field) {
        return document.getElementById("remarketing-" + field);
    }

    function readPayload() {
        const filters = {};

        FILTER_FIELDS.forEach(function (field) {
            const value = filterSelect(field).value;
            filters[field] = value === "" ? null : value;
        });

        return {
            campaign: campaignSelect.value,
            filters: filters
        };
    }

    function invalidatePreview() {
        previewedPayload = null;
        previewedCount = 0;
        confirmButton.disabled = true;
        view.clear();
    }

    function setBusy(busy) {
        previewButton.disabled = busy;
        cancelButton.disabled = busy;
        closeButton.disabled = busy;

        if (busy) {
            confirmButton.disabled = true;
        }
    }

    async function loadOptions() {
        const options = await api.loadOptions();

        fillSelect(
            campaignSelect,
            options.campaigns,
            options.campaigns.length
                ? "Select a campaign"
                : "No active campaigns"
        );

        FILTER_FIELDS.forEach(function (field) {
            fillSelect(
                filterSelect(field),
                options.filters[field],
                "Any"
            );
        });
    }

    async function openModal() {
        invalidatePreview();
        modal.style.display = "flex";

        try {
            await loadOptions();
        } catch (error) {
            view.showMessage(error.message, true);
        }
    }

    function closeModal() {
        modal.style.display = "none";
    }

    openButton.addEventListener("click", openModal);
    closeButton.addEventListener("click", closeModal);
    cancelButton.addEventListener("click", closeModal);

    modal.addEventListener("click", function (event) {
        if (event.target === modal) {
            closeModal();
        }
    });

    form.addEventListener("change", invalidatePreview);

    previewButton.addEventListener("click", async function () {
        const payload = readPayload();

        if (!payload.campaign) {
            view.showMessage("Choose a campaign first.", true);
            return;
        }

        const originalText = previewButton.textContent;
        setBusy(true);
        previewButton.textContent = "Checking...";

        try {
            const result = await api.preview(payload);

            previewedPayload = payload;
            previewedCount = result.matched;

            const noFilters = FILTER_FIELDS.every(function (field) {
                return payload.filters[field] === null;
            });

            view.showPreview(result, noFilters);
            confirmButton.disabled = previewedCount === 0;
        } catch (error) {
            previewedPayload = null;
            view.showMessage(error.message, true);
        } finally {
            previewButton.textContent = originalText;
            previewButton.disabled = false;
            cancelButton.disabled = false;
            closeButton.disabled = false;
            confirmButton.disabled =
                previewedPayload === null || previewedCount === 0;
        }
    });

    form.addEventListener("submit", async function (event) {
        event.preventDefault();

        if (previewedPayload === null) {
            return;
        }

        const proceed = window.confirm(
            "Re-enter " + previewedCount + " lead" +
            (previewedCount === 1 ? "" : "s") +
            " into '" + previewedPayload.campaign + "'?\n\n" +
            "Their sequence restarts from step 1."
        );

        if (!proceed) {
            return;
        }

        const originalText = confirmButton.textContent;
        setBusy(true);
        confirmButton.textContent = "Working...";

        try {
            const result = await api.run(previewedPayload, previewedCount);

            alert(
                "Remarketing completed.\n\n" +
                "Campaign: " + result.campaign + "\n" +
                "Leads re-entered: " + result.enrolled
            );

            closeModal();
            window.location.reload();
        } catch (error) {
            // Selection changes and failures both require a fresh preview.
            previewedPayload = null;
            previewedCount = 0;
            view.showMessage(error.message, true);
        } finally {
            confirmButton.textContent = originalText;
            previewButton.disabled = false;
            cancelButton.disabled = false;
            closeButton.disabled = false;
            confirmButton.disabled = previewedPayload === null;
        }
    });
}