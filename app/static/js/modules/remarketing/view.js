// Pure DOM rendering for the remarketing modal (no fetching, no state).

export function fillSelect(select, values, placeholder) {
    select.textContent = "";

    const first = document.createElement("option");
    first.value = "";
    first.textContent = placeholder;
    select.appendChild(first);

    values.forEach(function (value) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value;
        select.appendChild(option);
    });
}

function describeCounts(counts) {
    return Object.keys(counts).map(function (key) {
        return key + " " + counts[key];
    }).join(", ");
}

export function createResultView(resultBox) {
    function addLine(text, className) {
        const line = document.createElement("div");

        if (className) {
            line.className = className;
        }

        line.textContent = text;
        resultBox.appendChild(line);

        return line;
    }

    function clear() {
        resultBox.textContent = "";
    }

    function showMessage(text, isError) {
        clear();
        addLine(text, isError ? "remarketing-error" : "remarketing-muted");
    }

    function showPreview(result, noFilters) {
        clear();

        const headline = addLine(
            result.matched + " lead" +
            (result.matched === 1 ? "" : "s") +
            " will be re-entered into '" + result.campaign + "'."
        );
        headline.style.fontWeight = "600";

        if (noFilters) {
            addLine(
                "No filters selected: this applies to ALL eligible leads.",
                "remarketing-error"
            );
        }

        if (result.matched > 0) {
            addLine(
                "Current status: " + describeCounts(result.by_status),
                "remarketing-muted"
            );
            addLine(
                "Re-entering restarts their sequence from step 1.",
                "remarketing-muted"
            );
        }

        if (Object.keys(result.excluded).length > 0) {
            addLine(
                "Skipped: " + describeCounts(result.excluded),
                "remarketing-muted"
            );
        }

        if (result.sample.length > 0) {
            addLine("Includes:", "remarketing-muted");

            const list = document.createElement("ul");

            result.sample.forEach(function (lead) {
                const item = document.createElement("li");
                const name = lead.display_name || ("Lead #" + lead.lead_id);
                const area = lead.area ? " (" + lead.area + ")" : "";
                item.textContent = name + area;
                list.appendChild(item);
            });

            if (result.matched > result.sample.length) {
                const more = document.createElement("li");
                more.textContent =
                    "and " + (result.matched - result.sample.length) +
                    " more";
                list.appendChild(more);
            }

            resultBox.appendChild(list);
        }
    }

    return {clear, showMessage, showPreview};
}