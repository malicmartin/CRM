from flask import request, redirect, url_for

from .main import main

from ..config.settings import update_settings


@main.route("/settings", methods=["POST"])

def settings():

    new_contact_limit = int(
        request.form.get("daily_new_contact_max_emails")
    )

    follow_up_limit = int(
        request.form.get("daily_follow_up_max_emails")
    )

    update_settings(
        new_contact_limit,
        follow_up_limit
    )

    return redirect(
        request.referrer or url_for("main.dashboard")
    )