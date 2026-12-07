

import json
from pathlib import Path


SETTINGS_FILE = Path(__file__).parent / "settings.json"


def get_settings():


    with open(
        SETTINGS_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


def update_settings(
    new_contact_limit,
    follow_up_limit
):


    settings = {
        "daily_new_contact_max_emails": new_contact_limit,
        "daily_follow_up_max_emails": follow_up_limit
    }

    with open(
        SETTINGS_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            settings,
            file,
            indent=4
        )

    return settings