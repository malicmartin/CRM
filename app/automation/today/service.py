"""Service layer for the Today dashboard.

This module coordinates the work required to build the Today dashboard.

Its responsibilities are:
    - Resolve the date used for the dashboard.
    - Open a database connection.
    - Retrieve outreach records that are due.
    - Pass the retrieved records to the appropriate dashboard builder.
    - Close the database connection when processing is finished.

The detailed business logic is implemented in:
    - automation_view.py
    - tasks_view.py

This keeps database coordination separate from data processing.
"""

# date is used to determine the current date when no date is supplied.
from datetime import date

# partial allows us to create a function with some arguments
# already supplied.
from functools import partial

# Database connection factory.
# This function creates a connection to the application's database.
from ...database_manager.db_connection import get_db_connection

# Retrieves outreach records whose next action is due.
from ..due import get_due_outreach

# Functions responsible for building the two dashboard sections.
from .automation_view import build_today_automation
from .tasks_view import build_today_tasks


def _resolve_today(today):
    """Determine which date should be used by the dashboard.

    Parameters:
        today:
            An optional date string, normally in YYYY-MM-DD format.

    Returns:
        The supplied date if it exists.
        Otherwise, today's date in ISO format.

    This function ensures that the rest of the service layer
    always works with an explicit date string.
    """

    # If the caller did not supply a date, use the current system date.
    if today is None:
        return date.today().isoformat()
    # Otherwise, use the date supplied by the caller.
    return today


def _with_due_records(today, build):
    """Shared database workflow for building Today dashboard data.

    Parameters:
        today:
            The date used to determine which outreach records are due.

        build:
            A function responsible for building a particular
            dashboard result.

            It receives three arguments:
                cursor: database cursor
                due_records: outreach records due on or before today
                today: resolved date string

    Returns:
        The result produced by the supplied build function.

    This helper centralizes database connection handling and ensures
    that the connection is closed even if an exception occurs.
    """

    # Resolve the requested date before querying the database.
    #
    # After this step, today is always an explicit date string.
    today = _resolve_today(today)

    # Open a database connection.
    conn = get_db_connection()

    try:
        # Create a cursor.
        #
        # A cursor is used to execute SQL statements and retrieve
        # the results from the database.
        cursor = conn.cursor()


        # Retrieve outreach records that have:
        #   - A defined next action.
        #   - A defined due date.
        #   - A due date on or before the selected date.
        due_records = get_due_outreach(
            cursor,
            today,
        )

        # Pass the database cursor, retrieved outreach records,
        # and resolved date to the requested dashboard builder.
        #
        # The build function determines how the records are processed.
        return build(cursor, due_records, today)

    finally:
        # Always close the database connection.
        #
        # The finally block executes whether the processing succeeds
        # or raises an exception.
        #
        # This prevents database connections from remaining open
        # unnecessarily.
        conn.close()


def get_today_automation(today=None):
    """Build and return the automated outreach section.

    Parameters:
        today:
            Optional date in YYYY-MM-DD format.

    Returns:
        The automated outreach dashboard data, including:
            - New contacts
            - Follow-ups
            - Deferred records
            - Problems
            - Capacity information
            - Summary counts

    This function delegates the actual processing to
    build_today_automation().
    """

    # _with_due_records handles the database workflow.
    #
    # build_today_automation is passed as the function responsible
    # for processing the retrieved outreach records.
    return _with_due_records(today, build_today_automation)


def get_today_tasks(today=None, contact_page=1, investigation_page=1):
    """Build and return the manual task section.

    Parameters:
        today:
            Optional date used for the dashboard.

        contact_page:
            Requested page of contact tasks.

        investigation_page:
            Requested page of investigation tasks.

    Returns:
        Manual task dashboard data, including:
            - Contact tasks
            - Investigation tasks
            - Pagination information
            - Task counts.

    The pagination arguments are passed to build_today_tasks()
    using functools.partial().

    partial() creates a new function with some arguments already
    supplied. The remaining arguments (cursor, due_records and today)
    are provided later by _with_due_records().
    """

    # Execute the shared database workflow.
    #
    # partial() configures build_today_tasks() with the requested
    # pagination settings.
    #
    # _with_due_records() subsequently supplies:
    #   - cursor
    #   - due_records
    #   - today
    return _with_due_records(
        today,
        partial(
            build_today_tasks,
            contact_page=contact_page,
            investigation_page=investigation_page,
        ),
    )


def get_today(today=None, contact_page=1, investigation_page=1):
    """Build the complete Today dashboard.

    Parameters:
        today:
            Optional date used for the dashboard.

        contact_page:
            Requested page of contact tasks.

        investigation_page:
            Requested page of investigation tasks.

    Returns:
        A dictionary containing:
            - Dashboard date
            - Automated outreach information
            - Manual task information

    Both sections use the same database cursor and due outreach records.
    """

    # Define a local function that builds the complete dashboard.
    #
    # _with_due_records() will call this function with three arguments:
    #   cursor: active database cursor
    #   due_records: outreach records due on or before today
    #   today: resolved dashboard date
    def build(cursor, due_records, today):

        # Combine automation and manual task information
        # into one dashboard response.
        return {
            # Date used to generate the dashboard.
            "date": today,

            # Build the automated outreach section.
            "automation": build_today_automation(cursor, due_records, today),

            # Build the manual task section.
            #
            # Contact and investigation tasks have independent
            # pagination settings.
            "tasks": build_today_tasks(
                cursor,
                due_records,
                today,
                contact_page=contact_page,
                investigation_page=investigation_page,
            ),
        }

    # Execute the local build function using the shared database workflow.
    return _with_due_records(today, build)