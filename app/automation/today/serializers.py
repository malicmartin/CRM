def _get(row, key):

    if row is None:
        return None

    return row[key]


def to_item(record, context_row, today):

    due_date = record["next_action_due"]
    return {

        "source": "outreach",
        "outreach_id": record["id"],
        "lead_id": record["lead_id"],

        "lead": {
            "display_name": _get(context_row, "display_name"),
            "email": _get(context_row, "email"),
            "primary_contact": _get(context_row, "primary_contact"),
            "language": _get(context_row, "language"),
            "area": _get(context_row, "area"),
            "service": _get(context_row, "service"),
        },
        "campaign": record["campaign"],
        "sending_domain": record["sending_domain"],
        "status": record["status"],
        "outreach_state": record["outreach_state"],
        "action": record["next_action"],
        "channel": _get(context_row, "channel"),
        "step_number": _get(context_row, "step_number"),
        "due_date": due_date,
        "is_overdue": due_date < today,
        "last_contact_date": record["last_contact_date"],
        "notes": record["notes"],
    }


def to_manual_task_item(task, context_row, today):

    due_at = task["due_at"]
    due_date, _, due_time = due_at.partition(" ")

    return {
        "source": "manual_task",
        "task_id": task["id"],
        "task_type": task["task_type"],
        "subject": task["subject"],
        "message": task["message"],
        "due_at": due_at,
        "due_time": due_time or None,
        "outreach_id": task["outreach_id"],
        "lead_id": task["lead_id"],
        "lead": {
            "display_name": _get(context_row, "display_name"),
            "email": _get(context_row, "email"),
            "primary_contact": _get(context_row, "primary_contact"),
            "language": _get(context_row, "language"),
            "area": _get(context_row, "area"),
            "service": _get(context_row, "service"),
        },
        "campaign": _get(context_row, "campaign"),
        "sending_domain": _get(context_row, "sending_domain"),
        "status": _get(context_row, "status"),
        "outreach_state": _get(context_row, "outreach_state"),
        "action": "manual_task",

        "channel": None,
        "step_number": None,
        "due_date": due_date,
        "is_overdue": due_date < today,
        "last_contact_date": _get(context_row, "last_contact_date"),
        "notes": _get(context_row, "notes"),
    }