
from .determine_campaign import get_campaign_assignment
from .enroll_lead_to_campaign import enroll_lead_to_campaign
from .remarketing import find_leads_for_remarketing


# ---------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------

# These are the only filter fields that the remarketing service accepts.
#
# The frontend may send filters such as:
#
# {
#     "language": "ensl",
#     "area": "Ljubljana",
#     "service": "carpentry",
#     "website_status": "weak",
#     "gbp_status": None
# }
#
# Each field corresponds to a column in the leads database table.
#
# This list also acts as an allowlist for the SQL query in list_options().
# That function builds part of its SQL statement dynamically using the
# field name. Restricting the field names to this predefined list prevents
# arbitrary user-supplied values from being inserted as SQL column names.
#
# If we want to introduce another remarketing filter in the future,
# its field name must also be added here.
FILTER_FIELDS = (
    "language",
    "area",
    "service",
    "website_status",
    "gbp_status",
)


# Leads with these outreach statuses must not be enrolled.
EXCLUDED_STATUSES = {
    "customer",
}


# Maximum number of lead IDs retrieved in one SQL query.
# Batching avoids excessively large SQL IN clauses.
_CHUNK_SIZE = 500
# Maximum number of lead records returned in the preview.
_SAMPLE_SIZE = 10


class SelectionChanged(ValueError):
    """
    Raised when the eligible lead count differs from the preview.

    Inherits from ValueError so it can also be handled as a
    validation/business-rule exception by the application.

    The Flask layer catches this exception separately and
    translates it into HTTP 409 Conflict.
    """


def normalize_filters(raw):
    """
    Validate and standardise the supplied remarketing filters.

    Args:
        raw: Dictionary containing the filters supplied by the frontend.

    Returns:
        A dictionary containing every supported filter field.

    Rules:
        - Input must be a dictionary.
        - Unknown fields are rejected.
        - None means no filtering on that field.
        - Values must be strings or None.
        - Leading/trailing whitespace is removed.
        - Empty strings are converted to None.
    """

    # Treat a missing/None value as an empty filter dictionary.
    raw = raw or {}

    # Filters must be supplied as an object/dictionary.
    if not isinstance(raw, dict):
        raise ValueError("Filters must be an object.")

    # Identify any filter fields that are not in the allowlist.
    unknown = set(raw) - set(FILTER_FIELDS)

    if unknown:
        raise ValueError(
            f"Unknown filter(s): {', '.join(sorted(unknown))}"
        )

    # Start with a new dictionary rather than modifying the input.
    filters = {}

    # Loop through every supported filter field.
    #
    # We deliberately process all fields, even if the frontend did not
    # send some of them.
    #
    # This guarantees that the returned dictionary always has the same
    # structure, making it easier for other functions to use.
    for field in FILTER_FIELDS:

        # Retrieve the value for the current filter.
        #
        # raw.get(field) returns the value if the field exists.
        # If it does not exist, it returns None.
        value = raw.get(field)

        # None means that the user has not selected a specific value
        # for this filter, so it should not restrict the search.
        #
        # Store None explicitly and move to the next filter.
        if value is None:
            filters[field] = None
            continue


        # All actual filter values must be strings.
        #
        # For example, "Ljubljana" is valid, but 123 or True is not.
        if not isinstance(value, str):
            raise ValueError(f"Filter {field!r} must be text.")

        # Remove unnecessary whitespace from the beginning and end.
        #
        # Examples:
        #   " Ljubljana " becomes "Ljubljana"
        #   "en " becomes "en"
        #
        # If the result is an empty string, convert it to None.
        # An empty string should mean that no filter was selected.
        filters[field] = value.strip() or None

    # Return the cleaned dictionary.
    #
    # This is the standard filter structure used by the remaining
    # remarketing functions.
    return filters

