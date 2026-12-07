from datetime import date, timedelta
import logging
from .business_days import next_business_day
from .sequence import get_next_sequence_step
from .manual_tasks import repository as task_repo
from .manual_tasks.constants import (
    DEFAULT_SEQUENCE_TASK_TIME,
    HUMAN_ACTION_TO_TASK_TYPE,
)
from ..helpers.campaign_enrollments import close_open_enrollment

log = logging.getLogger(__name__)

def _get_lead_info(cursor, outreach_id):
    return cursor.execute(
        """
        SELECT
            l.id,
            l.country,
            l.primary_phone,
            l.secondary_phone
        FROM outreach o
        JOIN leads l
            ON l.id = o.lead_id
        WHERE o.id = ?
        """,
        (outreach_id,),
    ).fetchone()

def _should_skip_step(cursor, outreach_id, step):
    """Skip call steps when the lead has no phone number."""
    if HUMAN_ACTION_TO_TASK_TYPE.get(step["action"]) != "call":
        return False
        
    lead = _get_lead_info(cursor, outreach_id)
    has_phone = bool(
        lead
        and (
            (lead["primary_phone"] or "").strip()
            or (lead["secondary_phone"] or "").strip()
        )
    )
    
    if not has_phone:
        log.info(
            "Outreach %s: no phone, skipping step %s",
            outreach_id,
            step["step_number"],
        )
    return not has_phone


def _enter_step(cursor, outreach_id, step):
    task_type = HUMAN_ACTION_TO_TASK_TYPE.get(step["action"])
    lead = _get_lead_info(cursor, outreach_id)
    due_date = calculate_due_date(
        step["delay_days"],
        lead["country"],
        business_days_only=(task_type == "call"),
    )

    if task_type is None:
        next_due = due_date
    else:
        next_due = None
        outreach = task_repo.get_outreach_for_task(cursor, outreach_id)
        task_repo.insert_sequence_task(
            cursor,
            outreach_id=outreach_id,
            lead_id=outreach["lead_id"],
            step_id=step["id"],
            task_type=task_type,
            due_at=f"{due_date} {DEFAULT_SEQUENCE_TASK_TIME}",
            subject=step["action"].replace("_", " ").capitalize(),
        )

    cursor.execute(
        """
        UPDATE outreach
        SET current_sequence_step_id = ?,
            next_action = ?,
            next_action_due = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (step["id"], step["action"], next_due, outreach_id),
    )


def calculate_due_date(delay_days, country=None, business_days_only=False):
    due = date.today() + timedelta(days=delay_days or 0)
    if business_days_only:
        due = next_business_day(due, country)
    return due.isoformat()




def set_initial_outreach_state(cursor, outreach_id, first_step):
    _enter_step(cursor, outreach_id, first_step)
    cursor.execute(
        "UPDATE outreach SET status = 'outreach', outreach_state = NULL "
        "WHERE id = ?",
        (outreach_id,),
    )


def advance_after_success(cursor, outreach, current_step):
    next_step = get_next_sequence_step(
        cursor,
        current_step["campaign_sequence_id"],
        current_step["step_number"],
    )

    while next_step is not None and _should_skip_step(
        cursor, outreach["id"], next_step
    ):
        next_step = get_next_sequence_step(
            cursor,
            next_step["campaign_sequence_id"],
            next_step["step_number"],
        )

    if next_step is not None:
        _enter_step(cursor, outreach["id"], next_step)
        return next_step

    cursor.execute(
        """
        UPDATE outreach
        SET
            current_sequence_step_id = NULL,
            next_action = 'none',
            next_action_due = NULL,
            status = 'completed',
            outreach_state = 'stopped',
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (outreach["id"],),
    )


    close_open_enrollment(cursor, outreach["id"], "completed")

    return None