
from ..mailer.email_renderer import render_email

def prepare_email_action(
    *,
    lead,
    sequence,
    step,
    unsubscribe_url,
):

    recipient = lead["email"]

    if not recipient:

        raise ValueError(
            f"Lead {lead['id']} has no email address."
        )

    language = lead["language"]

    if language == "sl":
        subject = step["subject_sl"]
    elif language == "en":
        subject = step["subject_en"]
    else:

        raise ValueError(
            f"Lead {lead['id']} has unsupported language: "
            f"'{language}'."
        )

    if not subject:
        raise ValueError(
            f"Sequence step {step['id']} has no email subject."
        )

    rendered_email = render_email(
        lead=lead,
        sequence=sequence,
        step=step,
        unsubscribe_url=unsubscribe_url,
    )

    html_body = rendered_email["html_body"]
    text_body = rendered_email["text_body"]

    if not html_body or not text_body:
        raise ValueError(
            f"Email rendering returned an empty body for "
            f"sequence step {step['id']}."
        )

    return {
        "communication_type": "email",
        "direction": "outbound",
        "recipient": recipient,
        "subject": subject,
        "content": html_body,
        "text_content": text_body,
        "source": "automation",
    }
