import os
import smtplib
import ssl
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, make_msgid
from pathlib import Path

from dotenv import load_dotenv


APP_DIR = Path(__file__).resolve().parent.parent
load_dotenv(APP_DIR / "config" / ".env")

EMAIL_FROM_NAME = os.environ["EMAIL_FROM_NAME"]
EMAIL_TEST_MODE = os.getenv("EMAIL_TEST_MODE", "true").lower() == "true"

# Public HTTPS endpoint that handles email unsubscribe requests.
UNSUBSCRIBE_URL = os.getenv("UNSUBSCRIBE_URL", "").strip()

SMTP_ACCOUNTS = {
    "english": {
        "host": os.environ["SMTP_HOST_ENGLISH"],
        "port": int(os.environ["SMTP_PORT_ENGLISH"]),
        "username": os.environ["SMTP_USERNAME_ENGLISH"],
        "password": os.environ["SMTP_PASSWORD_ENGLISH"],
        "from_email": os.environ["EMAIL_FROM_ENGLISH"],
    },
    "slovenian": {
        "host": os.environ["SMTP_HOST_SLOVENIAN"],
        "port": int(os.environ["SMTP_PORT_SLOVENIAN"]),
        "username": os.environ["SMTP_USERNAME_SLOVENIAN"],
        "password": os.environ["SMTP_PASSWORD_SLOVENIAN"],
        "from_email": os.environ["EMAIL_FROM_SLOVENIAN"],
    },
}

def _validate_message_id(value: str, label: str) -> None:
    if (
        not value
        or not value.startswith("<")
        or not value.endswith(">")
        or "\r" in value
        or "\n" in value
        or " " in value
    ):
        raise ValueError(f"Invalid {label}.")

def generate_message_id(sending_domain: str) -> str:
    account = SMTP_ACCOUNTS.get(sending_domain)
    domain = (
        account["from_email"].rsplit("@", 1)[-1]
        if account
        else "localhost"
    )
    return make_msgid(domain=domain)


def _decode_response(response) -> str:
    if isinstance(response, bytes):
        return response.decode("utf-8", errors="replace")
    return str(response)


def _validate_unsubscribe_url(unsubscribe_url: str) -> None:
    if (
        not unsubscribe_url
        or not unsubscribe_url.startswith("https://")
        or "\r" in unsubscribe_url
        or "\n" in unsubscribe_url
    ):
        raise ValueError("Invalid unsubscribe URL.")


def send_email(
    *,
    to: str,
    subject: str,
    html_body: str,
    sending_domain: str,
    text_body: str,
    unsubscribe_url: str,
    message_id: str | None = None,
    in_reply_to: str | None = None,
) -> dict:
    
    if not to or not to.strip():
        raise ValueError("Cannot send email without a recipient.")

    if not subject or not subject.strip():
        raise ValueError("Cannot send email without a subject.")

    if "\r" in subject or "\n" in subject:
        raise ValueError("Invalid newline in email subject.")

    if not html_body:
        raise ValueError("Cannot send email without a body.")

    if not text_body or not text_body.strip():
        raise ValueError("Cannot send email without a plain-text body.")

    # Validate before creating or sending the email.
    _validate_unsubscribe_url(unsubscribe_url)

    if message_id:
        _validate_message_id(message_id, "Message-ID")
    if in_reply_to:
        _validate_message_id(in_reply_to, "In-Reply-To")

    account = SMTP_ACCOUNTS.get(sending_domain)

    if account is None:
        return {
            "status": "failed",
            "error": f"Unknown sending domain: {sending_domain!r}",
        }

    email_from = account["from_email"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = str(Header(subject, "utf-8"))
    msg["From"] = formataddr(
        (str(Header(EMAIL_FROM_NAME, "utf-8")), email_from)
    )
    msg["To"] = to
    msg["Message-ID"] = message_id or generate_message_id(sending_domain)

    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to


    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    if EMAIL_TEST_MODE:
        print(f"EMAIL TEST MODE: {sending_domain}")
        print(f"TO: {to}")
        print(f"FROM: {email_from}")
        print(f"SUBJECT: {subject}")
        print(f"LIST-UNSUBSCRIBE: {unsubscribe_url}")
        print("EMAIL NOT SENT")

        return {
            "status": "test",
            "smtp_code": None,
            "smtp_response": "EMAIL_TEST_MODE",
        }

    send_started = False

    try:
        with smtplib.SMTP(
            account["host"],
            account["port"],
            timeout=30,
        ) as server:
            server.ehlo()
            server.starttls(context=ssl.create_default_context())
            server.ehlo()

            server.login(
                account["username"],
                account["password"],
            )

            send_started = True

            refused = server.send_message(
                msg,
                from_addr=email_from,
                to_addrs=[to],
            )

            if refused:
                return {
                    "status": "failed",
                    "smtp_code": None,
                    "smtp_response": "Recipient refused by SMTP server.",
                    "refused_recipients": refused,
                }

            return {
                "status": "accepted",
                "smtp_code": 250,
                "smtp_response": "Message accepted by SMTP server",
            }

    except (
        smtplib.SMTPRecipientsRefused,
        smtplib.SMTPDataError,
    ) as exc:
        return {
            "status": "failed",
            "smtp_code": getattr(exc, "smtp_code", None),
            "smtp_response": _decode_response(
                getattr(exc, "smtp_error", str(exc))
            ),
            "error_type": type(exc).__name__,
        }

    except (smtplib.SMTPException, OSError) as exc:
        return {
            "status": "unknown" if send_started else "failed",
            "smtp_code": getattr(exc, "smtp_code", None),
            "smtp_response": str(exc),
            "error_type": type(exc).__name__,
        }