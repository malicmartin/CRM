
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

# Import email automation and capacity-related business logic.
from ..capacity import (
    # Defines which next_action values are automated email actions.
    AUTOMATED_EMAIL_ACTIONS,

    # Contains the sending domains allowed by the application.
    SENDING_DOMAINS,

    # Selects the records that fit within the available daily capacity.
    apply_daily_capacity,

    # Retrieves the configured daily limits for new contacts and follow-ups.
    get_email_capacity,

    # Separates first-time contacts from follow-up contacts.
    split_new_and_follow_ups,
)

# Determines whether an outreach record is allowed to be contacted.
from ..eligibility import is_eligible_for_contact

# Retrieves additional information about leads and outreach records.
from .context import fetch_lead_context

# Converts internal outreach records into dashboard response items.
from .serializers import to_item


def build_today_automation(cursor, due_records, today):
    """
    Build the automated email workload for the selected date.

    Parameters:
        cursor:
            Active database cursor.

        due_records:
            Outreach records already identified as due.

        today:
            Dashboard date in YYYY-MM-DD format.

    Returns:
        A dictionary containing:
            - new_contacts
            - follow_ups
            - deferred
            - problems
            - capacity
            - counts

    The function does not send emails.
    It prepares and organizes the records that are eligible
    for automated processing.
    """

    # ---------------------------------------------------------------
    # STEP 1: Identify automated email actions.
    # ---------------------------------------------------------------

    # Keep only records whose next_action belongs to the collection
    # of automated email actions.
    #
    # Other due actions are excluded from this automation workload.
    #
    # This is a list comprehension: it creates a new list by
    # filtering the original collection.
    automated = [
        record
        for record in due_records
        if record["next_action"] in AUTOMATED_EMAIL_ACTIONS
    ]


    # ---------------------------------------------------------------
    # STEP 2: Check contact eligibility.
    # ---------------------------------------------------------------

    # Remove records that are not allowed to receive automated contact.
    #
    # For example, records with statuses such as:
    #   - not_interested
    #   - bounced
    #   - unsubscribed
    #   - customer
    #   - paused
    #
    # are excluded according to the rules in eligibility.py.
    eligible = [
        record
        for record in automated
        if is_eligible_for_contact(record)
    ]

    # Count the records excluded by the eligibility check.
    #
    # This represents the number of automated records that were
    # suppressed before sending-domain validation and capacity checks.
    suppressed_count = len(automated) - len(eligible)


    # ---------------------------------------------------------------
    # STEP 3: Validate sending domains.
    # ---------------------------------------------------------------

    # This list will contain records that have valid sending domains.
    # These records can continue through the automation workflow.
    batchable = []

    # This list will contain records with invalid sending domains.
    # They will be reported as problems instead of being selected.
    problems = []

    # Check every eligible outreach record.
    for record in eligible:

        # Only allow sending domains that are explicitly configured
        # in SENDING_DOMAINS.
        if record["sending_domain"] in SENDING_DOMAINS:

            # Valid sending domain: the record can be considered
            # for the daily email batch.
            batchable.append(record)
        
        else:
            # Invalid sending domain: exclude the record from batching
            # and create a descriptive problem entry.
            problems.append(
                {
                    # Identify the affected outreach record.
                    "outreach_id": record["id"],

                    # Identify the associated lead.
                    "lead_id": record["lead_id"],

                    # Explain why the record cannot be processed.
                    #
                    # !r uses repr() to make the value easier to inspect.
                    "reason": (
                        f"Invalid sending domain: "
                        f"{record['sending_domain']!r}"
                    ),
                }
            )

    # ---------------------------------------------------------------
    # STEP 4: Separate new contacts and follow-ups.
    # ---------------------------------------------------------------

    # Split the valid records into two groups:
    #
    #   new_contacts:
    #       Leads receiving their first automated contact.
    #
    #   follow_ups:
    #       Leads that have already been contacted and need
    #       another communication.
    #
    # The exact classification rules are implemented in capacity.py.
    new_contacts, follow_ups = split_new_and_follow_ups(
        batchable
    )


    # ---------------------------------------------------------------
    # STEP 5: Retrieve daily email capacity.
    # ---------------------------------------------------------------

    # Retrieve the configured capacity limits.
    #
    # Expected structure:
    # {
    #     "new_contact_limit": ...,
    #     "follow_up_limit": ...
    # }
    capacity = get_email_capacity()


    # ---------------------------------------------------------------
    # STEP 6: Apply the daily capacity limits.
    # ---------------------------------------------------------------

    # Select which new contacts and follow-ups fit within the
    # configured daily limits.
    #
    # The exact selection strategy is implemented in capacity.py.
    batch = apply_daily_capacity(
        new_contacts,
        follow_ups,
        capacity["new_contact_limit"],
        capacity["follow_up_limit"],
    )

    # The returned batch is expected to contain:
    #   batch["new_contacts"]
    #   batch["follow_ups"]


    # ---------------------------------------------------------------
    # STEP 7: Identify deferred records.
    # ---------------------------------------------------------------

    # Collect the IDs of all records selected for the current batch.
    #
    # A set is used because checking membership in a set is generally
    # faster than checking membership in a list.
    selected_ids = {
        record["id"]
        for group in batch.values()
        for record in group
    }


    # Any valid record that was not selected for the current batch
    # is classified as deferred.
    #
    # These records were eligible and had valid sending domains,
    # but were not included within the current capacity limits.
    deferred = [
        record
        for record in batchable
        if record["id"] not in selected_ids
    ]


    # ---------------------------------------------------------------
    # STEP 8: Retrieve additional lead context.
    # ---------------------------------------------------------------

    # Retrieve lead and campaign sequence information for all
    # valid records considered for batching.
    #
    # This includes:
    #   - Selected new contacts.
    #   - Selected follow-ups.
    #   - Deferred records.
    #
    # Records excluded earlier do not need to be serialized here.
    context = fetch_lead_context(
        cursor,
        [record["id"] for record in batchable],
    )


    # ---------------------------------------------------------------
    # STEP 9: Define a reusable serialization helper.
    # ---------------------------------------------------------------
    def serialize(records):
        """
        Convert a collection of outreach records into API items.

        For each record:
            1. Find its corresponding context row.
            2. Convert it into the dashboard item structure.
            3. Include the dashboard date for overdue calculation.
        """
        return [
            to_item(record, context.get(record["id"]), today)
            for record in records
        ]

    # ---------------------------------------------------------------
    # STEP 10: Build the final automation response.
    # ---------------------------------------------------------------

    return {
        # New contacts selected for the current batch.
        "new_contacts": serialize(batch["new_contacts"]),

        # Follow-ups selected for the current batch.
        "follow_ups": serialize(batch["follow_ups"]),

        # Valid records that could not fit within daily capacity.
        "deferred": serialize(deferred),

        # Records that had invalid sending domains.
        "problems": problems,

        # Include the configured daily capacity limits.
        "capacity": capacity,

        # Summary information used by the frontend.
        "counts": {

            # Number of selected new contacts.
            "new_contacts": len(batch["new_contacts"]),

            # Number of selected follow-ups.
            "follow_ups": len(batch["follow_ups"]),

            # Number of deferred records.
            "deferred": len(deferred),

            # Number of records with invalid sending domains.
            "problems": len(problems),

            # Number of automated records excluded by eligibility rules.
            "suppressed": suppressed_count,
        },
    }