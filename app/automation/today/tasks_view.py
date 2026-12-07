from ..eligibility import is_eligible_for_contact, is_eligible_for_manual_task
from ..manual_tasks import service as manual_tasks
from ..manual_tasks.constants import MAX_LIST_LIMIT, SOURCE_SEQUENCE
from .context import fetch_lead_context
from .pagination import TODAY_PAGE_SIZE, paginate
from .serializers import to_manual_task_item
INVESTIGATION_TASK_TYPE = "investigation"
def _sort_key(item):
    return (item["due_date"], item.get("due_time") or "", item.get("task_id") or 0)
def _is_investigation(task_or_item):
    return task_or_item["task_type"] == INVESTIGATION_TASK_TYPE
def _is_visible(task, context_row):
    row = context_row or {"status": None}
    if task["source"] == SOURCE_SEQUENCE:
        return is_eligible_for_contact(row)
    return is_eligible_for_manual_task(row)
def build_today_tasks(cursor, due_records, today,
                      contact_page=1, investigation_page=1,
                      page_size=TODAY_PAGE_SIZE):
    due_tasks = manual_tasks.list_tasks(
        cursor,
        {
            "status": "pending",
            "due_on_or_before": today,
            "limit": MAX_LIST_LIMIT,
        },
    )["tasks"]
    context = fetch_lead_context(
        cursor,
        sorted({task["outreach_id"] for task in due_tasks}),
    )
    visible = [
        task
        for task in due_tasks
        if _is_visible(task, context.get(task["outreach_id"]))
    ]
    items = sorted(
        (
            to_manual_task_item(task, context.get(task["outreach_id"]), today)
            for task in visible
        ),
        key=_sort_key,
    )
    investigation_items = [i for i in items if _is_investigation(i)]
    contact_items = [i for i in items if not _is_investigation(i)]
    contact_tasks = paginate(contact_items, contact_page, page_size)
    investigation_tasks = paginate(investigation_items, investigation_page, page_size)
    due_investigation = sum(1 for t in due_tasks if _is_investigation(t))
    due_contact = len(due_tasks) - due_investigation
    sequence_count = sum(1 for t in visible if t["source"] == SOURCE_SEQUENCE)
    return {
        "contact_tasks": contact_tasks,
        "investigation_tasks": investigation_tasks,
        "counts": {
            "total": len(items),
            "overdue": sum(1 for i in items if i["is_overdue"]),
            "contact_overdue": sum(1 for i in contact_items if i["is_overdue"]),
            "investigation_overdue": sum(
                1 for i in investigation_items if i["is_overdue"]
            ),
            "suppressed": len(due_tasks) - len(visible),
            "suppressed_contact": due_contact - len(contact_items),
            "suppressed_investigation": due_investigation - len(investigation_items),
            "outreach": sequence_count,
            "manual_tasks": len(visible) - sequence_count,
            "truncated": len(due_tasks) >= MAX_LIST_LIMIT,
        },
    }