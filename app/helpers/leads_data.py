from ..database_manager.db_connection import get_db_connection

def get_leads(per_page, offset):
    # Establish a database connection
    conn = get_db_connection()
    # create a cursor to execute SQL statements
    cursor = conn.cursor()
    # Retrieve leads from the database, ordering them
    # by ID from newest to oldest and applying pagination
    # using LIMIT and OFFSET. (All columns are retrieved)
    cursor.execute("""
        SELECT *
        FROM leads
        ORDER BY id DESC
        LIMIT ? OFFSET ?
    """, (per_page, offset))
    # Retrieve all rows returned by the SQL query.
    leads = cursor.fetchall()
    # close the connection
    conn.close()
    # return the information (within leads variable)
    return leads