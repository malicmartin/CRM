// "Start Outbound" nav button. The endpoint URL comes from the
// button's data-url attribute (rendered by Jinja in crm-shell.html).
export function initOutbound() {
    const startOutboundButton =
        document.getElementById("start-outbound-button");

    if (!startOutboundButton) {
        return;
    }

    const triggerUrl = startOutboundButton.dataset.url;

    startOutboundButton.addEventListener("click", async function () {
        const day = new URLSearchParams(window.location.search).get("date");

        if (
            day &&
            !confirm(
                "Simulating " +
                    day +
                    ". This will send real emails to records due on that date. Continue?"
            )
        ) {
            return;
        }

        const url = day
            ? triggerUrl + "?date=" + encodeURIComponent(day)
            : triggerUrl;

        const originalText = startOutboundButton.textContent;

        startOutboundButton.disabled = true;
        startOutboundButton.textContent = "Starting...";

        try {
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                }
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                throw new Error(
                    data.message || "Outbound automation failed."
                );
            }

            const result = data.result;

            alert(
                "Outbound automation completed.\n\n" +
                    "New contacts: " + result.new_contacts + "\n" +
                    "Follow-ups: " + result.follow_ups + "\n" +
                    "Total: " + result.total
            );
        } catch (error) {
            alert(
                "Outbound automation failed.\n\n" +
                    (error.message || "Unknown error")
            );
        } finally {
            startOutboundButton.disabled = false;
            startOutboundButton.textContent = originalText;
        }
    });
}