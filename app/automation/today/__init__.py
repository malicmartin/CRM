"""
Backend for the CRM dashboard's "Today" view.

    service          get_today / get_today_automation / get_today_tasks
    automation_view  today's automated outreach (capped, eligible)
    tasks_view       everything due that is not automated outreach
    context          lead + step lookup for display
    serializers      JSON-safe item shape

Read-only: composes due.py, eligibility.py and capacity.py without
modifying them.
"""

from .service import (
    get_today,
    get_today_automation,
    get_today_tasks,
)

__all__ = [
    "get_today",
    "get_today_automation",
    "get_today_tasks",
]