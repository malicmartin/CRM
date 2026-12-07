"""
Retrieve the outreach record associated with a specific lead.

Args:
    cursor: Database cursor used to execute the SQL query.
    lead_id: ID of the lead whose outreach record is required.

Returns:
    One outreach database row, or None if no record exists.
"""
def get_outreach(cursor, lead_id):

    # Retrieve the outreach information for the specified lead.
    # Using a parameterised query keeps the lead_id separate from
    # the SQL statement and protects against SQL injection.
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
            updated_at,
            unsubscribe_token
        FROM outreach
        WHERE lead_id = ?
        """,
        (lead_id,),
    )
    # Return the matching row, or None if no matching record exists.
    return cursor.fetchone()



"""
Retrieve the lead record associated with a specific lead ID.

Args:
    cursor: Database cursor used to execute the SQL query.
    lead_id: Unique ID of the lead to retrieve.

Returns:
    One lead database row, or None if no record exists.
"""
def get_lead(cursor, lead_id):

    # Retrieve the core lead information from the leads table.
    # This contains the contact and business information associated
    # with the outreach record.
    cursor.execute(
        """
        SELECT
            id,
            email,
            display_name,
            primary_contact,
            language,
            area,
            service,
            website_status,
            gbp_status
        FROM leads
        WHERE id = ?
        """,
        (lead_id,),
    )
    # Return the matching lead row, or None if it doesn't exist.
    return cursor.fetchone()


def get_outreach_and_lead(cursor, lead_id):
    """
    Retrieve both the outreach record and its associated lead record.

    Ensures both records exist before returning them.

    Args:
        cursor: Database cursor used to execute the SQL queries.
        lead_id: ID shared by the outreach and lead records.

    Returns:
        Tuple containing (outreach, lead).

    Raises:
        ValueError: If either the outreach record or lead record
                    cannot be found.
    """

    # First retrieve the outreach record for this lead.
    outreach = get_outreach(cursor, lead_id)

    # Stop if the lead does not have a corresponding outreach record.
    if outreach is None:
        raise ValueError(
            f"No outreach record found for lead {lead_id}."
        )


    # Retrieve the underlying lead information.
    lead = get_lead(cursor, lead_id)

    # Stop if the corresponding lead record cannot be found.
    if lead is None:
        raise ValueError(
            f"No lead record found for lead {lead_id}."
        )

    # Return both records together so the calling function
    # can work with outreach information and lead information.
    return outreach, lead