# -----------------------------------------
# RETRIEVE OPTIONS FOR THE FRONTEND
# -----------------------------------------
def list_options(cursor):
    """
    Retrieve the available campaigns and filter values from the database.

    This function supplies the information needed to populate the
    dropdown menus in the remarketing frontend.

    It does not search for leads to enrol and does not modify any data.

    Args:
        cursor:
            An active database cursor supplied by the Flask route.

            The cursor is used to execute SQL queries and retrieve
            the results from the database.

    Returns:
        A dictionary containing:
            - campaigns: available active campaigns.
            - filters: available values for each supported filter.

    Example structure:

        {
            "campaigns": [
                "estate_agents",
                "no_online_visibility"
            ],
            "filters": {
                "language": ["en"],
                "area": ["Ljubljana", "Maribor"],
                "service": ["carpentry", "joinery"],
                "website_status": ["good", "none", "weak"],
                "gbp_status": ["good", "none"]
            }
        }
    """

    # First, retrieve the available campaigns.
    #
    # campaigns is the main campaign table, containing information
    # about each campaign.
    #
    # campaign_sequences contains the sequence versions associated
    # with those campaigns.
    #
    # The INNER JOIN requires a campaign to have a sequence whose
    # version matches the campaign's current_sequence_version.
    #
    # This means we only return campaigns that have a current sequence.
    #
    # The WHERE condition restricts the results to active campaigns.
    #
    # ORDER BY sorts the campaign names alphabetically for the frontend.
    cursor.execute(
        """
        SELECT c.name
        FROM campaigns AS c
        INNER JOIN campaign_sequences AS cs
            ON cs.campaign_id = c.id
           AND cs.version = c.current_sequence_version
        WHERE c.active = 1
        ORDER BY c.name ASC
        """
    )

    # fetchall() retrieves all rows returned by the campaign query.
    #
    # Each row contains a campaign name.
    #
    # The list comprehension extracts just the "name" value from
    # every returned row and creates a simple Python list.
    #
    # Example:
    #   [{"name": "estate_agents"}, {"name": "socials_only"}]
    #
    # becomes:
    #   ["estate_agents", "socials_only"]
    campaigns = [row["name"] for row in cursor.fetchall()]

    # Create a dictionary that will hold all available filter values.
    #
    # Each filter field will become a key in this dictionary.
    values = {}

    # Retrieve the available values for each supported filter.
    #
    # Instead of writing five separate SQL queries, we loop through
    # FILTER_FIELDS and execute the same type of query for each column.
    for field in FILTER_FIELDS:

        # The column name is inserted dynamically into the SQL statement.
        #
        # For example, when field == "area", the query selects:
        #
        #     SELECT DISTINCT l.area AS value
        #
        # DISTINCT ensures that each value appears only once.
        #
        # The INNER JOIN to outreach means that only leads with a
        # corresponding outreach record are included.
        #
        # IS NOT NULL removes database NULL values.
        # TRIM(...) != '' removes values that are empty or contain
        # only whitespace.
        #
        # ORDER BY sorts the available values alphabetically.
        #
        # Important:
        # The field name is safe to insert here because it comes from
        # the predefined FILTER_FIELDS allowlist, not directly from
        # frontend input.
        cursor.execute(
            f"""
            SELECT DISTINCT l.{field} AS value
            FROM leads AS l
            INNER JOIN outreach AS o
                ON o.lead_id = l.id
            WHERE l.{field} IS NOT NULL
              AND TRIM(l.{field}) != ''
            ORDER BY l.{field} ASC
            """
        )

        # Retrieve the results of this filter query.
        #
        # Each row has a "value" key because the selected database
        # column was given the SQL alias "value".
        #
        # Store the resulting list under the corresponding filter name.
        #
        # For example:
        #   values["area"] = ["Ljubljana", "Maribor"]
        values[field] = [row["value"] for row in cursor.fetchall()]

    # Return both sets of options to the Flask route.
    #
    # The Flask route will convert this dictionary into a JSON response
    # that the frontend can use to populate its dropdown menus.
    return {
        "campaigns": campaigns, 
        "filters": values,
    }


