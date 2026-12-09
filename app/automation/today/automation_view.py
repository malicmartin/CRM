
"""
Build the automated outreach section of the Today dashboard.

This module processes due outreach records and determines which
automated email actions should be included in the current workload.

Processing steps:
    1. Identify automated email actions.
    2. Filter out records that are not eligible for contact.
    3. Validate sending domains.
    4. Separate new contacts from follow-ups.
    5. Retrieve daily email capacity.
    6. Apply capacity limits.
    7. Identify deferred records.
    8. Retrieve additional lead context.
    9. Serialize records for the API response.

This module contains business logic but does not manage the
database connection itself.
"""

from ..capacity import (
    AUTOMATED_EMAIL_ACTIONS,
    SENDING_DOMAINS,
    apply_daily_capacity,
    get_email_capacity,
    split_new_and_follow_ups,
)
from ..eligibility import is_eligible_for_contact
from .context import fetch_lead_context
from .serializers import to_item


def build_today_automation(cursor, due_records, today):

    automated = [
        record
        for record in due_records
        if record["next_action"] in AUTOMATED_EMAIL_ACTIONS
    ]

    eligible = [
        record
        for record in automated
        if is_eligible_for_contact(record)
    ]

    suppressed_count = len(automated) - len(eligible)

    batchable = []
    problems = []

    for record in eligible:
        if record["sending_domain"] in SENDING_DOMAINS:
            batchable.append(record)
        else:
            problems.append(
                {
                    "outreach_id": record["id"],
                    "lead_id": record["lead_id"],
                    "reason": (
                        f"Invalid sending domain: "
                        f"{record['sending_domain']!r}"
                    ),
                }
            )

    new_contacts, follow_ups = split_new_and_follow_ups(
        batchable
    )
    capacity = get_email_capacity()

    batch = apply_daily_capacity(
        new_contacts,
        follow_ups,
        capacity["new_contact_limit"],
        capacity["follow_up_limit"],
    )

    selected_ids = {
        record["id"]
        for group in batch.values()
        for record in group
    }

    deferred = [
        record
        for record in batchable
        if record["id"] not in selected_ids
    ]

    context = fetch_lead_context(
        cursor,
        [record["id"] for record in batchable],
    )

    def serialize(records):
        return [
            to_item(record, context.get(record["id"]), today)
            for record in records
        ]

    return {
        "new_contacts": serialize(batch["new_contacts"]),
        "follow_ups": serialize(batch["follow_ups"]),
        "deferred": serialize(deferred),
        "problems": problems,
        "capacity": capacity,
        "counts": {
            "new_contacts": len(batch["new_contacts"]),
            "follow_ups": len(batch["follow_ups"]),
            "deferred": len(deferred),
            "problems": len(problems),
            "suppressed": suppressed_count,
        },
    }