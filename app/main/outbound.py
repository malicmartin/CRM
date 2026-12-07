from datetime import date
from flask import Blueprint, jsonify, request
from ..automation.start_outbound import start_outbound
from ..automation.unsubscribe_sync import UnsubscribeSyncError

# Blueprint for outbound automation endpoints.
outbound = Blueprint(
    "outbound",
    __name__,
)

# This registers an endpoint at:
# POST /automation/start-outbound
# The POST method indicates that 
# this endpoint triggers an operation 
# rather than simply retrieving information.
@outbound.route(
    "/automation/start-outbound",
    methods=["POST"],
)

def trigger_outbound():
    # Retrieve and validate the date
    # request.args.get("date") retrieves the optional date query parameter.
    raw = request.args.get("date")


    try:
        # If a date was provided, date.fromisoformat() validates it.
        # example: POST /automation/start-outbound?date=2026-12-05
        # .isoformat() converts the validated date back 
        # into a standardized YYYY-MM-DD string.
        # If no date was provided, day becomes None.
        day = date.fromisoformat(raw).isoformat() if raw else None

    # If the date is invalid, the endpoint returns a JSON error with HTTP status 400 (Bad Request).
    except ValueError:
        return jsonify(
            {"success": False, "message": f"Invalid date {raw!r}. Use YYYY-MM-DD."}
        ), 400


    # Execute the outbound automation
    try:
        # This is where the Flask route hands 
        # control over to the actual automation.
        # start_outbound(day) executes the outbound workflow.
        # Its return value is stored in result.
        result = start_outbound(day)
    # If unsubscribe synchronization fails and raises 
    # UnsubscribeSyncError, the exception is caught.
    # The endpoint returns an error response with 
    # HTTP status 503 (Service Unavailable).
    # (we're only catching UnsubscribeSyncError here)
    except UnsubscribeSyncError as exc:
        return jsonify(
            {"success": False, "message": f"Outbound aborted: {exc}"}
        ), 503

    # If the automation finishes without raising the handled 
    # exception, the endpoint returns a JSON response containing:
    # -success: Indicates successful execution
    # -message: Human-readable confirmation
    # -result: Statistics returned by start_outbound()
    return jsonify(
        {
            "success": True,
            "message": "Outbound automation completed.",
            "result": result,
        }
    )