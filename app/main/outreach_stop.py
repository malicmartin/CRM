from flask import Blueprint, current_app, jsonify, request

from ..automation.execution.db_sessions import transaction
from ..helpers.stop_outreach import stop_outreach


# Defines a Flask endpoint responsible for stopping 
# an outreach process for a specific lead within
# the "outreach_stop" (internal name for the Blueprint)
# every route registered in this Blueprint starts with:
# /automation/outreach
outreach_stop_bp = Blueprint(
    "outreach_stop",
    __name__,
    url_prefix="/automation/outreach",
)


# This is a small helper function that standardizes error responses.
# It accepts two arguments:
# message: Human-readable error description.
# status: HTTP status code.
def _json_error(message, status):
    return (
        jsonify(
            {
                "success": False,
                "message": message,
            }
        ),
        status,
    )


# Stops outreach for a specific lead.
# Endpoint: POST /automation/outreach/<lead_id>/stop
#
# Expects a JSON request body containing the desired final
# outreach status, for example: {"status": "not_interested"}.
@outreach_stop_bp.route("/<int:lead_id>/stop", methods=["POST"])
def stop(lead_id):

    # Parse the incoming request body as JSON.
    # silent=True prevents Flask from raising a parsing exception;
    # invalid or missing JSON is returned as None instead.
    data = request.get_json(silent=True)


    # Ensure the request body is a JSON object (Python dictionary).
    # Other JSON types, missing bodies, and invalid JSON are rejected.
    if not isinstance(data, dict):
        # If the request doesn't satisfy this requirement, 
        # execution stops immediately and returns HTTP 400.
        return _json_error("Request body must be JSON.", 400)

    # Extract the requested final outreach status.
    # The stop_outreach helper validates whether the status is allowed.
    status = data.get("status")

    # Try to
    try:

        # Open a database transaction and obtain its connection
        # and cursor. The transaction context manager handles rollback
        # on exceptions and closes the connection when finished.
        with transaction() as (conn, cursor):

            # Execute the business logic for stopping outreach.
            # This updates the outreach record, stops its sequence,
            # closes open campaign enrollment, and cancels pending
            # sequence-generated human tasks.
            result = stop_outreach(cursor, lead_id, status)

            # Persist all database changes made by stop_outreach
            # and its associated operations.
            conn.commit()

    # ValueError represents an expected business or validation error,
    # such as an invalid status or a lead without an outreach record.
    # Return the validation message to the client as HTTP 400.
    except ValueError as exc:
        return _json_error(str(exc), 400)


    # Catch unexpected errors, log the exception and traceback
    # for debugging, and return a generic server error to the client.
    except Exception:
        current_app.logger.exception("Stopping outreach failed")
        return _json_error(
            "Stopping outreach failed. Check the server log.",
            500,
        )

    # Return the result of the operation after the database
    # transaction has completed successfully.
    return jsonify(
        {
            "success": True,
            "result": result,
        }
    )