from .communication_outbox import mark_sending
from .execution.context import load_context
from .execution.db_sessions import transaction
from .execution.finalize import finalize_success
from .execution.outbox_queries import require_outbox
from .execution.outbox_resolution import (
    COMPLETED_STATUSES,
    get_or_create_outbox,
)
from .execution.persist import persist_send_result
from .execution.send import send_email_safely
from ..mailer.unsubscribe_link import build_unsubscribe_url

def execute_record(record):

    lead_id = record["lead_id"]

    with transaction() as (conn, cursor):

        ctx = load_context(cursor, lead_id)

        if ctx is None:
            return None

        outbox = get_or_create_outbox(cursor, ctx)

        if outbox["status"] in COMPLETED_STATUSES:

            next_step = finalize_success(
                cursor=cursor,
                outbox=outbox,
                ctx=ctx,
            )


            conn.commit()

            return next_step


        conn.commit()


    with transaction() as (conn, cursor):

        outbox = require_outbox(cursor, outbox["id"])


        if outbox["status"] in COMPLETED_STATUSES:
            next_step = finalize_success(
                cursor=cursor,
                outbox=outbox,
                ctx=ctx,
            )

            conn.commit()

            return next_step

        mark_sending(
            cursor=cursor,
            outbox_id=outbox["id"],
        )

        conn.commit()


    result = send_email_safely(
        outbox,
        ctx.outreach["sending_domain"],
        build_unsubscribe_url(
            ctx.outreach["unsubscribe_token"],
            ctx.lead["language"],
        ),
    )

    return persist_send_result(
        outbox["id"],
        result,
        ctx,
    )