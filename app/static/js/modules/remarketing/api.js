import { readJson } from "../../utils/http.js";

// All network calls for the remarketing modal.
// Each function resolves with data.result or throws an Error whose
// message is safe to show to the user.
export function createRemarketingApi(urls) {
    async function loadOptions() {
        const response = await fetch(urls.options);
        const data = await readJson(response);

        if (!response.ok || !data.success) {
            throw new Error(
                data.message || "Could not load remarketing options."
            );
        }

        return data.result;
    }

    async function preview(payload) {
        const response = await fetch(urls.preview, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(payload)
        });

        const data = await readJson(response);

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Preview failed.");
        }

        return data.result;
    }

    async function run(payload, expectedCount) {
        const response = await fetch(urls.run, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                campaign: payload.campaign,
                filters: payload.filters,
                expected_count: expectedCount
            })
        });

        const data = await readJson(response);

        if (!response.ok || !data.success) {
            throw new Error(data.message || "Remarketing failed.");
        }

        return data.result;
    }

    return {loadOptions, preview, run};
}