from ..database_manager.db_connection import get_db_connection
from .campaign_enrollments import get_enrollment_history

# the function accepts lead_id as its argument
def get_communication_history(lead_id):
    # establish a connection
    conn = get_db_connection()
    # create a cursor to execute SQL statements
    cursor = conn.cursor()
    # Retrieve all communication-history records belonging to this lead,
    # ordered from newest to oldest. The LEFT JOINs also retrieve the
    # associated campaign name when a campaign enrollment exists.
    cursor.execute("""
        SELECT
            ch.id,
            ch.lead_id,
            ch.communication_type,
            ch.direction,
            ch.subject,
            ch.content,
            ch.occurred_at,
            ch.source,
            ch.sending_domain,
            ch.enrollment_id,
            c.name AS campaign_name
        FROM communication_history AS ch
        LEFT JOIN campaign_enrollments AS ce
            ON ce.id = ch.enrollment_id
        LEFT JOIN campaigns AS c
            ON c.id = ce.campaign_id
        WHERE ch.lead_id = ?
        ORDER BY ch.occurred_at DESC
    """, (lead_id,))

    # store all retrieved rows in history variable
    history = cursor.fetchall()
    # close the connection
    conn.close()
    # return all retrieved rows (history)
    return history

# this function creates communication history record
# for a contact, it accepts lead_id and form_data
# as its 2 arguments
def create_communication_history(lead_id, form_data):
    # establish a connection
    conn = get_db_connection()
    # create a cursor to execute SQL statements
    cursor = conn.cursor()
    # Insert a new communication-history record, using the contact ID
    # and values submitted through the communication-history form.
    cursor.execute("""
        INSERT INTO communication_history (
            lead_id,
            communication_type,
            direction,
            subject,
            content,
            occurred_at,
            source
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        lead_id,
        form_data.get("communication_type"),
        form_data.get("direction"),
        form_data.get("subject"),
        form_data.get("content"),
        form_data.get("occurred_at"),
        form_data.get("source")
    ))
    # Commit the transaction to save the new record in the database.
    conn.commit()
    # close the connection
    conn.close()

# this function performs an update of an
# existing communication_history_record
def update_communication_history(
    communication_id,
    lead_id,
    form_data
):
    # establish a connection
    conn = get_db_connection()
    # create a cursor to execute SQL statements
    cursor = conn.cursor()
    # Update the specified communication-history record with the
    # values submitted through the form. Both the communication ID
    # and lead ID must match, ensuring the record belongs to this lead.
    cursor.execute("""
        UPDATE communication_history
        SET
            communication_type = ?,
            direction = ?,
            subject = ?,
            content = ?,
            occurred_at = ?,
            source = ?
        WHERE
            id = ?
            AND lead_id = ?
    """, (
        form_data.get("communication_type"),
        form_data.get("direction"),
        form_data.get("subject"),
        form_data.get("content"),
        form_data.get("occurred_at"),
        form_data.get("source"),
        communication_id,
        lead_id
    ))
    # Commit the transaction to save the updated record.
    conn.commit()
    # Close the database connection.
    conn.close()

def get_enrollment_summary(lead_id):
    # establish the connection
    conn = get_db_connection()
    # try (the block may raise an exception)
    try:
        # calling get_enrollment_history and pass
        # two arguments to the function (cursor and lead_id)
        # the results: id, campaign, sequence version, enrolled_at
        # ended_at and end_reason are stored within enrollments
        enrollments = get_enrollment_history(
            conn.cursor(),
            lead_id,
        )
    # regardless of outcome, close the connection
    finally:
        conn.close()

    # create campaigns (empty dictionary)
    campaigns = {}
    # loop over each row (sqlite3.Row)
    for enrollment in enrollments:
        # look up this campaign's name
        # (enrollment["campaign"]) in
        # campaigns, setdefault is a
        # dictionary method that checks
        # whether a key already exists
        entry = campaigns.setdefault(
            # if its not there yet, add a
            # new dictionary with "name"
            # set to the campaign name
            # times: 0 and active: False,
            # if it is already there
            # hand the dictionary to entry
            # so it can get its status / counts
            # updated
            enrollment["campaign"],
            {
                "name": enrollment["campaign"],
                "times": 0,
                "active": False,
            },
        )
        # Increment the number of enrollment records 
        # associated with this campaign.
        entry["times"] += 1
        # Mark the campaign as active if this enrollment has no end date.
        # Once marked active, the campaign remains active in the summary.
        if enrollment["ended_at"] is None:
            entry["active"] = True
    # return the summary as a dictionary with two keys
    # total counts how many enrollment records were retrieved (it is an int)
    # campaigns is a dictionary where the keys are campaign names and their
    # values are their summary dictionaries
    return {
        "total": len(enrollments),
        "campaigns": list(campaigns.values()),
    }