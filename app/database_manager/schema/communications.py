"""Outbound queue (outbox) and the permanent communication history."""

TABLES = [
    (
        "communication_outbox",
        """
        CREATE TABLE communication_outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            lead_id INTEGER NOT NULL,
            outreach_id INTEGER NOT NULL,
            sequence_step_id INTEGER NOT NULL,

            communication_type TEXT NOT NULL,
            direction TEXT NOT NULL,

            recipient TEXT NOT NULL,
            subject TEXT NOT NULL,
            content TEXT NOT NULL,
            text_content TEXT NOT NULL,

            status TEXT NOT NULL,

            attempt_count INTEGER NOT NULL DEFAULT 0,

            smtp_code INTEGER,
            smtp_response TEXT,
            last_error TEXT,
            message_id TEXT,
            in_reply_to TEXT,

            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            sent_at TEXT,

            FOREIGN KEY (lead_id)
                REFERENCES leads(id)
                ON DELETE CASCADE,

            FOREIGN KEY (outreach_id)
                REFERENCES outreach(id)
                ON DELETE CASCADE,

            FOREIGN KEY (sequence_step_id)
                REFERENCES campaign_sequence_steps(id)
                ON DELETE CASCADE,

            UNIQUE (outreach_id, sequence_step_id)
        )
        """,
    ),
    (
        "communication_history",
        """
        CREATE TABLE communication_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id INTEGER NOT NULL,
            sending_domain TEXT,
            communication_type TEXT NOT NULL,
            direction TEXT NOT NULL,
            subject TEXT,
            content TEXT,
            occurred_at TEXT NOT NULL,
            source TEXT NOT NULL,
            outbox_id INTEGER,
            enrollment_id INTEGER,

            FOREIGN KEY (outbox_id)
                REFERENCES communication_outbox(id)
                ON DELETE SET NULL,

            FOREIGN KEY (enrollment_id)
                REFERENCES campaign_enrollments(id)
                ON DELETE SET NULL,

            FOREIGN KEY (lead_id)
                REFERENCES leads(id)
                ON DELETE CASCADE
        )
        """,
    ),
]

INDEXES = [
    """
    CREATE INDEX idx_communication_outbox_status
    ON communication_outbox(status)
    """,

    """
    CREATE INDEX idx_communication_outbox_lead_id
    ON communication_outbox(lead_id)
    """,

    """
    CREATE INDEX idx_communication_outbox_outreach_id
    ON communication_outbox(outreach_id)
    """,

    """
    CREATE INDEX idx_communication_history_lead_id
    ON communication_history(lead_id)
    """,

    """
    CREATE INDEX idx_communication_history_occurred_at
    ON communication_history(occurred_at)
    """,

    """
    CREATE INDEX idx_communication_history_enrollment_id
    ON communication_history(enrollment_id)
    """,

    """
    CREATE UNIQUE INDEX idx_communication_outbox_message_id
    ON communication_outbox(message_id)
    WHERE message_id IS NOT NULL
    """,
]