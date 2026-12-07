
from ..database_manager.db_connection import get_db_connection

from ..config.settings import get_settings

# Defines which outreach actions are allowed to be
# processed by the automated email workflow.
AUTOMATED_EMAIL_ACTIONS = {
    "first_attempt",
    "automated_follow_up",
    "last_follow_up",
}
# Defines the sending domains used by the automation.
# The order determines which domain gets selected first
# when distributing records fairly between domains.
SENDING_DOMAINS = (
    "english",
    "slovenian",
)

# This function retrieves the daily email limits 
# from the application settings.
def get_email_capacity():

    settings = get_settings()

    return {
        "new_contact_limit": settings[
            "daily_new_contact_max_emails"
        ],
        "follow_up_limit": settings[
            "daily_follow_up_max_emails"
        ],
    }


# This function identifies which of the supplied leads
# have previously received an outbound communication.
#
# It receives a list of lead IDs and checks 
# the communication_history table.
def get_previously_contacted_lead_ids(lead_ids):

    # If there are no lead IDs to check, return an empty set.
    # This avoids making an unnecessary database query.
    if not lead_ids:
        return set()

    # Create one SQL placeholder for each lead ID.
    # For example, three lead IDs produce: "?,?,?"
    # These placeholders are used in the SQL IN clause.
    placeholders = ",".join("?" for _ in lead_ids)
    # establish the connection to the database
    conn = get_db_connection()


    try:
        # create a cursor to execute SQL queries
        cursor = conn.cursor()
        # Retrieve distinct lead IDs from communication_history
        # that match the supplied IDs and have an outbound
        # communication recorded.
        #
        # DISTINCT ensures that each lead ID is returned only once,
        # even if multiple outbound communications exist.
        #
        # The lead IDs and direction are passed separately
        # as SQL parameters rather than inserted into the query.
        cursor.execute(
            f"""
            SELECT DISTINCT lead_id
            FROM communication_history
            WHERE lead_id IN ({placeholders})
              AND direction = ?
            """,
            (
                *lead_ids,
                "outbound",
            ),
        )

        # Convert the query results into a set of lead IDs.
        # This makes it efficient to check whether a lead
        # has already received an outbound communication.
        return {
            row["lead_id"]
            for row in cursor.fetchall()
        }
    # Close the database connection regardless of
    # whether the query completed successfully.
    finally:
        conn.close()


# This function takes eligible outreach records and divides them into:
# -New contacts: no previous outbound communication found.
# -Follow-ups: at least one previous outbound communication found.
def split_new_and_follow_ups(records):

    # Retain only records whose next action belongs
    # to the automated email workflow.
    #
    # This is an additional check to ensure that only
    # approved automated email actions are classified.
    automated_records = [
        record
        for record in records
        if record["next_action"] in AUTOMATED_EMAIL_ACTIONS
    ]

    # Next, it handles the case where there is nothing to process:
    # it returns two empty lists
    if not automated_records:
        return [], []

    # Extract the lead IDs from the automated records
    # so their communication history can be checked.
    lead_ids = [
        record["lead_id"]
        for record in automated_records
    ]

    # Retrieve the IDs of leads that already have
    # at least one outbound communication recorded.
    previously_contacted = get_previously_contacted_lead_ids(
        lead_ids
    )

    # Prepare separate lists for new contacts and follow-ups.
    new_contacts = []
    follow_ups = []


    # Classify each record based on whether its lead ID
    # appears in the outbound communication history.
    for record in automated_records:

        # If the lead has previously received an outbound
        # communication, classify the record as a follow-up.
        if record["lead_id"] in previously_contacted:
            follow_ups.append(record)
        # Otherwise, classify it as a new contact.
        else:
            new_contacts.append(record)
    # Return both groups for daily capacity allocation.
    return new_contacts, follow_ups


