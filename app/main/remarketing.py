
from flask import Blueprint, current_app, jsonify, request

from ..automation.execution.db_sessions import transaction
from ..helpers.remarketing_service import (
    SelectionChanged,
    list_options,
    preview_remarketing,
    run_remarketing,
)

# Register all remarketing endpoints under a shared URL prefix.
remarketing_bp = Blueprint(
    "remarketing",
    __name__,
    url_prefix="/automation/remarketing",
)


def _json_error(message, status):
    """
    Build a consistent JSON error response.

    Args:
        message: Error message displayed to the frontend.
        status: HTTP status code (400, 409, 500, etc.).

    Returns:
        A Flask response containing the error message and HTTP status.
    """
    return (
        jsonify(
            {
                "success": False,
                "message": message,
            }
        ),
        status,
    )


def _read_payload():
    """
    Read and validate the JSON request body.

    Expected request structure:
    {
        "campaign": "estate_agents",
        "filters": {
            "language": "en",
            "area": "London",
            "service": "Estate agents",
            "website_status": "good",
            "gbp_status": null
        }
    }

    Returns:
        A tuple containing:
        - Cleaned campaign name.
        - Filters dictionary.
        - Complete original request dictionary.

    Raises:
        ValueError: If the request body or campaign is invalid.
    """

		# silent=True prevents Flask from immediately raising an error
    # when the request body is missing or contains invalid JSON.
    data = request.get_json(silent=True)

		# The request must contain a JSON object/dictionary.
    if not isinstance(data, dict):
        raise ValueError("Request body must be JSON.")

		# Extract the selected campaign.
    campaign = data.get("campaign")

		# Campaign must be a non-empty string.
    if not isinstance(campaign, str) or not campaign.strip():
        raise ValueError("Choose a campaign.")


		# Return the cleaned campaign name, filters, and original data.
    # The complete data dictionary is needed by /run for expected_count.
    return campaign.strip(), data.get("filters") or {}, data


def _handle(work, commit=False):
    """
    Execute a database operation inside a transaction.

    Args:
        work: Function receiving a database cursor and performing
              the requested operation.
        commit: Whether to explicitly commit database changes.

    Returns:
        JSON success response when the operation completes.
        JSON error response when an exception occurs.

    This function centralises:
        - Database connection and transaction management.
        - Execution of the requested operation.
        - Database commits.
        - Exception handling.
        - Standardised API responses.
    """
    
    try:
        # Open the database transaction and obtain its connection
        # and cursor.
        with transaction() as (conn, cursor):

						# Execute the operation passed by the endpoint.
            # The operation receives the database cursor.
            result = work(cursor)

						# Read-only operations leave commit=False.
            # Operations that modify the database explicitly commit.
            if commit:
                conn.commit()

		# A changed selection has its own HTTP status.
    # This exception must be caught before ValueError because
    # SelectionChanged inherits from ValueError.
    except SelectionChanged as exc:
        return _json_error(str(exc), 409)

		# Invalid request data or business-rule violations.
    except ValueError as exc:
        return _json_error(str(exc), 400)


		# Unexpected errors are logged with their traceback.
    # The frontend receives a generic message instead of internal
    # exception details.
    except Exception:
        current_app.logger.exception("Remarketing request failed")
        return _json_error(
            "Remarketing failed. Check the server log.",
            500,
        )

		# Reached only if the operation completed successfully.
    return jsonify(
        {
            "success": True,
            "result": result,
        }
    )


# ---------------------------------------------------------
# GET /automation/remarketing/options
# ---------------------------------------------------------
# Retrieves available campaigns and available filter values.
# Used to populate frontend dropdowns.
# ---------------------------------------------------------
@remarketing_bp.route("/options")
def options():
    # list_options accepts a cursor, so it can be passed directly
    # to the shared handler.
    return _handle(list_options)


# ---------------------------------------------------------
# POST /automation/remarketing/preview
# ---------------------------------------------------------
# Calculates which leads match the selected campaign and filters.
# Does not explicitly commit any database changes.
# ---------------------------------------------------------
@remarketing_bp.route("/preview", methods=["POST"])
def preview():

		# Define the operation that will run inside the transaction.
    def work(cursor):

				# Read the request.
        # The complete request dictionary is unnecessary here,
        # so the third returned value is ignored.
        campaign, filters, _ = _read_payload()
        
				# Calculate the eligible leads and return preview information.
        return preview_remarketing(cursor, campaign, filters)

		# Execute without explicitly committing.
    return _handle(work)


# ---------------------------------------------------------
# POST /automation/remarketing/run
# ---------------------------------------------------------
# Performs the actual remarketing enrollment.
# Requires expected_count from the previous preview.
# ---------------------------------------------------------
@remarketing_bp.route("/run", methods=["POST"])
def run():

    def work(cursor):
        
				# Read the campaign, filters, and complete request data.
        campaign, filters, data = _read_payload()

				# The frontend must send the number of leads returned
        # by the previous preview.
        expected = data.get("expected_count")

				# Validate that expected_count is an integer.
        # bool must be explicitly rejected because bool is a subclass
        # of int in Python (True and False would otherwise pass).
        if not isinstance(expected, int) or isinstance(expected, bool):
            raise ValueError(
                "expected_count is required. Run a preview first."
            )


				# Recalculate the eligible leads and enroll them.
        # The service compares the current lead count against
        # the count supplied by the frontend.
        return run_remarketing(
            cursor,
            campaign,
            filters,
            expected,
        )

		# This operation modifies the database, so request an explicit
    # commit after the work function completes successfully.
    return _handle(work, commit=True)