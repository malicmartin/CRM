"""Campaigns, their versioned sequences, and the steps of each sequence."""

TABLES = [
    (
        "campaigns",
        """
        CREATE TABLE campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            current_sequence_version INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """,
    ),
    (
        "campaign_sequences",
        """
        CREATE TABLE campaign_sequences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_id INTEGER NOT NULL,
            version INTEGER NOT NULL,
            base_template_version INTEGER NOT NULL,
            max_follow_ups INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE (campaign_id, version),
            FOREIGN KEY (campaign_id)
                REFERENCES campaigns(id)
                ON DELETE CASCADE
        )
        """,
    ),
    (
        "campaign_sequence_steps",
        """
        CREATE TABLE campaign_sequence_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            campaign_sequence_id INTEGER NOT NULL,
            step_number INTEGER NOT NULL,
            action TEXT NOT NULL,
            channel TEXT NOT NULL,
            subject_en TEXT,
            subject_sl TEXT,
            delay_days INTEGER,
            UNIQUE (campaign_sequence_id, step_number),
            FOREIGN KEY (campaign_sequence_id)
                REFERENCES campaign_sequences(id)
                ON DELETE CASCADE
        )
        """,
    ),
]

INDEXES = []