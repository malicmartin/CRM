
from datetime import datetime

from .determine_campaign import CampaignAssignment
from .campaign_enrollments import close_open_enrollment, open_enrollment
from ..automation.outreach_state import calculate_due_date

# a set holding the valid sending domains, it holds
# two string elements
VALID_SENDING_DOMAINS = {"english", "slovenian"}

LANGUAGE_TO_SENDING_DOMAIN = {
    "en": "english",
    "sl": "slovenian",
}

# This helper determines which sending domain should
# be assigned to a lead. It accepts four arguments:
# cursor, lead_id, existing_domain and override.
def _get_sending_domain(
    cursor,
    lead_id: int,
    existing_domain: str | None,
    override: str | None,
) -> str:
    # If an override is supplied, use it instead of the
    # existing sending domain or the language-based default.
    # However, the override must be one of the permitted
    # values in VALID_SENDING_DOMAINS.
    if override is not None:
        if override not in VALID_SENDING_DOMAINS:
            # raise a ValueError if override is not
            # a valid sending domain
            raise ValueError(
                f"Unknown sending domain: {override!r}"
            )
        # If override is not None and is a valid sending domain,
        # return it. The returned value is a string.
        return override
    # If there is no override, return the existing sending
    # domain as long as it is not None.
    # Note: this value is not validated against VALID_SENDING_DOMAINS.
    if existing_domain is not None:
        return existing_domain

    # If neither an override nor an existing sending domain
    # is available, determine the sending domain from the
    # lead's language.
    #
    # Query the leads table for the record whose id matches
    # the supplied lead_id, and retrieve its language.
    cursor.execute(
        """
        SELECT language
        FROM leads
        WHERE id = ?
        """,
        (lead_id,),
    )
    # retrieves the row that is a match
    lead = cursor.fetchone()
    # if the result is None, a ValueError is raised
    if lead is None:
        raise ValueError(f"Lead {lead_id} does not exist.")
    # language is the value of the "language" key of the lead's record
    language = lead["language"]

    try: # language as a key is used to lookup
        # whether LANGUAGE_TO_SENDING_DOMAIN
        # has a matching value
        return LANGUAGE_TO_SENDING_DOMAIN[language]
    except KeyError:
        # if a language is not in the variable
        # a ValueError is raised with details
        raise ValueError(
            f"Cannot assign a sending domain for "
            f"lead language: {language!r}"
        ) from None # The KeyError is kept
        # silent, so that the more informative
        # ValueError is reported and focused on


# This function retrieves the first step
# of the email sequence associated with
# the campaign. It accepts two arguments,
# the cursor and CampaignAssignment object
def _get_first_sequence_step(
    cursor,
    assignment: CampaignAssignment,
):
    cursor.execute(
        """
        -- Return the step ID, action, and delay for the first matching step.
        SELECT
            css.id,
            css.action,
            css.delay_days
        FROM campaign_sequence_steps AS css
        -- Match steps belonging to the sequence for this campaign and version.
        WHERE css.campaign_sequence_id = (
            SELECT id
            FROM campaign_sequences
            WHERE campaign_id = ?
              AND version = ?
        )
        -- Order steps from lowest to highest and keep only the first step.
        ORDER BY css.step_number ASC
        LIMIT 1
        """,
        # Safely bind campaign_id and sequence_version to the two ? placeholders.
        (
            assignment.campaign_id,
            assignment.sequence_version,
        ),
    )
    # Return the matching row from the SQL query
    return cursor.fetchone()

