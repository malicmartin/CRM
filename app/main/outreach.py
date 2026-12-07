
from flask import render_template, request
from .main import main
from ..helpers.outreach_data import get_outreach_records


@main.route("/outreach")
#Display the outreach overview page.
#
#Supports pagination and filtering to show either active
#outreach records only or all outreach records.
#
#Retrieves the requested records through get_outreach_records()
#and passes them to the outreach.html template.
def outreach():

    # Get the requested page number from the URL.
    # Default to page 1 and prevent zero or negative page numbers.
    page = max(1, request.args.get("page", 1, type=int))

    # Maximum number of outreach records displayed per page.
    per_page = 100

    # Calculate how many records the database should skip.
    # Page 1 starts at offset 0, page 2 at 100, page 3 at 200, etc.
    offset = (page - 1) * per_page

    # Read the active-only filter from the URL.
    # Defaults to True, meaning only active records are displayed.
    active_only = request.args.get("active_only", "1") == "1"

    # Retrieve the requested batch of outreach records.
    # Filtering and database retrieval are handled by the helper function.
    outreach_records = get_outreach_records(
        per_page,
        offset,
        active_only=active_only
    )

    # Render the outreach overview template and pass it the data
    # needed to display records, pagination and the active-only filter.
    return render_template(
        "outreach.html",
        outreach_records=outreach_records,
        page=page,
        active_only=active_only
    )
