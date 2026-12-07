from datetime import datetime
from ..database_manager.db_connection import get_db_connection

# update_contact function accepts contact_id
# and form_data as arguments
def update_contact(contact_id, form_data):
    # retrieve the value corresponding to "sending_domain"
    # key from the form_data (dictionary) via get and store
    # it in the sending_domain variable
    sending_domain = form_data.get("sending_domain")
    # validate sending_domain, if it is not a recognized
    # sending domain, raise a ValueError
    if sending_domain not in {"english", "slovenian"}:
        raise ValueError("Invalid sending domain")
    # store the database connection in conn variable
    conn = get_db_connection()
    # try to
    try:
        # create a database cursor
        cursor = conn.cursor()
        # execute an UPDATE in the leads table, the
        # columns listed should receive new values
        cursor.execute(
            """
            UPDATE leads
            SET
                language = ?,
                country = ?,
                registered_name = ?,
                display_name = ?,
                website = ?,
                facebook_primary_contact = ?,
                facebook_company = ?,
                linkedin_primary_contact = ?,
                linkedin_company = ?,
                registered_activity_code = ?,
                email = ?,
                primary_phone = ?,
                secondary_phone = ?,
                primary_contact = ?,
                registration_date = ?,
                company_number = ?,
                revenue_current_year = ?,
                profit_current_year = ?,
                commentary = ?,
                area = ?,
                service = ?,
                website_status = ?,
                gbp_status = ?,
                gbp_rating = ?,
                gbp_review_number = ?,
                lead_source = ?
            WHERE id = ?
            """,
            # the tuple holding the values that correspond to the
            # SQL placeholders, the order is important. 
            (
                form_data.get("language"),
                form_data.get("country"),
                form_data.get("registered_name"),
                form_data.get("display_name"),
                form_data.get("website"),
                form_data.get("facebook_primary_contact"),
                form_data.get("facebook_company"),
                form_data.get("linkedin_primary_contact"),
                form_data.get("linkedin_company"),
                form_data.get("registered_activity_code"),
                form_data.get("email"),
                form_data.get("primary_phone"),
                form_data.get("secondary_phone"),
                form_data.get("primary_contact"),
                form_data.get("registration_date"),
                form_data.get("company_number"),
                form_data.get("revenue_current_year"),
                form_data.get("profit_current_year"),
                form_data.get("commentary"),
                form_data.get("area"),
                form_data.get("service"),
                form_data.get("website_status"),
                form_data.get("gbp_status"),
                form_data.get("gbp_rating"),
                form_data.get("gbp_review_number"),
                form_data.get("lead_source"),
                contact_id,
            ),
        )
        # after updating the leads table, we generate a current datetime
        # object as an ISO formatted string, 
        # including seconds (but not microseconds)
        # we store the result in updated_at variable
        updated_at = datetime.now().isoformat(timespec="seconds")
        # then we update outreach table for a record
        # that we assume exists (this is an update operation)
        cursor.execute(
            """
            UPDATE outreach
            SET
                sending_domain = ?,
                campaign = ?,
                status = ?,
                outreach_state = ?,
                first_contact_date = ?,
                last_contact_date = ?,
                next_action = ?,
                next_action_due = ?,
                notes = ?,
                updated_at = ?
            WHERE lead_id = ?
            """,
            (
                sending_domain,
                form_data.get("campaign"),
                form_data.get("status"),
                form_data.get("outreach_state"),
                form_data.get("first_contact_date"),
                form_data.get("last_contact_date"),
                form_data.get("next_action"),
                form_data.get("next_action_due"),
                form_data.get("notes"),
                updated_at,
                contact_id,
            ),
        )
        # the changes to the leads and outreach tables get committed
        conn.commit()
    # if there is an exception,
    except Exception:
        # we roll back the changes and raise an error
        conn.rollback()
        raise
    # regardless of the outcome, 
    finally:
        # the connection is closed
        conn.close()