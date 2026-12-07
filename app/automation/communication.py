def record_communication(
    cursor,
    outbox_id,
    lead_id,
    communication_type,
    direction,
    subject,
    content,
    source,
    sending_domain=None,
    enrollment_id=None,
):

    cursor.execute(
        """
        INSERT INTO communication_history (
            lead_id,
            outbox_id,
            enrollment_id,
            communication_type,
            direction,
            subject,
            content,
            occurred_at,
            source,
            sending_domain
        )
        VALUES (
            ?,
            ?,
            ?,
            ?,
            ?,
            ?,
            ?,
            CURRENT_TIMESTAMP,
            ?,
            ?
        )
        """,
        (
            lead_id,
            outbox_id,
            enrollment_id,
            communication_type,
            direction,
            subject,
            content,
            source,
            sending_domain,
        ),
    )

    return cursor.lastrowid