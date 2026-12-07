from datetime import date
from functools import partial
from ...database_manager.db_connection import get_db_connection
from ..due import get_due_outreach
from .automation_view import build_today_automation
from .tasks_view import build_today_tasks


def _resolve_today(today):

    if today is None:
        return date.today().isoformat()

    return today


def _with_due_records(today, build):


    today = _resolve_today(today)

    conn = get_db_connection()

    try:

        cursor = conn.cursor()


        due_records = get_due_outreach(
            cursor,
            today,
        )
        return build(cursor, due_records, today)

    finally:
        conn.close()


def get_today_automation(today=None):


    return _with_due_records(today, build_today_automation)


def get_today_tasks(today=None, contact_page=1, investigation_page=1):
    return _with_due_records(
        today,
        partial(
            build_today_tasks,
            contact_page=contact_page,
            investigation_page=investigation_page,
        ),
    )


def get_today(today=None, contact_page=1, investigation_page=1):
    def build(cursor, due_records, today):

        return {

            "date": today,
            "automation": build_today_automation(cursor, due_records, today),
            "tasks": build_today_tasks(
                cursor,
                due_records,
                today,
                contact_page=contact_page,
                investigation_page=investigation_page,
            ),
        }
    return _with_due_records(today, build)