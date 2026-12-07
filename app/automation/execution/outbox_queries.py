_OUTBOX_COLUMNS = """
    id,
    lead_id,
    outreach_id,
    sequence_step_id,
    communication_type,
    direction,
    recipient,
    subject,
    content,
    text_content,
    status,
    attempt_count,
    smtp_code,
    smtp_response,
    last_error,
    message_id,
    in_reply_to,
    created_at,
    updated_at,
    sent_at
"""

THREAD_ROOT_STATUSES = ("accepted", "unknown")



def _fetch_one(cursor, where, params):

    cursor.execute(
        f"SELECT {_OUTBOX_COLUMNS} "
        f"FROM communication_outbox "
        f"WHERE {where}",
        params,
    )

    return cursor.fetchone()

def get_outbox_by_step(
    cursor,
    outreach_id,
    sequence_step_id,
):  

    return _fetch_one(
        cursor,
        "outreach_id = ? AND sequence_step_id = ?",
        (
            outreach_id,
            sequence_step_id,
        ),
    )


def get_outbox_by_id(
    cursor,
    outbox_id,
):  

    return _fetch_one(
        cursor,
        "id = ?",
        (
            outbox_id,
        ),
    )


def require_outbox(
    cursor,
    outbox_id,
):


    outbox = get_outbox_by_id(
        cursor=cursor,
        outbox_id=outbox_id,
    )

    if outbox is None:
        raise ValueError(
            f"Communication outbox {outbox_id} "
            "could not be found."
        )

    return outbox

def get_thread_root(cursor, outreach_id):

    cursor.execute(
        f"""
        SELECT o.id, o.subject, o.message_id
        FROM communication_outbox AS o
        INNER JOIN campaign_sequence_steps AS s
            ON s.id = o.sequence_step_id
        WHERE o.outreach_id = ?
          AND s.step_number = 1
          AND o.communication_type = 'email'
          AND o.message_id IS NOT NULL
          AND o.status IN ({",".join("?" * len(THREAD_ROOT_STATUSES))})
        LIMIT 1
        """,
        (outreach_id, *THREAD_ROOT_STATUSES),
    )
    return cursor.fetchone()