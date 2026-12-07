from datetime import date

from ..database_manager.db_connection import (
    get_db_connection,
)
from .capacity import (

    AUTOMATED_EMAIL_ACTIONS,

    apply_daily_capacity,

    split_new_and_follow_ups,
)

from .due import (

    get_due_outreach,

    filter_due_actions,
)

from .eligibility import (
    is_eligible_for_contact,
)

# This function retrieves all records 
# that satisfy the conditions for 
# entering the automated outbound process.
def get_eligible_due_outreach(today=None):

    # If the caller doesn't provide a date, 
    # the function uses the current system date.
    if today is None:
        # date.today() returns a Python date object.
        # .isoformat() converts it into a string:
        today = date.today().isoformat()

    # establish a database connection
    conn = get_db_connection()

    # Retrieve due outreach.
    try:
        # A cursor allows us to execute database queries.
        cursor = conn.cursor()

        # Retrieve outreach records whose scheduled
        # action is due on or before the specified date.
        # The cursor and date are passed to get_due_outreach(),
        # which executes the SQL query against the outreach table.
        due_records = get_due_outreach(
            cursor,
            today,
        )

        # Filter the retrieved records to retain only
        # actions belonging to the automated email workflow.
        # AUTOMATED_EMAIL_ACTIONS defines which action types
        # are permitted to enter this automation.
        automated_records = filter_due_actions(
            due_records,
            AUTOMATED_EMAIL_ACTIONS,
        )


        # Apply the contact eligibility rules to the remaining records.
        # is_eligible_for_contact() checks the outreach status
        # against BLOCKED_AUTOMATED_CONTACT_STATUSES.
        # Records with blocked statuses, such as unsubscribed,
        # bounced, customer, or paused, are excluded.
        # Only records that pass this check are returned.
        return [
            record
            for record in automated_records
            if is_eligible_for_contact(record)
        ]

    finally:
        # Close the database connection regardless of whether
        # the query and filtering completed successfully.
        conn.close()


# This function builds the final daily batch of records
# that can be processed by the outbound automation.
def build_daily_batch(
    new_limit=None,
    follow_up_limit=None,
    today=None,
):
    # Retrieve all records that are due, belong to the
    # automated email workflow, and pass the contact eligibility rules.
    eligible_records = get_eligible_due_outreach(today)

    # Divide eligible records into two groups:
    # new_contacts: leads with no previous outbound communication.
    # follow_ups: leads that already have outbound communication history.
    new_contacts, follow_ups = (
        split_new_and_follow_ups(
            eligible_records
        )
    )

    # Return the final batch as a dictionary containing
    # the selected new contacts and follow-ups.
    return apply_daily_capacity(
        new_contacts,
        follow_ups,
        new_limit,
        follow_up_limit,
    )