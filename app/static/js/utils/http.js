// Error pages may not be JSON; don't let that hide the status.
export function readJson(response) {
    return response.json().catch(function () {
        return {};
    });
}