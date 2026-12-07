from .constants import (
    EDITABLE_FIELDS,
    STATUS_CANCELLED,
    STATUS_COMPLETED,
    STATUS_PENDING,
)
_TASK_SELECT = """
    SELECT
        t.id, t.outreach_id, t.lead_id, t.task_type, t.due_at,
        t.subject, t.message, t.status, t.completed_at,
        t.communication_id, t.created_at, t.updated_at,
        t.source, t.sequence_step_id,
        l.display_name AS lead_display_name,
        css.action AS step_action,
        css.step_number,
        css.channel
    FROM human_tasks AS t
    LEFT JOIN leads AS l ON l.id = t.lead_id
    LEFT JOIN campaign_sequence_steps AS css ON css.id = t.sequence_step_id
"""
def get_outreach_for_task(cursor, outreach_id):
    cursor.execute(
        "SELECT id, lead_id, status, current_sequence_step_id "
        "FROM outreach WHERE id = ?",
        (outreach_id,),
    )
    return cursor.fetchone()
def get_step(cursor, step_id):
    cursor.execute(
        "SELECT id, campaign_sequence_id, step_number "
        "FROM campaign_sequence_steps WHERE id = ?",
        (step_id,),
    )
    return cursor.fetchone()
def insert_sequence_task(cursor, outreach_id, lead_id, step_id,
                         task_type, due_at, subject):
    cursor.execute(
        """
        INSERT INTO human_tasks (
            outreach_id, lead_id, task_type, due_at, subject,
            status, source, sequence_step_id, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, 'pending', 'sequence', ?,
                CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """,
        (outreach_id, lead_id, task_type, due_at, subject, step_id),
    )
    return cursor.lastrowid
def insert_task(cursor, outreach_id, lead_id, task_type, due_at,
                subject, message):
    cursor.execute(
        """
        INSERT INTO human_tasks (
            outreach_id,
            lead_id,
            task_type,
            due_at,
            subject,
            message,
            status,
            created_at,
            updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """,
        (
            outreach_id,
            lead_id,
            task_type,
            due_at,
            subject,
            message,
            STATUS_PENDING,
        ),
    )
    return cursor.lastrowid
def get_task(cursor, task_id):
    cursor.execute(
        _TASK_SELECT + " WHERE t.id = ?",
        (task_id,),
    )
    return cursor.fetchone()
def list_tasks(cursor, filters, now):
    conditions = []
    params = []
    if filters["status"] is not None:
        conditions.append("t.status = ?")
        params.append(filters["status"])
    if filters["outreach_id"] is not None:
        conditions.append("t.outreach_id = ?")
        params.append(filters["outreach_id"])
    if filters["lead_id"] is not None:
        conditions.append("t.lead_id = ?")
        params.append(filters["lead_id"])
    if filters["due_on_or_before"] is not None:
        conditions.append("t.due_at <= ?")
        params.append(filters["due_on_or_before"])
    if filters["overdue"]:
        conditions.append("t.due_at < ?")
        params.append(now)
    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    cursor.execute(
        _TASK_SELECT
        + where
        + " ORDER BY t.due_at ASC, t.id ASC LIMIT ? OFFSET ?",
        (*params, filters["limit"], filters["offset"]),
    )
    return cursor.fetchall()
def update_task_fields(cursor, task_id, fields):
    columns = [name for name in EDITABLE_FIELDS if name in fields]
    if not columns:
        return
    assignments = ", ".join(f"{name} = ?" for name in columns)
    cursor.execute(
        f"""
        UPDATE human_tasks
        SET {assignments},
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (*[fields[name] for name in columns], task_id),
    )
def mark_completed(cursor, task_id, communication_id):
    cursor.execute(
        """
        UPDATE human_tasks
        SET status = ?,
            completed_at = CURRENT_TIMESTAMP,
            communication_id = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (STATUS_COMPLETED, communication_id, task_id),
    )
def mark_cancelled(cursor, task_id):
    cursor.execute(
        """
        UPDATE human_tasks
        SET status = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (STATUS_CANCELLED, task_id),
    )
def delete_task(cursor, task_id):
    cursor.execute(
        "DELETE FROM human_tasks WHERE id = ?",
        (task_id,),
    )
def cancel_pending_for_outreach(cursor, outreach_id):
    cursor.execute(
        """
        UPDATE human_tasks
        SET status = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE outreach_id = ?
          AND status = ?
        """,
        (STATUS_CANCELLED, outreach_id, STATUS_PENDING),
    )
    return cursor.rowcount
def touch_contact_dates(cursor, outreach_id, contact_date):
    cursor.execute(
        """
        UPDATE outreach
        SET last_contact_date = ?,
            first_contact_date = CASE
                WHEN first_contact_date IS NULL
                  OR TRIM(first_contact_date) = ''
                THEN ?
                ELSE first_contact_date
            END,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (contact_date, contact_date, outreach_id),
    )