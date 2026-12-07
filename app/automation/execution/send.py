import smtplib

from ...mailer.sender import send_email

VALID_SEND_STATUSES = {
    "accepted",
    "failed",
    "unknown",
    "test",
}


def send_email_safely(outbox, sending_domain, unsubscribe_url):

    try:
        result = send_email(
            to=outbox["recipient"],
            subject=outbox["subject"],
            text_body=outbox["text_content"],
            html_body=outbox["content"],
            sending_domain=sending_domain,
            unsubscribe_url=unsubscribe_url,
            message_id=outbox["message_id"],
            in_reply_to=outbox["in_reply_to"],
        )
    except (ValueError, TypeError) as exc:
        # Raised before the message is handed to the server, so nothing was sent.
        return {
            "status": "failed",
            "smtp_code": None,
            "smtp_response": f"Not sent ({type(exc).__name__}): {exc}",
        }    
    except (smtplib.SMTPException, OSError) as exc:
        return {
            "status": "unknown",
            "smtp_code": getattr(exc, "smtp_code", None),
            "smtp_response": (
                f"SMTP outcome could not be confirmed after sender exception "
                f"({type(exc).__name__}): {exc}"
            ),
        }

    if result is None:
        raise ValueError(
            f"Email sender returned no result "
            f"for outbox {outbox['id']}."
        )

    status = result["status"]

    if status not in VALID_SEND_STATUSES:
        raise ValueError(
            f"Unexpected email send status '{status}' "
            f"for outbox {outbox['id']}."
        )

    if status == "test":
        return {
            "status": "failed",
            "smtp_code": None,
            "smtp_response": "EMAIL_TEST_MODE: email was not sent.",
        }

    return result