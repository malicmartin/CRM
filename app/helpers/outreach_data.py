
from ..database_manager.db_connection import get_db_connection


def get_outreach_records(per_page, offset, active_only=True):

    conn = get_db_connection()

    cursor = conn.cursor()


    query = """
        SELECT
            outreach.*,
            leads.id AS lead_id
        FROM outreach
        LEFT JOIN leads
            ON outreach.lead_id = leads.id
    """

    params = []


    if active_only:
        query += " WHERE outreach.status = ?"
        params.append("outreach")


    query += """
        ORDER BY outreach.id DESC
        LIMIT ? OFFSET ?
    """

    params.extend([per_page, offset])

    cursor.execute(query, params)

    outreach_records = cursor.fetchall()

    conn.close()

    return outreach_records
