from datetime import datetime, timezone

def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


def create_outbox_record(
    cursor,
    lead_id,
    outreach_id,
    sequence_step_id,
    communication_type,
    direction,
    recipient,
    subject,
    content,
    text_content,
    message_id=None,
    in_reply_to=None,
):
    now = utc_now()

    cursor.execute(
        """
        INSERT INTO communication_outbox (
            lead_id, outreach_id, sequence_step_id,
            communication_type, direction, recipient,
            subject, content, text_content,
            message_id, in_reply_to,
            status, attempt_count, created_at, updated_at
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?,
            'pending', 0, ?, ?
        )
        """,
        (
            lead_id, outreach_id, sequence_step_id,
            communication_type, direction, recipient,
            subject, content, text_content,
            message_id, in_reply_to,
            now, now,
        ),
    )

    return cursor.lastrowid


def mark_sending(
    cursor,
    outbox_id,
):

    cursor.execute(
        """
        UPDATE communication_outbox
        SET
            status = 'sending',
            attempt_count = attempt_count + 1,
            updated_at = ?
        WHERE id = ?
        """,
        (
            utc_now(),
            outbox_id,
        ),
    )


def mark_accepted(
    cursor,
    outbox_id,
    smtp_code,
    smtp_response,
):

    cursor.execute(
        """
        UPDATE communication_outbox
        SET
            status = 'accepted',
            smtp_code = ?,
            smtp_response = ?,
            sent_at = ?,
            updated_at = ?,
            last_error = NULL
        WHERE id = ?
        """,
        (
            smtp_code,
            smtp_response,
            utc_now(),
            utc_now(),
            outbox_id,
        ),
    )


def mark_unknown(
    cursor,
    outbox_id,
    smtp_code,
    smtp_response,
):

    cursor.execute(
        """
        UPDATE communication_outbox
        SET
            status = 'unknown',
            smtp_code = ?,
            smtp_response = ?,
            updated_at = ?,
            last_error = ?
        WHERE id = ?
        """,
        (
            smtp_code,
            smtp_response,
            utc_now(),
            smtp_response,
            outbox_id,
        ),
    )


def mark_failed(
    cursor,
    outbox_id,
    smtp_code,
    smtp_response,
):

    cursor.execute(
        """
        UPDATE communication_outbox
        SET
            status = 'failed',
            smtp_code = ?,
            smtp_response = ?,
            last_error = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            smtp_code,
            smtp_response,
            smtp_response,
            utc_now(),
            outbox_id,
        ),
    )

def build_reply_subject(original_subject):
    subject = original_subject.strip()

    if subject[:3].lower() == "re:":
        return subject

    return f"Re: {subject}"