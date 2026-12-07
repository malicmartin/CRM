from ..communication_outbox import (
    mark_accepted,
    mark_failed,
    mark_unknown,
)
from .db_sessions import transaction
from .finalize import finalize_success
from .outbox_queries import require_outbox

_MARKERS = {
    "accepted": mark_accepted,
    "unknown": mark_unknown,
    "failed": mark_failed,
}

_ADVANCING_STATUSES = {
    "accepted",
    "unknown",
}


def persist_send_result(outbox_id, result, ctx):


    status = result["status"]

    marker = _MARKERS.get(status)

    if marker is None:
        raise ValueError(
            f"Unhandled email status '{status}'."
        )

    with transaction() as (conn, cursor):

        require_outbox(
            cursor=cursor,
            outbox_id=outbox_id,
        )

        marker(
            cursor=cursor,
            outbox_id=outbox_id,
            smtp_code=result.get("smtp_code"),
            smtp_response=result.get(
                "smtp_response",
                "SMTP outcome unavailable",
            ),
        )

        next_step = None

        if status in _ADVANCING_STATUSES:
            outbox = require_outbox(
                cursor=cursor,
                outbox_id=outbox_id,
            )

            next_step = finalize_success(
                cursor=cursor,
                outbox=outbox,
                ctx=ctx,
            )

        conn.commit()

        return next_step