"""Database queries for additional Today dashboard context.

The main due outreach query retrieves records from the outreach table.

However, dashboard items also need information about:
    - The associated lead.
    - The lead's contact information.
    - The current campaign sequence step.
    - Additional outreach details.

This module retrieves that information by joining the relevant tables.

Results are stored in a dictionary indexed by outreach ID so that
other modules can quickly retrieve the context for each record.
"""

# Maximum number of outreach IDs included in one SQL query.
#
# Dividing large collections into smaller chunks helps avoid
# database parameter limits and excessively large SQL statements.
_CHUNK_SIZE = 500


def fetch_lead_context(cursor, outreach_ids):
    """Retrieve additional lead and outreach information.

    Parameters:
        cursor:
            An active database cursor.

        outreach_ids:
            An iterable containing outreach record IDs.

    Returns:
        A dictionary where:
            Key   = outreach ID
            Value = database row containing lead and outreach context.

    Example:
        {
            101: {
                "outreach_id": 101,
                "display_name": "Example Company",
                "email": "contact@example.com",
                ...
            }
        }

    The function processes IDs in chunks to avoid creating
    excessively large SQL queries.
    """

    # Convert the incoming iterable into a list.
    #
    # This allows us to:
    #   - Calculate its length.
    #   - Access elements by index.
    #   - Split it into chunks.
    #
    # It also allows the function to work with generators and sets.
    ids = list(outreach_ids)

    # This dictionary will store the retrieved database records.
    #
    # Each record will be indexed by its outreach ID.
    context = {}


    # Process the IDs in groups of at most _CHUNK_SIZE.
    #
    # range(0, len(ids), _CHUNK_SIZE) generates starting indexes:
    #
    # Example with 1,200 IDs:
    #   start = 0
    #   start = 500
    #   start = 1000
    for start in range(0, len(ids), _CHUNK_SIZE):

        # Extract the current group of IDs and convert it into a tuple.
        #
        # SQL database drivers commonly accept tuples as the
        # parameter collection for parameterized queries.
        #
        # Example:
        #   (101, 102, 103, ...)
        chunk = tuple(ids[start:start + _CHUNK_SIZE])

        # Generate one SQL placeholder (?) for each ID.
        #
        # Example:
        #   3 IDs -> "?,?,?"
        #
        # The actual ID values are supplied separately to execute().
        placeholders = ",".join("?" for _ in chunk)


        # Execute a parameterized SQL query.
        #
        # The query retrieves outreach information together with
        # related lead and campaign sequence information.
        cursor.execute(
            f"""
            SELECT
                -- Unique identifier of the outreach record.
                o.id AS outreach_id,

                -- Lead information.
                l.display_name,
                l.email,
                l.primary_contact,
                l.language,
                l.area,
                l.service,

                -- Current campaign sequence step information.
                css.step_number,
                css.channel,

                -- Additional outreach information.
                o.status,
                o.outreach_state,
                o.campaign,
                o.sending_domain,
                o.last_contact_date,
                o.notes


            FROM outreach AS o

            -- Retrieve the lead associated with this outreach record.
            LEFT JOIN leads AS l
                ON l.id = o.lead_id

            -- Retrieve the current campaign sequence step.
            LEFT JOIN campaign_sequence_steps AS css
                ON css.id = o.current_sequence_step_id

            -- Only retrieve the outreach records requested by the caller.
            WHERE o.id IN ({placeholders})
            """,

            # Supply the actual ID values separately.
            #
            # This is parameterized SQL, rather than manually inserting
            # ID values into the SQL statement.
            chunk,
        )


        # Retrieve all rows returned by the query.
        #
        # Each row represents one outreach record with its related
        # lead and campaign sequence information.
        for row in cursor.fetchall():

            # Store the row using outreach_id as the dictionary key.
            #
            # This makes later lookups efficient:
            #
            # context[101]
            #
            # instead of repeatedly searching through a list.
            context[row["outreach_id"]] = row


    # Return the complete context dictionary.
    #
    # All retrieved rows from all chunks are combined here.
    return context