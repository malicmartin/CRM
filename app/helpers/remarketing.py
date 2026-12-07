
from ..automation.eligibility import is_eligible_for_remarketing
from .enroll_lead_to_campaign import enroll_lead_to_campaign


def find_leads_for_remarketing(
    cursor,
    language=None,
    area=None,
    service=None,
    website_status=None,
    gbp_status=None,
):
    conditions = []
    parameters = []

    if language is not None:
        conditions.append("l.language = ?")
        parameters.append(language)

    if area is not None:
        conditions.append("l.area = ?")
        parameters.append(area)

    if service is not None:
        conditions.append("l.service = ?")
        parameters.append(service)

    if website_status is not None:
        conditions.append("l.website_status = ?")
        parameters.append(website_status)

    if gbp_status is not None:
        conditions.append("l.gbp_status = ?")
        parameters.append(gbp_status)

    where_clause = ""

    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    cursor.execute(
        f"""
        SELECT
            l.id,
            o.status,
            o.outreach_state
        FROM leads AS l
        INNER JOIN outreach AS o
            ON o.lead_id = l.id
        {where_clause}
        ORDER BY l.id ASC
        """,
        tuple(parameters),
    )

    records = cursor.fetchall()

    eligible_leads = []

    for record in records:
        if is_eligible_for_remarketing(record):
            eligible_leads.append(record["id"])

    return eligible_leads


def remarket_leads(
    cursor,
    assignment,
    language=None,
    area=None,
    service=None,
    website_status=None,
    gbp_status=None,
):

    lead_ids = find_leads_for_remarketing(
        cursor,
        language=language,
        area=area,
        service=service,
        website_status=website_status,
        gbp_status=gbp_status,
    )

    for lead_id in lead_ids:
        enroll_lead_to_campaign(
            cursor,
            lead_id,
            assignment,
        )

    return lead_ids