
from .communication import record_communication
from .due import filter_due_actions, get_due_outreach
from .outreach_data import get_outreach_and_lead
from .outreach_state import advance_after_success
from .sequence import get_sequence_step_by_id

HUMAN_ACTIONS = {
    "automated_phone_call",
    "manual_email",
    "manual_call",
    "human_investigation",
}

SEQUENCE_BACKED_HUMAN_ACTIONS = {
    "automated_phone_call",
}


def get_due_human_tasks(cursor, today=None):

    due_records = get_due_outreach(
        cursor,
        today,
    )

    return filter_due_actions(
        due_records,
        HUMAN_ACTIONS,
    )


def get_human_task(cursor, outreach_id):

    cursor.execute(
        """
        SELECT
            id,
            lead_id,
            campaign,
            current_sequence_step_id,
            status,
            outreach_state,
            first_contact_date,
            last_contact_date,
            next_action,
            next_action_due,
            notes,
            created_at,
            updated_at
        FROM outreach
        WHERE id = ?
        """,
        (outreach_id,),
    )

    outreach = cursor.fetchone()

    if outreach is None:
        raise ValueError(
            f"No outreach record found for ID {outreach_id}."
        )

    if outreach["next_action"] not in HUMAN_ACTIONS:
        raise ValueError(
            f"Outreach {outreach_id} does not represent "
            f"a human task. Current action: "
            f"'{outreach['next_action']}'."
        )

    return outreach

# is outbox_id=None redunant - investigate
def complete_human_task(
    cursor,
    outreach_id,
    communication_type=None,
    direction="outbound",
    subject=None,
    content=None,
    source="human",
    outbox_id=None,
):

    outreach = get_human_task(
        cursor,
        outreach_id,
    )

    action = outreach["next_action"]

    lead = get_outreach_and_lead(
        cursor,
        outreach["lead_id"],
    )[1]

    if communication_type is not None:
        record_communication(
            cursor=cursor,
            lead_id=lead["id"],
            communication_type=communication_type,
            direction=direction,
            subject=subject,
            content=content,
            source=source,
        )

    if action in SEQUENCE_BACKED_HUMAN_ACTIONS:
        step_id = outreach["current_sequence_step_id"]

        if step_id is None:
            raise ValueError(
                f"Human task {outreach_id} is an "
                "automated_phone_call but has no sequence step."
            )

        current_step = get_sequence_step_by_id(
            cursor,
            step_id,
        )

        if current_step is None:
            raise ValueError(
                f"No sequence step found for ID {step_id}."
            )

        if current_step["action"] != action:
            raise ValueError(
                f"Outreach {outreach_id} is inconsistent: "
                f"next_action is '{action}', but sequence step "
                f"{step_id} has action "
                f"'{current_step['action']}'."
            )

        return advance_after_success(
            cursor=cursor,
            outreach=outreach,
            current_step=current_step,
        )

    # For standalone human tasks, clear next_action and set status to none.
    #PERHAPS STATUS SHOULD NOT BE NONE BUT SOMETHING ELSE - WHAT?
    cursor.execute(
        """
        UPDATE outreach
        SET
            next_action = ?,
            next_action_due = NULL,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            "none",
            outreach_id,
        ),
    )

    return None


def reschedule_human_task(
    cursor,
    outreach_id,
    next_action_due,
):

    outreach = get_human_task(
        cursor,
        outreach_id,
    )

    if outreach["next_action"] in SEQUENCE_BACKED_HUMAN_ACTIONS:
        raise ValueError(
            "Automated phone-call tasks cannot be manually "
            "rescheduled. Their timing is controlled by the "
            "campaign sequence."
        )

    cursor.execute(
        """
        UPDATE outreach
        SET
            next_action_due = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            next_action_due,
            outreach_id,
        ),
    )