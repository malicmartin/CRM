
"""Outreach (current state per lead) and campaign enrollment history."""

TABLES = [
    (
        "outreach",
        """
        CREATE TABLE outreach (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id INTEGER NOT NULL UNIQUE,
            sending_domain TEXT,
            campaign TEXT,
            current_sequence_step_id INTEGER,
            status TEXT,
            outreach_state TEXT,
            first_contact_date TEXT,
            last_contact_date TEXT,
            next_action TEXT,
            next_action_due TEXT,
            notes TEXT,
            created_at TEXT,
            updated_at TEXT,
            unsubscribe_token TEXT,
            FOREIGN KEY (lead_id)
                REFERENCES leads(id)
                ON DELETE CASCADE,
            FOREIGN KEY (current_sequence_step_id)
                REFERENCES campaign_sequence_steps(id)
                ON DELETE SET NULL
        )
        """,
    ),
    (
        "campaign_enrollments",
        """
        CREATE TABLE campaign_enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            outreach_id INTEGER NOT NULL,
            campaign_id INTEGER NOT NULL,
            sequence_version INTEGER NOT NULL,

            enrolled_at TEXT NOT NULL,
            ended_at TEXT,
            end_reason TEXT
                CHECK (
                    end_reason IN (
                        'replaced',
                        'completed',
                        'cancelled'
                    )
                ),

            -- An enrollment is either open (both NULL) or closed (both set)
            CHECK ((ended_at IS NULL) = (end_reason IS NULL)),

            FOREIGN KEY (outreach_id)
                REFERENCES outreach(id)
                ON DELETE CASCADE,

            -- RESTRICT: never lose history by deleting a campaign
            FOREIGN KEY (campaign_id)
                REFERENCES campaigns(id)
                ON DELETE RESTRICT
        )
        """,
    ),
]

UNSUBSCRIBE_TOKEN_INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_outreach_unsubscribe_token
ON outreach(unsubscribe_token)
"""

UNSUBSCRIBE_TOKEN_TRIGGER = """
CREATE TRIGGER IF NOT EXISTS trg_outreach_unsubscribe_token
AFTER INSERT ON outreach
WHEN NEW.unsubscribe_token IS NULL
BEGIN
    UPDATE outreach
    SET unsubscribe_token = lower(hex(randomblob(16)))
    WHERE id = NEW.id;
END
"""

INDEXES = [
    """
    CREATE INDEX idx_outreach_current_sequence_step_id
    ON outreach(current_sequence_step_id)
    """,

    # An outreach can have only one open enrollment at any time.
    """
    CREATE UNIQUE INDEX idx_campaign_enrollments_one_open
    ON campaign_enrollments(outreach_id)
    WHERE ended_at IS NULL
    """,

    """
    CREATE INDEX idx_campaign_enrollments_outreach_campaign
    ON campaign_enrollments(outreach_id, campaign_id)
    """,

    UNSUBSCRIBE_TOKEN_INDEX,
    UNSUBSCRIBE_TOKEN_TRIGGER,
]