# -----------------------------------------------------------
# RETRIEVE LEAD INFORMATION FOR A SET OF LEAD IDs
# -----------------------------------------------------------
def _fetch_summaries(cursor, lead_ids):
    """
    Retrieve the basic information needed for each selected lead.

    The lead-search function returns only lead IDs. However, the preview
    needs more information to show the user which leads were selected.

    For each lead, we need:
        - lead_id: the database ID.
        - display_name: the lead's display name.
        - area: the lead's location/area.
        - status: the lead's current outreach status.

    This function retrieves that information and organises it into
    a dictionary, using the lead ID as the dictionary key.

    Args:
        cursor:
            Active database cursor.

        lead_ids:
            A list of lead IDs returned by find_leads_for_remarketing().

    Returns:
        A dictionary in which each key is a lead ID and each value
        is the corresponding database row.

    Example:

        {
            101: {
                "lead_id": 101,
                "display_name": "Example Company",
                "area": "Ljubljana",
                "status": "contacted"
            },
            102: {
                "lead_id": 102,
                "display_name": "Another Company",
                "area": "Maribor",
                "status": "customer"
            }
        }

    The function uses batches so that a large selection of leads does
    not produce one enormous SQL IN (...) query.
    """

    # This dictionary will store the retrieved information.
    # The lead ID will be used as the key so we can quickly find
    # a lead's information later.
    summaries = {}

    # Divide the lead IDs into batches of _CHUNK_SIZE.
    #
    # range(0, len(lead_ids), _CHUNK_SIZE) generates the starting
    # position of each batch.
    #
    # For example, if there are 1,200 IDs and the chunk size is 500:
    #   start = 0
    #   start = 500
    #   start = 1000
    #
    # lead_ids[start:start + _CHUNK_SIZE] extracts the current batch.
    for start in range(0, len(lead_ids), _CHUNK_SIZE):

        # Extract the current batch of lead IDs.
        #
        # Convert it into a tuple because the database driver expects
        # the SQL query parameters to be supplied as a sequence.
        chunk = tuple(lead_ids[start:start + _CHUNK_SIZE])

        # Create one SQL placeholder (?) for each lead ID in the batch.
        #
        # For example, if chunk contains three IDs, this produces:
        #
        #     "?,?,?"
        #
        # The placeholders are used in the SQL IN clause below.
        #
        # The actual lead IDs are passed separately as query parameters.
        # This is safer than inserting the IDs directly into the SQL text.
        placeholders = ",".join("?" for _ in chunk)

        # Retrieve the lead information for the current batch.
        #
        # The leads table provides:
        #   l.id
        #   l.display_name
        #   l.area
        #
        # The outreach table provides:
        #   o.status
        #
        # The INNER JOIN connects each lead to its outreach record
        # using the lead ID.
        #
        # The IN clause limits the query to the IDs in the current batch.
        #
        # Example if the batch contains (101, 102, 103):
        #
        #     WHERE l.id IN (?, ?, ?)
        #
        # The database driver inserts the supplied values safely.
        cursor.execute(
            f"""
            SELECT
                l.id AS lead_id,
                l.display_name,
                l.area,
                o.status
            FROM leads AS l
            INNER JOIN outreach AS o
                ON o.lead_id = l.id
            WHERE l.id IN ({placeholders})
            """,
            chunk,
        )

        # Retrieve every matching database row for this batch.
        for row in cursor.fetchall():

            # Store the row in the summaries dictionary.
            #
            # The lead ID becomes the dictionary key.
            #
            # This allows the rest of the code to retrieve a lead's
            # information directly:
            #
            #     summaries[101]
            #
            # instead of having to search through a list of rows.
            summaries[row["lead_id"]] = row

    # Return the completed dictionary after all batches have been read.
    return summaries


