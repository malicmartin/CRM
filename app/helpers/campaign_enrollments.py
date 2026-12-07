from datetime import datetime

# _now helper function has an annotation that hints
# to us, its result is a string
def _now() -> str:
    # call .now method of the datetime class, it
    # returns a datetime object representing a current
    # local date and time, with details including seconds
    # but no further (microseconds...)
    # isoformat() converts the datetime object 
    # into an ISO-formatted string.
    return datetime.now().isoformat(timespec="seconds")

# This function accepts three arguments, its annotation hints at the function
# being a database operation, that is not going to return a value
def close_open_enrollment(cursor, outreach_id: int, reason: str) -> None:
    # Execute the SQL UPDATE statement, we are updating
    # campaign_enrollments table, not the outreach table
    # this function handles the changing of the status
    # of an enrollment record in the enrollment history

    # Close any open enrollment records associated with this outreach record
    # by setting their end timestamp and recording the reason for closure.
    cursor.execute(
        """
        UPDATE campaign_enrollments
        SET ended_at = ?, end_reason = ?
        WHERE outreach_id = ?
          AND ended_at IS NULL
        """,
        # Supply the values for the three SQL placeholders:
        # current timestamp, closing reason and outreach ID.
        (_now(), reason, outreach_id),
    )

# Create a new campaign enrollment record for the specified outreach.
# Store the outreach ID, campaign ID, sequence version and enrollment
# timestamp in the campaign_enrollments table.
def open_enrollment(cursor, outreach_id: int, campaign_id: int,
                    sequence_version: int) -> int:
    cursor.execute(
        """
        INSERT INTO campaign_enrollments (
            outreach_id, campaign_id, sequence_version, enrolled_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (outreach_id, campaign_id, sequence_version, _now()),
    )
    # Return the ID automatically generated for the new enrollment record.
    return cursor.lastrowid

"""
get_open_enrollment_id accepts a database cursor and an outreach ID.
Its return annotation, int | None, tells us that it can
return an integer (the enrollment ID) or None if no open
enrollment exists for the supplied outreach ID.

One detail worth remembering: this function creates the enrollment 
record, but it doesn't itself update the outreach record. That is 
handled by enroll_lead_to_campaign()
"""
def get_open_enrollment_id(cursor, outreach_id: int) -> int | None:
    # Look for an enrollment belonging to this outreach record
    # that has not yet been closed (ended_at IS NULL).
    cursor.execute(
        """
        SELECT id FROM campaign_enrollments
        WHERE outreach_id = ? AND ended_at IS NULL
        """,
        (outreach_id,),
    )
    # store the matching row in the row variable
    row = cursor.fetchone()
    # If a row exists, return its enrollment ID.
    # Otherwise, return None.
    return row["id"] if row else None

# Get a lead's campaign enrollment history, newest first.
def get_enrollment_history(cursor, lead_id: int):
    # Join enrollments with outreach (for lead_id) and campaigns (for campaign name),
    # then filter to one lead and sort newest enrollments to the top.
    cursor.execute(
        """
        SELECT
            e.id,
            c.name AS campaign,
            e.sequence_version,
            e.enrolled_at,
            e.ended_at,
            e.end_reason
        FROM campaign_enrollments AS e
        INNER JOIN outreach AS o ON o.id = e.outreach_id
        INNER JOIN campaigns AS c ON c.id = e.campaign_id
        WHERE o.lead_id = ?
        ORDER BY e.enrolled_at DESC, e.id DESC
        """,
        # Supply the lead ID for the SQL placeholder.
        (lead_id,),
    )
    # Return all matching enrollment records.
    return cursor.fetchall()

# get_enrollment_counts calculates statistics for a
# particular lead, it tells us how many times a lead
# has been enrolled in a campaign and what the most
# recent enrollment date for the campaign was
def get_enrollment_counts(cursor, lead_id: int):

    cursor.execute(
        """
        SELECT
            c.name AS campaign,
            COUNT(*) AS times_enrolled,
            MAX(e.enrolled_at) AS last_enrolled_at
        FROM campaign_enrollments AS e
        INNER JOIN outreach AS o ON o.id = e.outreach_id
        INNER JOIN campaigns AS c ON c.id = e.campaign_id
        WHERE o.lead_id = ?
        GROUP BY c.id
        ORDER BY last_enrolled_at DESC
        """,
        # Supply the lead ID for the SQL placeholder.
        (lead_id,),
    )
    # Return the campaign enrollment statistics.
    return cursor.fetchall()