# This function accepts 4 arguments
def enroll_lead_to_campaign(
    cursor,
    lead_id: int,
    assignment: CampaignAssignment,
    override: str | None = None,
) -> None: # return annotation None means
    # that the function isn't intended to return
    # a value, but perform database operations

    # This retrieves current, local, date and time
    # .isoformat converts the datetime object into
    # a string, and timespec="seconds" omits microseconds
    now = datetime.now().isoformat(timespec="seconds")

    # The check if an outreach record already exists
    # is made in the outreach record of the database
    # "If this lead already has an outreach record,
    # give me its ID and sending_domain"
    cursor.execute(
        """
        SELECT id, sending_domain
        FROM outreach
        WHERE lead_id = ?
        """,
        (lead_id,),
    )

    # existing is assigned with the result
    # of the SQL query (the matching row)
    existing = cursor.fetchone()
    # if an outreach record exists, retrieve
    # its sending domain, otherwise assign None
    existing_domain = (
        existing["sending_domain"]
        if existing is not None
        else None
    )

    # assigned_domain calls the _get_sending_domain
    # function
    assigned_domain = _get_sending_domain(
        cursor,
        lead_id,
        existing_domain,
        override,
    )
    # if assignment state of the CampaignAssignment
    # object is "active"
    if assignment.state == "active":
        # retrieve the first step, the variable
        # first_step is assigned with the result
        # of the _get_first_sequence_step function
        first_step = _get_first_sequence_step(
            cursor,
            assignment,
        )
        # if first_step is None
        if first_step is None:
            # raise a ValueError
            raise ValueError(
                f"Campaign '{assignment.campaign_name}' "
                "has no sequence steps."
            )
        # validate the first sequence step, ["action"]
        # retrieves the value associated with the "action"
        # column - if it isn't "first_attempt", raise
        # a ValueError and flag the error
        if first_step["action"] != "first_attempt":
            raise ValueError(
                f"First sequence step for campaign "
                f"'{assignment.campaign_name}' must be "
                "'first_attempt'."
            )
        # Configure the outreach record for an active
        # campaign. set a lead's status to "outreach",
        # outreach_state to None, next_action to
        # "first_attempt", calculate the due date for
        # the next_action_due and retrieve 
        # the current sequence step ID
        status = "outreach"
        outreach_state = None
        next_action = "first_attempt"
        next_action_due = calculate_due_date(
            first_step["delay_days"]
        )
        current_sequence_step_id = first_step["id"]
    
    # If assignment state of a lead is "amend"
    # set its status to "paused", outreach_state
    # to "amend", next_action to "human_investigation"
    # next_action_due to None and current sequence step ID
    # to None. (In short DO NOT start an automated campaign)
    elif assignment.state == "amend":

        status = "paused"
        outreach_state = "amend"
        next_action = "human_investigation"
        next_action_due = None
        current_sequence_step_id = None
    # If the assignment state is neither "active" nor "amend",
    # raise a ValueError because the state is not recognised
    # by this function.
    else:
        raise ValueError(
            f"Unknown campaign assignment state: "
            f"{assignment.state}"
        )
    # We are now outside the upper if / elif / else block
    # and we check whether a duplicate record already exists,
    # if it does not (None), we create a new outreach record
    if existing is None:
        # we insert these 13 values into their respective columns 
        # each question-mark placeholder corresponds to a value
        # supplied in the Python tuple below.
        cursor.execute(
            """
            INSERT INTO outreach (
                lead_id,
                sending_domain,
                campaign,
                status,
                outreach_state,
                current_sequence_step_id,
                first_contact_date,
                last_contact_date,
                next_action,
                next_action_due,
                notes,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            # Supply the values for the new outreach record.
            # The values must follow the same order as the columns
            # listed in the INSERT statement.
            #
            # Contact dates and notes are initially set to None
            # because no outreach activity has taken place yet.
            # Both created_at and updated_at receive the current
            # timestamp stored in now.
            (
                lead_id,
                assigned_domain,
                assignment.campaign_name,
                status,
                outreach_state,
                current_sequence_step_id,
                None,
                None,
                next_action,
                next_action_due,
                None,
                now,
                now,
            ),
        )
        # Retrieve the ID automatically generated for the
        # newly inserted outreach record.
        # This ID is needed for subsequent enrollment operations.
        outreach_id = cursor.lastrowid
    
    # IF EXISTING IS NOT NONE (the lead alread has an outreach record) 
    else:
        # Retrieve the ID of the existing outreach record.
        # Store it in outreach_id for subsequent operations.
        outreach_id = existing["id"]
        # update the relevant columns of the outreach record
        # Reset first_contact_date and last_contact_date to NULL
        # !!note to self - re-think whether a contact date reset
        # makes sense!!
        cursor.execute(
            """
            UPDATE outreach
            SET
                sending_domain = ?,
                campaign = ?,
                status = ?,
                outreach_state = ?,
                current_sequence_step_id = ?,
                first_contact_date = NULL,
                last_contact_date = NULL,
                next_action = ?,
                next_action_due = ?,
                updated_at = ?
            WHERE lead_id = ?
            """,
            (
                assigned_domain,
                assignment.campaign_name,
                status,
                outreach_state,
                current_sequence_step_id,
                next_action,
                next_action_due,
                now,
                lead_id,
            ),
        )

        # Close any currently open campaign enrollment for this outreach.
        # Mark it as "replaced" so the previous enrollment remains in the
        # history but is no longer considered active.
        # !! Note TO SELF !!:
        # Check how this connects to the "update_lead" functionality.
        # Editing a lead may change its campaign assignment, in which
        # case the existing enrollment may need to be closed and a
        # new enrollment created.
        close_open_enrollment(cursor, outreach_id, "replaced")

    # if campaign assignment is "active", the code
    # calls open_enrollment to insert a new record
    # into campaign_enrollments
    # !! Note TO SELF !!:
    # Check how this connects to the "update_lead" functionality.
    # Editing a lead may change its campaign assignment, in which
    # case the existing enrollment may need to be closed and a
    # new enrollment created.
    if assignment.state == "active":
        open_enrollment(
            cursor,
            outreach_id,
            assignment.campaign_id,
            assignment.sequence_version,
        )
