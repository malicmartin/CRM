"""
Serializers for Today dashboard items.

A serializer converts internal application/database records
into dictionaries with a predictable structure.

These dictionaries are later converted into JSON by Flask's jsonify().

This module supports two types of dashboard items:
    - Automated outreach items.
    - Manual task items.
"""


def _get(row, key):
    """
    Safely retrieve a value from a database row.

    Parameters:
        row:
            A database row, usually returned by fetch_lead_context().

        key:
            The name of the column to retrieve.

    Returns:
        The value associated with the requested key.

        Returns None if the entire row is None.

    This helper is useful because some outreach records might not
    have associated lead or campaign sequence information.
    """


    # If no context row exists, there is no additional information
    # available for this item.
    #
    # Return None instead of trying to access a missing row.
    if row is None:
        return None

    # Retrieve the requested column from the database row.
    return row[key]


def to_item(record, context_row, today):
    """
    Convert an automated outreach record into a dashboard item.

    Parameters:
        record:
            The main outreach record retrieved by get_due_outreach().

        context_row:
            Additional lead and sequence information retrieved
            by fetch_lead_context().

        today:
            The date used to generate the dashboard.

    Returns:
        A dictionary representing one automated outreach item.

    The main outreach data comes from record.
    Additional lead and sequence information comes from context_row.
    """

    # Extract the next action due date from the outreach record.
    due_date = record["next_action_due"]

    # Build a structured representation of the outreach record.
    return {

        # Identifies the origin/type of this dashboard item.
        "source": "outreach",

        # Unique identifier of the outreach record.
        "outreach_id": record["id"],

        # Identifier of the associated lead.
        "lead_id": record["lead_id"],

        # Group related lead information into a nested dictionary.
        #
        # These values come from the additional context query.
        "lead": {
            "display_name": _get(context_row, "display_name"),
            "email": _get(context_row, "email"),
            "primary_contact": _get(context_row, "primary_contact"),
            "language": _get(context_row, "language"),
            "area": _get(context_row, "area"),
            "service": _get(context_row, "service"),
        },

        # Outreach and campaign information.
        "campaign": record["campaign"],
        "sending_domain": record["sending_domain"],
        "status": record["status"],

        # The action the automation system is expected to perform.
        "outreach_state": record["outreach_state"],
        "action": record["next_action"],

        # Additional information about the current campaign step.
        "channel": _get(context_row, "channel"),
        "step_number": _get(context_row, "step_number"),

        # Due date of the next outreach action.
        "due_date": due_date,

        # True when the due date is earlier than the selected dashboard date.
        #
        # An action due today is not considered overdue.
        "is_overdue": due_date < today,

        # Date of the most recent contact with this lead.
        "last_contact_date": record["last_contact_date"],

        # Additional notes associated with the outreach record.
        "notes": record["notes"],
    }


def to_manual_task_item(task, context_row, today):
    """
    Convert a manual task record into a dashboard item.

    Parameters:
        task:
            The manual task record returned by manual_tasks.list_tasks().

        context_row:
            Additional lead and outreach information retrieved
            by fetch_lead_context().

        today:
            The date used to generate the dashboard.

    Returns:
        A dictionary representing one manual task.

    The structure is intentionally similar to to_item() so that
    the frontend can work with both types of dashboard items.
    """

    # Retrieve the complete due date/time value.
    #
    # Example:
    #   "2026-12-08 14:30"
    due_at = task["due_at"]

    # Separate the date and time components.
    #
    # partition(" ") splits the string at the first space.
    #
    # Example:
    #   due_date = "2026-12-08"
    #   due_time = "14:30"
    #
    # If there is no space, due_time will be an empty string.
    due_date, _, due_time = due_at.partition(" ")

    # Build the manual task dashboard item.
    return {

        # Identifies this item as a manual task.
        "source": "manual_task",

        # Unique identifier of the manual task.
        "task_id": task["id"],

        # Category/type of manual task.
        #
        # This is used later to distinguish contact tasks
        # from investigation tasks.
        "task_type": task["task_type"],

        # Task title and description.
        "subject": task["subject"],
        "message": task["message"],

        # Original due date/time value.
        "due_at": due_at,

        # Separate time component.
        #
        # The "or None" expression converts an empty string to None.
        "due_time": due_time or None,

        # Related outreach and lead identifiers.
        "outreach_id": task["outreach_id"],
        "lead_id": task["lead_id"],

        # Lead information is retrieved from the context query.
        "lead": {
            "display_name": _get(context_row, "display_name"),
            "email": _get(context_row, "email"),
            "primary_contact": _get(context_row, "primary_contact"),
            "language": _get(context_row, "language"),
            "area": _get(context_row, "area"),
            "service": _get(context_row, "service"),
        },

        # Outreach information.
        #
        # These values come from context_row rather than the task itself.
        # This is necessary because manual task records do not necessarily
        # contain all the outreach and lead fields.
        "campaign": _get(context_row, "campaign"),
        "sending_domain": _get(context_row, "sending_domain"),
        "status": _get(context_row, "status"),
        "outreach_state": _get(context_row, "outreach_state"),

        # A manual task is not an automated campaign action.
        "action": "manual_task",

        # Manual tasks do not have a campaign sequence step.
        # These fields are explicitly set to None.
        "channel": None,
        "step_number": None,

        # The extracted date portion of due_at.
        "due_date": due_date,

        # A task is overdue if its due date is earlier than today.
        #
        # A task due today is not considered overdue.
        "is_overdue": due_date < today,

        # Additional outreach information.
        "last_contact_date": _get(context_row, "last_contact_date"),
        "notes": _get(context_row, "notes"),
    }