# ------------------------------------------------------
# FIND AND CLASSIFY ELIGIBLE REMARKETING LEADS
# ------------------------------------------------------
def _select_candidates(cursor, filters):
    """
    Find leads matching the selected filters and separate eligible
    leads from excluded leads.

    This function combines two operations:

        1. Find the leads that match the selected filters.
        2. Check their outreach status to determine whether they
           are allowed to enter the remarketing campaign.

    A lead matching the filters is not automatically eligible.
    Its outreach status must also be checked.

    For example:

        A user selects:
            Area = Ljubljana
            Website status = weak

        The database search returns:
            Lead 101
            Lead 102
            Lead 103

        Their outreach statuses are:
            Lead 101 = contacted
            Lead 102 = customer
            Lead 103 = interested

        Because "customer" is an excluded status:
            Selected leads = 101 and 103
            Excluded leads = 1 customer

    Args:
        cursor:
            Active database cursor.

        filters:
            Validated filter dictionary returned by normalize_filters().

    Returns:
        A tuple containing three values:

        1. selected:
           List of lead IDs that are eligible for remarketing.

        2. excluded:
           Dictionary counting how many leads were excluded
           for each excluded outreach status.

        3. summaries:
           Dictionary containing the information retrieved for
           each lead by _fetch_summaries().
    """

    # Search for leads matching the supplied filters.
    #
    # The **filters syntax unpacks the dictionary into keyword arguments.
    #
    # For example:
    #
    #     find_leads_for_remarketing(cursor, **filters)
    #
    # is equivalent to:
    #
    #     find_leads_for_remarketing(
    #         cursor,
    #         language="sl",
    #         area="Ljubljana",
    #         service=None,
    #         website_status="weak",
    #         gbp_status=None
    #     )
    #
    # The imported search function is responsible for applying these
    # filters to the database query.
    lead_ids = find_leads_for_remarketing(cursor, **filters)


    # The search function returned only lead IDs.
    #
    # Now retrieve the additional information needed to inspect each lead,
    # particularly its outreach status.
    summaries = _fetch_summaries(cursor, lead_ids)


    # This list will contain the IDs of leads that are allowed
    # to proceed to the remarketing campaign.
    selected = []

    # This dictionary will count how many leads were excluded
    # for each excluded status.
    #
    # Example:
    #     {"customer": 5}
    #
    # means five matching leads were excluded because their status
    # was "customer".
    excluded = {}


    # Check every lead returned by the database search.
    for lead_id in lead_ids:

        # Look up the lead's information in the summaries dictionary.
        #
        # .get() returns None if the lead ID is not present.
        # This prevents an immediate KeyError at this point.
        row = summaries.get(lead_id)

        # If the lead information exists, retrieve its outreach status.
        #
        # If the row is missing, status becomes None.
        #
        # Note: the code currently treats a missing row as having no
        # excluded status. The lead would therefore be added to selected.
        # This assumes every searched lead has a corresponding summary.
        status = row["status"] if row is not None else None


        # Check whether the lead's status is in EXCLUDED_STATUSES.
        #
        # Currently, this means checking whether the status is "customer".
        if status in EXCLUDED_STATUSES:

            # Increase the exclusion count for this status by one.
            #
            # .get(status, 0) retrieves the existing count.
            # If this status has not been counted before, it starts at 0.
            #
            # Example:
            #     excluded.get("customer", 0) + 1
            #
            # If the current count is 2, the new count becomes 3.
            excluded[status] = excluded.get(status, 0) + 1

        else:

            # If the status is not excluded, add the lead ID to
            # the list of eligible leads.
            selected.append(lead_id)


    # Return all three results so the preview and execution functions
    # can use the information they need.
    return selected, excluded, summaries



