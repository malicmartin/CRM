
from flask import render_template, request
# Import the main Blueprint used to register
# the routes defined in this file.
from .main import main
# Import helper functions for retrieving and
# searching leads in the database.
from ..helpers.leads_data import get_leads
from ..helpers.search_leads import search_leads

# a Flask route decorator, which tells Flask to
# trigger the leads function when a user visits
# the /leads URL
@main.route("/leads")
def leads():
    # Retrieve the requested page number from the URL.
    # Default to page 1 if no page parameter is provided,
    # and convert the value to an integer.
    page = request.args.get(
        "page",
        1,
        type=int
    )
    # set the number of leads per page
    per_page = 100
    # the offset tells the database how many pages
    # to skip before retrieving the next batch
    # we use it, because the page number starts at 1
    # but the database starts at 0
    offset = (page - 1) * per_page
    # Retrieve the leads for the requested page.
    # Pass the number of records to retrieve and the
    # calculated offset to the get_leads helper function.
    leads = get_leads(
        per_page,
        offset
    )
    # Render the leads.html template and pass the
    # retrieved leads and current page number to it.
    # These values can then be accessed and displayed
    # within the HTML template.
    return render_template(
        "leads.html",
        leads=leads,
        page=page
    )
# Register a route that allows users to search for
# leads using a specific field and search value.
# The search parameters are supplied through the URL.
@main.route("/leads/search")
def search():
    # Retrieve the search field selected by the user
    # from the URL query parameters.
    search_field = request.args.get("search_field")
    # Retrieve the value entered by the user that
    # will be used to search for matching leads.
    search_value = request.args.get("search_value")
    # Check whether both search parameters have been
    # provided by the user.
    # If either value is missing or empty, render the
    # search results template with an empty list.
    # Pass the search parameters to the template so
    # their values can still be displayed if needed.
    if not search_field or not search_value:
        return render_template(
            "search-results.html",
            leads=[],
            search_field=search_field,
            search_value=search_value
        )
    # Call the search_leads helper function to retrieve
    # leads that match the selected search field and
    # the value entered by the user.
    leads = search_leads(
        search_field,
        search_value
    )
    # Render the search-results.html template.
    # Pass the matching leads and the search parameters
    # to the template so the results and search criteria
    # can be displayed to the user.
    return render_template(
        "search-results.html",
        leads=leads,
        search_field=search_field,
        search_value=search_value
    )