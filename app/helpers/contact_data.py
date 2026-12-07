
from ..database_manager.db_connection import get_db_connection


def get_contact(contact_id):
    # establish a database connection
    conn = get_db_connection()
    # create a cursor to execute SQL statements
    cursor = conn.cursor()
    # select all columns from the leads table
    # associated with a contact (through id)
    cursor.execute(
        """
        SELECT *
        FROM leads
        WHERE id = ?
        """,
        (contact_id,)
    )

    # retrieve the matching row and store it in contact
    contact = cursor.fetchone()
    # close the connection
    conn.close()
    # return the row (contact)
    return contact

# get_contact_outreach is very similar
# to the get_contact function, with the
# main difference being, we retrieve
# information from outreach
def get_contact_outreach(lead_id):

    # Establish a connection to the database.
    conn = get_db_connection()
    # Create a cursor to execute SQL queries.
    cursor = conn.cursor()
    # Retrieve the outreach record associated 
    # with the supplied lead ID.
    cursor.execute(
        """
        SELECT *
        FROM outreach
        WHERE lead_id = ?
        """,
        (lead_id,)
    )
    # Fetch the matching record, or return None if no record exists.
    outreach = cursor.fetchone()
    # Close the database connection.
    conn.close()
    # Return the retrieved outreach record.
    return outreach
