"""Leads: the companies/people we might contact."""

TABLES = [
    (
        "leads",
        """
        CREATE TABLE leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT,
            country TEXT,
            registered_name TEXT,
            display_name TEXT,
            website TEXT,
            website_normalized TEXT UNIQUE,
            facebook_primary_contact TEXT,
            facebook_company TEXT,
            linkedin_primary_contact TEXT,
            linkedin_company TEXT,
            registered_activity_code TEXT,
            email TEXT,
            primary_phone TEXT,
            secondary_phone TEXT,
            primary_contact TEXT,
            registration_date TEXT,
            company_number TEXT,
            revenue_current_year TEXT,
            profit_current_year TEXT,
            commentary TEXT,
            area TEXT,
            service TEXT,
            website_status TEXT,
            gbp_status TEXT,
            gbp_rating TEXT,
            gbp_review_number TEXT,
            lead_source TEXT,
            date_added TEXT
        )
        """,
    ),
]

INDEXES = []