# This internal helper selects a specified number of records
# while distributing them fairly across the sending domains.
def _take_fairly_by_domain(records, count):

    # If no records are available or no selections are needed,
    # return an empty list.
    if count <= 0 or not records:
        return []

    # Create an empty list for each configured sending domain.
    # Records will be grouped according to their sending domain.
    grouped = {
        domain: []
        for domain in SENDING_DOMAINS
    }

    # Group the supplied records by sending domain.
    for record in records:
        domain = record["sending_domain"]


        # Reject records with an unrecognized sending domain.
        # This prevents records from silently being excluded
        # from the domain distribution process.
        if domain not in grouped:
            raise ValueError(
                f"Invalid sending domain for lead "
                f"{record['lead_id']}: {domain!r}"
            )

        # Add the record to its corresponding domain group.
        grouped[domain].append(record)

    # Stores the records selected for the daily batch.
    selected = []

    # Continue selecting records until the requested count
    # is reached or no domain has any records left.
    while len(selected) < count:

        # Tracks whether at least one record was selected
        # during the current round.
        added_this_round = False

        # Go through the configured domains in order,
        # selecting one record from each available domain.
        for domain in SENDING_DOMAINS:

            # Select the next record from this domain.
            # pop(0) also removes it from the remaining group.
            if grouped[domain]:
                selected.append(grouped[domain].pop(0))
                added_this_round = True

                # Stop selecting once the requested count is reached.
                if len(selected) >= count:
                    break

        # If no records were selected during this round,
        # all domain groups must be empty, so stop the loop.
        if not added_this_round:
            break

    # Distribute the selected records evenly in a repeating rotation.
    return selected


# This function calculates how many new contacts and follow-ups
# can be processed within the available daily email capacity.
def allocate_free_slots(
    new_contacts,
    follow_ups,
    new_limit,
    follow_up_limit,
):

    # Initially allocate up to the configured new-contact limit,
    # without exceeding the number of available new contacts.
    new_count = min(
        len(new_contacts),
        new_limit,
    )

    # Initially allocate up to the configured follow-up limit,
    # without exceeding the number of available follow-ups.
    follow_up_count = min(
        len(follow_ups),
        follow_up_limit,
    )


    # Calculate how many new-contact slots remain unused.
    new_free_slots = new_limit - new_count

    # Calculate how many follow-up slots remain unused.
    follow_up_free_slots = (
        follow_up_limit - follow_up_count
    )
    # If there are unused new-contact slots,
    # allow the follow-up group to use that capacity.
    if new_free_slots > 0:
        # Calculate how many follow-ups remain unallocated.
        remaining_follow_ups = (
            len(follow_ups) - follow_up_count
        )

        # Transfer unused new-contact capacity to follow-ups,
        # without allocating more follow-ups than are available.
        follow_up_count += min(
            new_free_slots,
            remaining_follow_ups,
        )

    # If there are unused follow-up slots,
    # allow the new-contact group to use that capacity.
    if follow_up_free_slots > 0:

        # Calculate how many new contacts remain unallocated.
        remaining_new_contacts = (
            len(new_contacts) - new_count
        )

        # Transfer unused follow-up capacity to new contacts,
        # without allocating more new contacts than are available.
        new_count += min(
            follow_up_free_slots,
            remaining_new_contacts,
        )

    # Return the final allocation counts for both groups.
    return new_count, follow_up_count


# This function applies the daily email limits and selects
# the final records that will enter the outbound batch.
def apply_daily_capacity(
    new_contacts,
    follow_ups,
    new_limit=None,
    follow_up_limit=None,
):

    # If either limit has not been supplied by the caller,
    # retrieve the default limits from the application settings.
    if (
        new_limit is None
        or follow_up_limit is None
    ):
        capacity = get_email_capacity()

        # Use the configured new-contact limit
        # only when no explicit limit was provided.
        if new_limit is None:
            new_limit = capacity["new_contact_limit"]

        # Use the configured follow-up limit
        # only when no explicit limit was provided.
        if follow_up_limit is None:
            follow_up_limit = capacity["follow_up_limit"]


    # Calculate how many records from each group
    # can be selected after redistributing unused capacity.
    new_count, follow_up_count = allocate_free_slots(
        new_contacts,
        follow_ups,
        new_limit,
        follow_up_limit,
    )

    # Select the allocated number of records from each group.
    # Each group is distributed fairly across the configured
    # sending domains.
    #
    # Return both selected groups in the dictionary format
    # expected by the daily batch builder.
    return {
        "new_contacts": _take_fairly_by_domain(
            new_contacts,
            new_count,
        ),
        "follow_ups": _take_fairly_by_domain(
            follow_ups,
            follow_up_count,
        ),
    }