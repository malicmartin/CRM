from dataclasses import dataclass

# a read-only data container
# (a Python dataclass), used
# to package and pass around
# information about a lead's
# assignment to a campaign
@dataclass(frozen=True)
class CampaignAssignment:

    campaign_id: int | None
    campaign_name: str | None
    sequence_version: int | None
    state: str


def _is_empty(value) -> bool:
# This function checks whether a value is empty / None.
    return value is None or str(value).strip() == ""


def determine_campaign(cursor, lead_id: int) -> CampaignAssignment:
    # Find the lead whose ID matches the ID 
    # I just received from create_lead(), 
    # and retrieve these five fields.
    cursor.execute(
        """
        SELECT
            website_status,
            gbp_status,
            facebook_company,
            website,
            service
        FROM leads
        WHERE id = ?
        """,
        (lead_id,),
    )
    # as per our db_connection setup
    # cursor.fetchone() is returned
    # as a sqlite3.Row, which can be
    # accessed as a dictionary
    lead = cursor.fetchone()

    # if lead is None we raise a RuntimeError
    if lead is None:
        raise RuntimeError(
            f"Database integrity error: lead {lead_id} not found."
        )

    # Unpack the 5 row values in column order into individual variables,
    # via the tuple unpacking
    website_status, gbp_status, facebook_company, website, service = lead

    # Normalize the service value, by removing whitespace and making it
    # lowercase (if service does not have a value, we assign None to the
    # variable)
    service = (
        service.strip().lower()
        if service
        else None
    )

    # if service is estate agents, campaign_name is
    # assigned "estate_agents"
    if service == "estate agents":
        campaign_name = "estate_agents"
    else: # otherwise we start to normalize
        # website_status
        website_status = (
            website_status.strip().lower()
            if website_status
            else None
        )
        # and gbp_status
        gbp_status = (
            gbp_status.strip().lower()
            if gbp_status
            else None
        )
        # Checks whether the record has a facebook
        # (returns a boolean)
        facebook_empty = _is_empty(facebook_company)
        # the same applies to a website check
        website_empty = _is_empty(website)

        if (
            website_status == "none"
            and facebook_empty
        ):  # a lead without a facebook
            # and a website is assigned 
            # to the "no_online_visibility" campaign
            campaign_name = "no_online_visibility"
            # a lead with a facebook, but no
            # website
        elif (
            website_status == "none"
            and not facebook_empty
        ):  # is assigned to "socials_only"
            campaign_name = "socials_only"
            # a lead with a website and a
            # website_status as "weak"
            
        elif (
            website_status == "weak"
            and not website_empty
        ):  # is enroled into "untapped_website"
            # campaign
            campaign_name = "untapped_website"
            # leads not falling into any of these
            # is assigned with an "amend" state
        else:
            return CampaignAssignment(
                campaign_id=None,
                campaign_name=None,
                sequence_version=None,
                state="amend",
            )

    # Find the campaign with this name, 
    # provided that it is currently active, 
    # and return its database ID and current sequence version.
    cursor.execute(
        """
        SELECT
            id,
            current_sequence_version
        FROM campaigns
        WHERE name = ?
          AND active = 1
        """,
        (campaign_name,),
    )
    # reads the first row from the SQL query
    # and stores it in campaign, it will be
    # either sqlite.Row or None
    campaign = cursor.fetchone()

    # if no active campaign exists,
    # the record is assigned with an "amend"
    # state, while the campaign_name is
    # preserved, so that it's known, which
    # campaign the record was supposed to be
    # assigned to
    if campaign is None:
        return CampaignAssignment(
            campaign_id=None,
            campaign_name=campaign_name,
            sequence_version=None,
            state="amend",
        )

    # campaign (a tuple) is assigned with the values
    # of campaign_id and sequence version
    # via tuple unpacking
    campaign_id, sequence_version = campaign

    # a check is made, to see whether a campaign
    # has a particular sequence_version
    cursor.execute(
        """
        SELECT id
        FROM campaign_sequences
        WHERE campaign_id = ?
          AND version = ?
        """,
        (campaign_id, sequence_version),
    )
    # we return the result of the SQL query
    sequence = cursor.fetchone()

    # if the sequence does not exist, the
    # record is assigned with an "amend"
    # state
    if sequence is None:
        return CampaignAssignment(
            campaign_id=None,
            campaign_name=campaign_name,
            sequence_version=None,
            state="amend",
        )

    # All checks passed: a campaign is selected, 
    # exists, is active, and matches
    # the required sequence version. 
    # Return the assignment object with state="active".
    return CampaignAssignment(
        campaign_id=campaign_id,
        campaign_name=campaign_name,
        sequence_version=sequence_version,
        state="active",
    )

# get_campaign_assignment looks up an already-selected campaign by name,
# verifies that it is active, and has a valid sequence before
# returning its campaign assignment details

# it accepts the cursor and campaign_name (expected to be a string) 
# as arguments, it's hinted that the function returns
# a CampaignAssignment dataclass object
def get_campaign_assignment(
    cursor,
    campaign_name: str
) -> CampaignAssignment:
    # the cursor will execute the query to
    # retrieve two columns from campaigns
    # id and current_sequence_version for
    # an active campaign whose name matches the
    # value we provide
    cursor.execute(
        """
        SELECT
            id,
            current_sequence_version
        FROM campaigns
        WHERE name = ?
          AND active = 1
        """,
        (campaign_name,),
    )
    # the retrieved row (or None) is stored in campaign 
    campaign = cursor.fetchone()


    # if it is None, a ValueError is raised with details
    if campaign is None:
        raise ValueError(
            f"Active campaign not found: {campaign_name}"
        )

    # Extract the campaign's database ID and current
    # sequence version from the returned database row.
    campaign_id = campaign["id"]
    sequence_version = campaign[
        "current_sequence_version"
    ]

    # Check whether the campaign's sequence exists
    # by looking for it in the database
    cursor.execute(
        """
        SELECT id
        FROM campaign_sequences
        WHERE campaign_id = ?
          AND version = ?
        """,
        (campaign_id, sequence_version),
    )
    # storing the retrieved row (or None) in the variable
    sequence = cursor.fetchone()

    # then validating its existence or flagging the ValueError
    if sequence is None:
        raise ValueError(
            f"No sequence version {sequence_version} "
            f"exists for campaign {campaign_name}"
        )
    # Return the completed assignment, setting its state
    # to "active" because all validation checks passed.
    return CampaignAssignment(
        campaign_id=campaign_id,
        campaign_name=campaign_name,
        sequence_version=sequence_version,
        state="active",
    )