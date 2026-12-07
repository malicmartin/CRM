_CHUNK_SIZE = 500


def fetch_lead_context(cursor, outreach_ids):

    ids = list(outreach_ids)
    context = {}

    for start in range(0, len(ids), _CHUNK_SIZE):
        chunk = tuple(ids[start:start + _CHUNK_SIZE])
        placeholders = ",".join("?" for _ in chunk)

        cursor.execute(
            f"""
            SELECT
                o.id AS outreach_id,
                l.display_name,
                l.email,
                l.primary_contact,
                l.language,
                l.area,
                l.service,
                css.step_number,
                css.channel,
                o.status,
                o.outreach_state,
                o.campaign,
                o.sending_domain,
                o.last_contact_date,
                o.notes
            FROM outreach AS o
            LEFT JOIN leads AS l
                ON l.id = o.lead_id
            LEFT JOIN campaign_sequence_steps AS css
                ON css.id = o.current_sequence_step_id
            WHERE o.id IN ({placeholders})
            """,
            chunk,
        )

        for row in cursor.fetchall():
            context[row["outreach_id"]] = row

    return context