# ------------------------------------------
# PREVIEW THE REMARKETING SELECTION
# ------------------------------------------
def preview_remarketing(cursor, campaign_name, raw_filters):
    """
    Prepare a preview of the leads that would be enrolled in a campaign.

    This function does not enrol leads or modify the database.

    Its purpose is to let the user review the selection before confirming
    the actual remarketing operation.

    The process is:

        1. Validate and clean the selected filters.
        2. Retrieve and validate the selected campaign.
        3. Find matching leads.
        4. Remove leads with excluded outreach statuses.
        5. Count the remaining leads by outreach status.
        6. Prepare a small sample of the selected leads.
        7. Return the preview information to the frontend.

    Args:
        cursor:
            Active database cursor.

        campaign_name:
            Name of the campaign selected by the user.

        raw_filters:
            Original filter dictionary received from the frontend.

    Returns:
        A dictionary containing the campaign name, number of eligible
        leads, status breakdown, excluded counts, and sample records.
    """

    # Validate the filters before using them in the database search.
    #
    # The result is a dictionary containing every supported filter,
    # with whitespace removed and unused filters represented by None.
    filters = normalize_filters(raw_filters)


    # Retrieve the campaign assignment from the database.
    #
    # This checks that the requested campaign can be found and returns
    # an assignment object containing its details.
    #
    # The assignment object is later used when enrolling leads.
    assignment = get_campaign_assignment(cursor, campaign_name)


    # Find all matching leads and separate eligible leads from excluded
    # leads.
    #
    # The function returns:
    #   lead_ids: eligible lead IDs.
    #   excluded: counts of leads removed because of their status.
    #   summaries: information about the matching leads.
    lead_ids, excluded, summaries = _select_candidates(
        cursor,
        filters,
    )


    # Create a dictionary that will show the number of eligible leads
    # in each outreach status.
    #
    # For example:
    #
    #     {
    #         "contacted": 12,
    #         "interested": 5,
    #         "not_interested": 3
    #     }
    #
    # This gives the user a breakdown of the selection rather than
    # just showing one total number.
    by_status = {}


    # Go through the eligible leads and count their statuses.
    for lead_id in lead_ids:

        # Retrieve the lead's outreach status from its summary.
        status = summaries[lead_id]["status"]

        # Increase the count for this status.
        #
        # If the status has not been encountered before, start at 0.
        by_status[status] = by_status.get(status, 0) + 1


    # Prepare a small sample of the eligible leads for the frontend.
    #
    # lead_ids[:_SAMPLE_SIZE] selects only the first 10 IDs.
    #
    # For each of these leads, retrieve the information needed
    # to display a useful preview:
    #   - lead_id
    #   - display_name
    #   - area
    #   - status
    #
    # The sample is only for display. It does not determine which leads
    # will eventually be enrolled.
    sample = [
        {
            "lead_id": lead_id,
            "display_name": summaries[lead_id]["display_name"],
            "area": summaries[lead_id]["area"],
            "status": summaries[lead_id]["status"],
        }
        for lead_id in lead_ids[:_SAMPLE_SIZE]
    ]


    # Return all the information needed by the frontend to display
    # the preview.
    #
    # matched:
    #   Total number of eligible leads, after excluded statuses
    #   have been removed.
    #
    # by_status:
    #   Breakdown of eligible leads by outreach status.
    #
    # excluded:
    #   Number of matching leads removed because of excluded statuses.
    #
    # sample:
    #   Up to 10 example leads from the eligible selection.
    return {
        "campaign": assignment.campaign_name,
        "matched": len(lead_ids),
        "by_status": by_status,
        "excluded": excluded,
        "sample": sample,
    }


