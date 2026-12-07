def get_sequence(
    cursor,
    campaign_id,
    sequence_version,
):


    cursor.execute(
        """
        SELECT
            cs.id,
            cs.campaign_id,

            -- Campaign name from the campaigns table.
            c.name AS campaign_name,

            -- Version of this sequence.
            cs.version,

            -- Underlying message-template version.
            cs.base_template_version,

            -- Maximum follow-ups allowed.
            cs.max_follow_ups,

            -- Audit fields.
            cs.created_at,
            cs.updated_at

        FROM campaign_sequences AS cs

        INNER JOIN campaigns AS c
            ON c.id = cs.campaign_id

        WHERE cs.campaign_id = ?
          AND cs.version = ?
        """,
        (
            campaign_id,
            sequence_version,
        ),
    )

    return cursor.fetchone()


def get_sequence_step(
    cursor,
    campaign_id,
    sequence_version,
    step_number,
):


    cursor.execute(
        """
        SELECT
            css.id,

            -- Parent sequence.
            css.campaign_sequence_id,

            -- Position within sequence.
            css.step_number,

            -- Action to execute.
            css.action,

            -- Delivery channel.
            css.channel,

            -- Email subject or messaging title.
            css.subject_en,
            css.subject_sl,

            -- Number of days before execution.
            css.delay_days

        FROM campaign_sequence_steps AS css

        INNER JOIN campaign_sequences AS cs
            ON cs.id = css.campaign_sequence_id

        WHERE cs.campaign_id = ?
          AND cs.version = ?
          AND css.step_number = ?
        """,
        (
            campaign_id,
            sequence_version,
            step_number,
        ),
    )

    return cursor.fetchone()


def get_sequence_by_id(
    cursor,
    sequence_id,
):


    cursor.execute(
        """
        SELECT
            cs.id,
            cs.campaign_id,
            c.name AS campaign_name,
            cs.version,
            cs.base_template_version,
            cs.max_follow_ups,
            cs.created_at,
            cs.updated_at
        FROM campaign_sequences AS cs

        INNER JOIN campaigns AS c
            ON c.id = cs.campaign_id

        WHERE cs.id = ?
        """,
        (sequence_id,),
    )

    return cursor.fetchone()


def get_sequence_step_by_id(
    cursor,
    step_id,
):

    cursor.execute(
        """
        SELECT
            id,
            campaign_sequence_id,
            step_number,
            action,
            channel,
            subject_en,
            subject_sl,
            delay_days
        FROM campaign_sequence_steps
        WHERE id = ?
        """,
        (step_id,),
    )

    return cursor.fetchone()


def get_next_sequence_step(
    cursor,
    campaign_sequence_id,
    current_step_number,
):


    cursor.execute(
        """
        SELECT
            id,
            campaign_sequence_id,
            step_number,
            action,
            channel,
            subject_en,
            subject_sl,
            delay_days

        FROM campaign_sequence_steps

        WHERE campaign_sequence_id = ?
          AND step_number > ?

        -- Ensure the earliest subsequent step
        -- is selected.
        ORDER BY step_number ASC

        -- Return exactly one record:
        -- the immediate next step.
        LIMIT 1
        """,
        (
            campaign_sequence_id,
            current_step_number,
        ),
    )

    return cursor.fetchone()