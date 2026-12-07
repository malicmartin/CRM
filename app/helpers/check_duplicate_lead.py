from ..helpers.website_normalizer import normalize_website


def find_duplicate_lead(cursor, website):
    # Normalize the website first so lookups use a consistent format.
    normalized_website = normalize_website(website)
    # Return early when normalization produces nothing to query.
    if not normalized_website:
        return None

    # Query for the first lead matching the normalized website.
    cursor.execute(  # Runs the SQL query against the database.
        """
        SELECT -- Returns these four columns for matching rows
            id, -- Lead primary key
            registered_name, -- Registered company name
            display_name, -- Display name shown in the UI
            website -- Original website address
        FROM leads -- Searches the leads table
        WHERE website_normalized = ? -- Matches normalized website safely via parameter
        LIMIT 1 -- Stops after the first matching row
        """,
        (normalized_website,),  # Passes normalized_website as a single-item tuple into ?
    )
    # fetches the first matching row from the query
    return cursor.fetchone()