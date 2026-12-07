
from datetime import date

# This function accepts two arguments:
# -cursor	Database cursor used to execute the SQL query.

# -today	Reference date used to determine 
# which outreach actions are due.

# the function receives an existing cursor 
# rather than creating its own database connection
# The calling function (get_eligible_due_outreach()) 
# already established the database connection.
#
# Retrieve outreach records with scheduled actions due
# on or before the supplied reference date.
# Records without a next action or scheduled due date
# are excluded. Results are ordered oldest due date first.
def get_due_outreach(cursor, today=None):

    # Default to today's date when no reference date is supplied.
    if today is None:
        today = date.today().isoformat()

    # Retrieve outreach records that have a scheduled action
    # and whose due date has arrived or passed.
    # Sort them from the oldest (most overdue) to the newest.
    cursor.execute(
        """
        SELECT
            id,
            lead_id,
            sending_domain,
            campaign,
            current_sequence_step_id,
            status,
            outreach_state,
            first_contact_date,
            last_contact_date,
            next_action,
            next_action_due,
            notes,
            created_at,
            updated_at
        FROM outreach
        WHERE next_action IS NOT NULL
          AND next_action_due IS NOT NULL
          AND next_action_due <= ?
        ORDER BY next_action_due ASC
        """,
        (today,),
    )
    # Return the retrieved records
    # fetchall() retrieves all rows returned by the SQL query.
    return cursor.fetchall()


# However, not every due action necessarily belongs to the automated email system.
# That's where this function comes in.
#
# It receives:
# -records: The records retrieved from the database.
# -actions: The collection of permitted action types.
def filter_due_actions(records, actions):

    # this list comprehension, iterates over all records 
    # and retains only those whose next_action exists 
    # in the supplied actions collection.
    # INCLUDED:
    # -first_attempt
    # -automated_follow_up
    # -last_follow_up
    return [
        record
        for record in records
        if record["next_action"] in actions
    ]