"""HTTP endpoints for the Today dashboard."""
from datetime import date

from flask import Blueprint, jsonify, request

from ..automation.today.pagination import parse_page
from ..automation.today import (
    get_today,
    get_today_automation,
    get_today_tasks,
)

today_bp = Blueprint(
    "today",
    __name__,
    url_prefix="/api/today",
)


def _respond(fetch, **options):

    raw = request.args.get("date")

    if raw is None:
        return jsonify(fetch(None, **options))

    try:

        day = date.fromisoformat(raw).isoformat()
    except ValueError:

        return jsonify({"error": f"Invalid date {raw!r}. Use YYYY-MM-DD."}), 400

    return jsonify(fetch(day, **options))

def _page_options():

    return {

        "contact_page": parse_page(request.args.get("contact_page")),

        "investigation_page": parse_page(request.args.get("investigation_page")),
    }


@today_bp.route("")
def today_all():
    return _respond(get_today, **_page_options())


@today_bp.route("/automation")
def today_automation():


    return _respond(get_today_automation)


@today_bp.route("/tasks")
def today_tasks():
 
    return _respond(get_today_tasks, **_page_options())