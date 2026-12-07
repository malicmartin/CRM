"""Manual and sequence-generated tasks for the human (you)."""

TABLES = [
    (
        "human_tasks",
        """
        CREATE TABLE human_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            outreach_id INTEGER NOT NULL,
            lead_id INTEGER NOT NULL,

            task_type TEXT NOT NULL
                CHECK (
                    task_type IN (
                        'call',
                        'email',
                        'meeting',
                        'investigation'
                    )
                ),

            source TEXT NOT NULL DEFAULT 'manual'
                CHECK (source IN ('manual', 'sequence')),

            sequence_step_id INTEGER,

            -- Server-local time, 'YYYY-MM-DD HH:MM'
            due_at TEXT NOT NULL,

            subject TEXT NOT NULL,
            message TEXT,

            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (
                    status IN (
                        'pending',
                        'completed',
                        'cancelled'
                    )
                ),

            completed_at TEXT,
            communication_id INTEGER,

            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,

            FOREIGN KEY (outreach_id)
                REFERENCES outreach(id)
                ON DELETE CASCADE,

            FOREIGN KEY (lead_id)
                REFERENCES leads(id)
                ON DELETE CASCADE,

            FOREIGN KEY (communication_id)
                REFERENCES communication_history(id)
                ON DELETE SET NULL,

            FOREIGN KEY (sequence_step_id)
                REFERENCES campaign_sequence_steps(id)
                ON DELETE SET NULL
        )
        """,
    ),
]

INDEXES = [
    """
    CREATE INDEX idx_human_tasks_status_due_at
    ON human_tasks(status, due_at)
    """,

    """
    CREATE INDEX idx_human_tasks_outreach_id
    ON human_tasks(outreach_id)
    """,

    """
    CREATE INDEX idx_human_tasks_lead_id
    ON human_tasks(lead_id)
    """,

    """
    CREATE UNIQUE INDEX idx_human_tasks_open_sequence_step
    ON human_tasks(outreach_id, sequence_step_id)
    WHERE sequence_step_id IS NOT NULL
      AND status = 'pending'
    """,
]