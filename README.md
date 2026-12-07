# my-emailing-app
My app for outbound email marketing

root/
├── crm.db                         # SQLite database
├── run.py                         # Application entry point
│
├── app/
│   ├── automation/                # Campaign automation / execution engine
│   │   ├── campaign.py
│   │   ├── capacity.py
│   │   ├── due.py
│   │   ├── eligibility.py
│   │   ├── executor.py
│   │   ├── queue.py
│   │   ├── run_emailing_campaign.py
│   │   └── sequence.py
│   │
│   ├── config/                    # Configuration
│   │   ├── .env
│   │   ├── settings.json
│   │   └── settings.py
│   │
│   ├── database_manager/          # DB initialization/connection
│   │   ├── create_db.py
│   │   └── db_connection.py
│   │
│   ├── helpers/                   # Data access / business helpers
│   │   ├── communication_history_data.py
│   │   ├── contact_data.py
│   │   ├── create_lead.py
│   │   ├── dashboard_stats.py
│   │   ├── delete_contact.py
│   │   ├── email_test.py
│   │   ├── lead_to_outreach.py
│   │   ├── leads_data.py
│   │   ├── outreach_data.py
│   │   ├── search_leads.py
│   │   ├── update_contact_lead.py
│   │   └── update_contact_outreach.py
│   │
│   ├── mailer/                    # Email sending
│   │   ├── __init__.py
│   │   └── sender.py
│   │
│   ├── main/                      # Web/UI/application layer
│   │   ├── __init__.py
│   │   ├── add_lead.py
│   │   ├── contact.py
│   │   ├── leads.py
│   │   ├── main.py
│   │   ├── outreach.py
│   │   └── settings.py
│   │
│   ├── static/                    # Frontend assets
│   └── templates/                 # UI templates