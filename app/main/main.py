import sqlite3
from datetime import date
from flask import Blueprint, current_app, render_template, request

from ..automation.today import get_today
from ..automation.today.pagination import parse_page
from ..helpers.dashboard_stats import get_table_count

# Creates a Blueprint named "main"
main = Blueprint("main", __name__)

# When someone visits the root URL
# of main Blueprint, dashboard()
# function gets executed
# http://localhost:8080/
# is the root URL
@main.route("/") # decorator
def dashboard():
    # a connection to the crm.db is established,
    # if crm.db does not exist yet, it is made
    conn = sqlite3.connect("crm.db")
    cursor = conn.cursor() # conn represents the connection between
    # Python and the crm.db database.
    # cursor is the object used to execute SQL
    # statements through that connection and
    # retrieve their results.

    # Calls get_table_count() from helpers/dashboard_stats.py
    # and passes two arguments: cursor and the table name "leads".
    # The function returns the row count as an integer,
    # which gets assigned to leads_count.
    leads_count = get_table_count(cursor, "leads")
    # the same applies to outreach_count, the difference
    # being, we do this for the outreach table
    outreach_count = get_table_count(cursor, "outreach")
    # the connection to crm.db is closed
    conn.close()
    # if there is a value associated with the key "date"
    # in the URL as a parameter, raw_date is assigned with it
    # it is a string obtained from the browser, request.args is
    # Flask's dictionary-like collection of URL query parameters
    raw_date = request.args.get("date")
    try: # Try to validate and normalize raw_date.
    # date.fromisoformat() converts the ISO-formatted
    # string into a Python date object.
    # .isoformat() converts it back into a standardized
    # string. If raw_date is empty or None, selected_date
    # is assigned None instead.
        selected_date = (
            date.fromisoformat(raw_date).isoformat() if raw_date else None
        )
        # if a ValueError is raised, we assign selected_date with None
    except ValueError:
        selected_date = None
    # Retrieve the pagination parameters from the URL.
    # Contacts and investigations have independent pagination,
    # allowing each section to display a different page.
    # parse_page is imported from automation/today/pagination.py
    contact_page = parse_page(request.args.get("contact_page"))
    investigation_page = parse_page(request.args.get("investigation_page"))

    try: # Call the imported get_today() function.
    # Pass the selected date, contact page number,
    # and investigation page number as arguments.
    # Store the returned activity data in the variable today.
        today = get_today(
            selected_date,
            contact_page=contact_page,
            investigation_page=investigation_page,
        )
    # if anything goes wrong, we catch the exception
    except Exception:
        current_app.logger.exception("Failed to load today's activity")
        today = None # today is assigned with None
    # we return the dashboard.html template, insert these Python
    # variables in it and return the resulting HTML to the browser
    return render_template(
        "dashboard.html",
        leads_count=leads_count,
        outreach_count=outreach_count,
        today=today,
        selected_date=selected_date,
    )