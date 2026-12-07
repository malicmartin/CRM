// Entry point for crm-shell.html (loaded as <script type="module">).
// Module scripts are deferred, so the DOM is fully parsed by the time
// this runs: no DOMContentLoaded wrapper needed.
import {initSettingsModal} from "./modules/settings-modal.js";
import {initOutbound} from "./modules/outbound.js";
import {initRemarketing} from "./modules/remarketing/index.js";
import { initTodayTaskModal } from "./modules/today-task-modal.js";
import { initStopOutreach } from "./modules/stop-outreach.js";

// Each feature is initialised on its own so one failing (e.g. a missing
// element) can't stop the others. Same isolation the two separate
// inline scripts had before.
[
    ["settings modal", initSettingsModal],
    ["outbound", initOutbound],
    ["remarketing", initRemarketing],
    ["today task modal", initTodayTaskModal],
    ["stop outreach", initStopOutreach],
].forEach(function ([name, init]) {
    try {
        init();
    } catch (error) {
        console.error("CRM shell: failed to initialise " + name, error);
    }
});