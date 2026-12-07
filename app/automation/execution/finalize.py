from ..communication import record_communication
from ..outreach_state import advance_after_success
from ...helpers.campaign_enrollments import get_open_enrollment_id
def finalize_success(cursor, outbox, ctx):
    enrollment_id = get_open_enrollment_id(
        cursor,
        ctx.outreach["id"],
    )
    record_communication(
        cursor=cursor,
        outbox_id=outbox["id"],
        lead_id=ctx.lead["id"],
        communication_type=outbox[
            "communication_type"
        ],
        direction=outbox["direction"],
        subject=outbox["subject"],
        content=outbox["text_content"],
        source="automation",
        sending_domain=ctx.outreach[
            "sending_domain"
        ],
        enrollment_id=enrollment_id,
    )
    next_step = advance_after_success(
        cursor=cursor,
        outreach=ctx.outreach,
        current_step=ctx.step,
    )
    return next_step