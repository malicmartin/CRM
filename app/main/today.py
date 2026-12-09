"""HTTP endpoints for the Today dashboard.

This module is responsible for the HTTP/API layer.

It:
    - Defines the URL routes used by the Today dashboard.
    - Reads query parameters from incoming HTTP requests.
    - Validates the requested date.
    - Reads pagination parameters.
    - Calls the appropriate service-layer function.
    - Converts the returned Python data into JSON responses.

Business logic and database operations are handled by other modules.
"""

# Import date to validate and normalize dates supplied through the API.
from datetime import date

# Blueprint allows us to group related Flask routes into one module.
# jsonify converts Python dictionaries/lists into HTTP JSON responses.
# request provides access to incoming HTTP request data and query parameters.
from flask import Blueprint, jsonify, request

# Import the pagination helper used to validate page numbers.
from ..automation.today.pagination import parse_page

# Import the public service functions exposed by the Today package.
# These functions coordinate database access and dashboard data processing.
from ..automation.today import (
    get_today,
    get_today_automation,
    get_today_tasks,
)


# Create a Flask Blueprint for the Today dashboard.
#
# "today" is the internal name of this Blueprint.
# __name__ helps Flask locate resources associated with this module.
# url_prefix means every route defined below starts with /api/today.
#
# For example:
#   /api/today
#   /api/today/automation
#   /api/today/tasks
today_bp = Blueprint(
    "today",
    __name__,
    url_prefix="/api/today",
)


def _respond(fetch, **options):
    """Execute a Today service function and return its result as JSON.

    This helper avoids repeating the same date-handling and response
    logic in all three API endpoints.

    Parameters:
        fetch:
            The service function that should be executed.
            Examples: get_today, get_today_tasks.

        **options:
            Additional keyword arguments passed to the service function.
            These can include pagination settings.

    Returns:
        A Flask JSON response containing the requested dashboard data.

        If the supplied date is invalid, returns a JSON error with
        HTTP status code 400.
    """

    # Read the optional "date" query parameter from the URL.
    #
    # Example:
    #   GET /api/today?date=2026-12-08
    #
    # If the parameter is not provided, raw will be None.
    raw = request.args.get("date")


    # If no date was supplied, pass None to the service function.
    #
    # The service layer is responsible for resolving None to today's date.
    if raw is None:
        return jsonify(fetch(None, **options))

    try:

        # Convert the supplied string into a Python date object.
        # Then convert it back to ISO format (YYYY-MM-DD).
        #
        # This validates the date and normalizes its representation.
        #
        # Example:
        #   "2026-12-08" -> date object -> "2026-12-08"
        day = date.fromisoformat(raw).isoformat()
        # An invalid date cannot be processed.
        #
        # Return a JSON error message and HTTP 400 (Bad Request).
    except ValueError:
        return jsonify({"error": f"Invalid date {raw!r}. Use YYYY-MM-DD."}), 400
    
    # Execute the requested service function using the validated date.
    #
    # **options unpacks the additional keyword arguments.
    # For example:
    #   fetch(day, contact_page=2, investigation_page=1)
    #
    # jsonify converts the returned Python data into a JSON response.
    return jsonify(fetch(day, **options))



def _page_options():
    """Read and validate the pagination parameters from the request.

    The Today dashboard has two independently paginated task lists:
        - Contact tasks
        - Investigation tasks

    Both page numbers are read from the URL query parameters.

    If a parameter is missing or invalid, parse_page() returns page 1.

    Returns:
        A dictionary containing the validated page numbers.
    """
    return {
        # Read the requested contact-task page.
        # parse_page converts it into a valid positive integer.
        "contact_page": parse_page(request.args.get("contact_page")),
        # Read the requested investigation-task page.
        # This pagination is independent of the contact-task pagination.
        "investigation_page": parse_page(request.args.get("investigation_page")),
    }



# ---------------------------------------------------------------------
# API ENDPOINT 1: Complete Today dashboard
# ---------------------------------------------------------------------

# GET /api/today
#
# Returns both:
#   - Automated outreach information
#   - Manual task information
#
# Optional query parameters:
#   date
#   contact_page
#   investigation_page
#
# Example:
#   GET /api/today?date=2026-12-08&contact_page=2
@today_bp.route("")
def today_all():

    # _respond handles date validation and executes get_today().
    #
    # _page_options() supplies the pagination settings.
    # The ** operator unpacks the dictionary into keyword arguments.
    return _respond(get_today, **_page_options())


# ---------------------------------------------------------------------
# API ENDPOINT 2: Automated outreach only
# ---------------------------------------------------------------------

# GET /api/today/automation
#
# Returns the automated email workload without the manual task lists.
#
# Optional query parameter:
#   date
@today_bp.route("/automation")
def today_automation():

    # No pagination options are necessary for this endpoint.
    return _respond(get_today_automation)

# ---------------------------------------------------------------------
# API ENDPOINT 3: Manual tasks only
# ---------------------------------------------------------------------

# GET /api/today/tasks
#
# Returns the manual task lists:
#   - Contact tasks
#   - Investigation tasks
#
# Optional query parameters:
#   date
#   contact_page
#   investigation_page
@today_bp.route("/tasks")
def today_tasks():
    # Pass the selected pagination settings to the service layer.
    return _respond(get_today_tasks, **_page_options())