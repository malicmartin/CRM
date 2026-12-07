import logging
import sqlite3
from ..action_router import prepare_action
from ..communication_outbox import (
    build_reply_subject,
    create_outbox_record,
    mark_unknown,
)
from .outbox_queries import (
    get_outbox_by_step,
    get_thread_root,
    require_outbox,
)
from ...mailer.sender import generate_message_id

from ...mailer.unsubscribe_link import build_unsubscribe_url

logger = logging.getLogger(__name__)

COMPLETED_STATUSES = {
    "accepted",
    "unknown",
}

RETRYABLE_STATUSES = {
    "pending",
    "failed",
}


def get_or_create_outbox(cursor, ctx):

    outbox = get_outbox_by_step(
        cursor=cursor,
        outreach_id=ctx.outreach["id"],
        sequence_step_id=ctx.step["id"],
    )


    if outbox is None:
        return _create_outbox(cursor, ctx)

    status = outbox["status"]

    if status == "sending":
        mark_unknown(
            cursor=cursor,
            outbox_id=outbox["id"],
            smtp_code=outbox["smtp_code"],
            smtp_response=(
                "Previous send attempt was interrupted "
                "while status was 'sending'. "
                "Treating as unknown to prevent duplicate email."
            ),
        )

        return require_outbox(
            cursor=cursor,
            outbox_id=outbox["id"],
        )

    if status in COMPLETED_STATUSES or status in RETRYABLE_STATUSES:
        return outbox

    raise ValueError(
        f"Unknown communication outbox status "
        f"'{status}' for outbox {outbox['id']}."
    )


def _create_outbox(cursor, ctx):

    unsubscribe_url = build_unsubscribe_url(
        ctx.outreach["unsubscribe_token"],
        ctx.lead["language"],
    )

    action_data = prepare_action(
        lead=ctx.lead,
        sequence=ctx.sequence,
        step=ctx.step,
        unsubscribe_url=unsubscribe_url,
    )

    if action_data is None:
        raise ValueError(
            f"Automated action '{ctx.step['action']}' produced no result "
            f"for lead {ctx.lead['id']}."
        )

    subject = action_data["subject"]
    message_id = None
    in_reply_to = None

    subject = action_data["subject"]
    message_id = None
    in_reply_to = None

    if action_data["communication_type"] == "email":
        message_id = generate_message_id(ctx.outreach["sending_domain"])

        if ctx.step["step_number"] > 1:
            subject, in_reply_to = _resolve_reply_threading(
                cursor, ctx, subject
            )

    outbox_id = create_outbox_record(
        cursor=cursor,
        lead_id=ctx.lead["id"],
        outreach_id=ctx.outreach["id"],
        sequence_step_id=ctx.step["id"],
        communication_type=action_data["communication_type"],
        direction=action_data["direction"],
        recipient=action_data["recipient"],
        subject=subject,                      
        content=action_data["content"],
        text_content=action_data["text_content"],
        message_id=message_id,
        in_reply_to=in_reply_to,
    )

    return require_outbox(
        cursor=cursor,
        outbox_id=outbox_id,
    )

def _resolve_reply_threading(cursor, ctx, fallback_subject):

    try:
        root = get_thread_root(cursor, ctx.outreach["id"])
    except sqlite3.Error:
        logger.warning(
            "Thread lookup failed for outreach %s step %s; "
            "sending standalone.",
            ctx.outreach["id"], ctx.step["id"], exc_info=True,
        )
        return fallback_subject, None

    if root is None:
        logger.warning(
            "No sent step-1 email found for outreach %s; "
            "step %s will be sent as a standalone email.",
            ctx.outreach["id"], ctx.step["id"],
        )
        return fallback_subject, None

    return build_reply_subject(root["subject"]), root["message_id"]