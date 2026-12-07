from datetime import date
from ..helpers.website_normalizer import normalize_website

def create_lead(cursor, form_data):
    # Get today's date in ISO format (YYYY-MM-DD).
    # This represents the date when the lead is added to the database.
    date_added = date.today().isoformat()

    # Extract the original website submitted through the HTML form.
    website = form_data.get("website")
    # Normalize the website and assign the result to website_normalized
    website_normalized = normalize_website(website)

    # Insert the new lead into the leads table.
    # Each column corresponds to a value supplied below.
    cursor.execute(
        """
        INSERT INTO leads (
            language,
            country,
            registered_name,
            display_name,
            website,
            website_normalized,
            facebook_primary_contact,
            facebook_company,
            linkedin_primary_contact,
            linkedin_company,
            registered_activity_code,
            email,
            primary_phone,
            secondary_phone,
            primary_contact,
            registration_date,
            company_number,
            revenue_current_year,
            profit_current_year,
            commentary,
            area,
            service,
            website_status,
            gbp_status,
            gbp_rating,
            gbp_review_number,
            lead_source,
            date_added
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?
        )
        """,
        (
            form_data.get("language"),
            form_data.get("country"),
            form_data.get("registered_name"),
            form_data.get("display_name"),
            website,
            website_normalized,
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
            date_added,
        ),
    )
    # returns last row id (integer)
    return cursor.lastrowid