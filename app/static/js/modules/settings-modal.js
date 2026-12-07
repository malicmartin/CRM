// Settings modal: open / close / click-outside-to-close.
export function initSettingsModal() {
    const settingsButton =
        document.getElementById("settings-button");

    const settingsModal =
        document.getElementById("settings-modal");

    const closeSettingsButton =
        document.getElementById("close-settings-button");

    const cancelSettingsButton =
        document.getElementById("cancel-settings-button");

    settingsButton.addEventListener("click", function () {
        settingsModal.style.display = "flex";
    });

    closeSettingsButton.addEventListener("click", function () {
        settingsModal.style.display = "none";
    });

    cancelSettingsButton.addEventListener("click", function () {
        settingsModal.style.display = "none";
    });

    settingsModal.addEventListener("click", function (event) {
        if (event.target === settingsModal) {
            settingsModal.style.display = "none";
        }
    });
}