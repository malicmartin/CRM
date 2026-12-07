from .email_action import prepare_email_action

EMAIL_ACTIONS = {
    "first_attempt",
    "automated_follow_up",
    "last_follow_up",
}

def prepare_action(
    *,
    lead,
    sequence,
    step,
    unsubscribe_url,
):

    action = step["action"]

    if action in EMAIL_ACTIONS:
        return prepare_email_action(
            lead=lead,
            sequence=sequence,
            step=step,
            unsubscribe_url=unsubscribe_url,
        )

    raise ValueError(
        f"Unsupported automated action: '{action}'."
    )