
from ..database_manager.db_connection import get_db_connection
# Map the search field names used by the application
# to their corresponding column names in the leads table.
SEARCH_FIELDS = {
    "lead_id": "id",
    "email": "email",
    "website": "website",
    "registered_name": "registered_name",
    "display_name": "display_name",
    "primary_contact": "primary_contact",
    "facebook_primary_contact": "facebook_primary_contact",
    "facebook_company": "facebook_company",
    "linkedin_primary_contact": "linkedin_primary_contact",
    "linkedin_company": "linkedin_company",
    "registered_activity_code": "registered_activity_code",
    "area": "area",
    "service": "service",
    "website_status": "website_status",
    "gbp_status": "gbp_status",
    "gbp_rating": "gbp_rating",
    "date_added": "date_added",
}

# Search the leads table using the field and value
# supplied by the user.
def search_leads(search_field, search_value):
    # Look up the corresponding database column for the
    # search field supplied by the user.
    column = SEARCH_FIELDS.get(search_field)
    # If the supplied search field isn't in the allowed
    # fields dictionary, return an empty list without
    # executing a database query.
    if column is None:
        return []
    # establish a connection to the database
    conn = get_db_connection()
    # create the cursor to execute SQL statements
    cursor = conn.cursor()
    # Execute the SQL query to search for a lead that
    # matches the supplied search value.
    # The column name is inserted dynamically based on
    # the validated search field.
    # The question mark (?) acts as a placeholder for
    # the search value to prevent SQL injection.
    # Order the results by ID in descending order so
    # that the newest leads appear first.
    cursor.execute(
        f"""
        SELECT *
        FROM leads
        WHERE {column} = ?
        ORDER BY id DESC
        """,
        (search_value,)
    )
    # Retrieve all records returned by the SQL query.
    # The results are stored in the leads variable.
    leads = cursor.fetchall()
    # Close the database connection after retrieving
    # the search results.
    conn.close()
    # Return the list of matching leads to the caller.
    return leads