# -------------------------------------------------
# EXECUTE THE REMARKETING CAMPAIGN
# -------------------------------------------------
def run_remarketing(
    cursor,
    campaign_name,
    raw_filters,
    expected_count,
):
    """
    Execute the remarketing operation and enrol the eligible leads
    into the selected campaign.

    Unlike preview_remarketing(), this function actually performs
    the enrollment operation.

    The frontend should only call this function after the user has
    reviewed the preview and confirmed that the selection is correct.

    The process is:

        1. Validate and clean the filters again.
        2. Retrieve the selected campaign.
        3. Confirm that the campaign is active.
        4. Search for matching leads again.
        5. Confirm that the eligible lead count has not changed
           since the preview.
        6. Enrol each eligible lead into the campaign.
        7. Return a summary of the operation.

    Args:
        cursor:
            Active database cursor.

        campaign_name:
            Name of the campaign selected by the user.

        raw_filters:
            The same filters that were used to generate the preview.

        expected_count:
            The number of eligible leads returned by the preview.

            This value is sent by the frontend when the user confirms
            the operation. It is used to detect whether the selection
            has changed since the preview.

    Returns:
        A dictionary containing:
            - campaign: campaign name.
            - enrolled: number of leads enrolled.
            - excluded: number of leads excluded by status.

    Important:
        This function performs the enrollment operations, but the
        surrounding Flask transaction controls when the database
        changes are committed.
    """


    # Validate the filters again.
    #
    # We do this even though the frontend should be sending the same
    # filters used during preview.
    #
    # The backend must validate every request independently rather
    # than trusting that the frontend has sent valid data.
    filters = normalize_filters(raw_filters)

    # Retrieve the campaign assignment again.
    #
    # We do not simply rely on the campaign information from the preview.
    # The database may have changed since then, so we retrieve the
    # campaign information at execution time.
    assignment = get_campaign_assignment(cursor, campaign_name)


    # Before enrolling anyone, confirm that the campaign is active.
    #
    # A campaign that has been deactivated since the preview must not
    # be used for a new remarketing operation.
    #
    # If it is not active, raise ValueError and stop the process.
    if assignment.state != "active":
        raise ValueError(
            f"Campaign '{campaign_name}' is not active."
        )


    # Search for the matching leads again and determine which ones
    # are eligible for enrollment.
    #
    # This is important because the database may have changed since
    # preview_remarketing() was called.
    #
    # We only need:
    #   lead_ids: the eligible lead IDs.
    #   excluded: counts of excluded leads.
    #
    # The third return value contains the lead summaries, but we do not
    # need it during enrollment. The underscore (_) indicates that
    # we intentionally ignore that returned value.
    lead_ids, excluded, _ = _select_candidates(
        cursor,
        filters,
    )


    # There is no reason to continue if no eligible leads were found.
    #
    # This may happen if:
    #   - No leads match the selected filters.
    #   - All matching leads have an excluded status.
    #
    # Raise an error instead of attempting an empty enrollment operation.
    if not lead_ids:
        raise ValueError(
            "No eligible leads match these filters."
        )


    # Compare the current number of eligible leads with the number
    # that was returned during the preview.
    #
    # expected_count:
    #   Number of eligible leads when the user previewed the selection.
    #
    # len(lead_ids):
    #   Number of eligible leads found now, when the user confirms.
    #
    # Example:
    #
    #   Preview returned 25 leads.
    #   User confirms the operation.
    #   The backend searches again and finds 23 leads.
    #
    #   expected_count = 25
    #   len(lead_ids) = 23
    #
    # The selection has changed, so enrollment is stopped.
    #
    # This prevents the system from silently enrolling a different
    # number of leads than the user reviewed.
    if len(lead_ids) != expected_count:

        # Raise the custom SelectionChanged exception.
        #
        # The Flask layer catches this exception separately and
        # responds with HTTP 409 Conflict.
        #
        # The user can then generate a new preview before confirming.
        raise SelectionChanged(
            f"The selection changed since the preview "
            f"({expected_count} -> {len(lead_ids)} leads). "
            "Preview again before confirming."
        )


    # At this point:
    #   - The filters have been validated.
    #   - The campaign has been found.
    #   - The campaign is active.
    #   - At least one eligible lead exists.
    #   - The current lead count matches the preview count.
    #
    # We can now begin enrolling the leads.
    #
    # Each lead is enrolled individually by calling
    # enroll_lead_to_campaign().
    #
    # The cursor is passed to that function so it can perform its
    # database operations using the same database transaction.
    for lead_id in lead_ids:
        try:

            # Enrol the current lead into the selected campaign.
            #
            # The function receives:
            #   cursor: database cursor.
            #   lead_id: ID of the lead being enrolled.
            #   assignment: campaign assignment information.
            #
            # The imported function handles the actual enrollment logic.
            enroll_lead_to_campaign(
                cursor,
                lead_id,
                assignment,
            )

        
        except ValueError as exc:
            # If enrollment fails because of a validation or business-rule
            # error, add the lead ID to the error message.
            #
            # This makes it easier to identify which lead caused
            # the operation to fail.
            #
            # "from exc" preserves the original exception as the cause
            # of the new exception.
            #
            # Example:
            #   Original error: Lead is already enrolled.
            #
            #   New error:
            #   Lead 101: Lead is already enrolled.
            #
            # Raising the error stops the loop. The Flask transaction
            # handler then determines how the failed operation is handled.
            raise ValueError(f"Lead {lead_id}: {exc}") from exc

    # If execution reaches this point, every lead in lead_ids has passed
    # through enroll_lead_to_campaign() without raising a ValueError.
    #
    # Return a summary of the completed operation.
    #
    # enrolled:
    #   Number of eligible leads processed for enrollment.
    #
    # excluded:
    #   Number of matching leads that were not enrolled because their
    #   outreach status was excluded.
    return {
        "campaign": assignment.campaign_name,
        "enrolled": len(lead_ids),
        "excluded": excluded,
    }