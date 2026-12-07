import os
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent.parent
load_dotenv(APP_DIR / "config" / ".env")


def build_unsubscribe_url(token, language):
    if not token:
        raise ValueError("Outreach has no unsubscribe token.")

    base_url = os.environ.get("UNSUBSCRIBE_SERVER_URL", "").rstrip("/")

    if not base_url.startswith("https://"):
        raise ValueError("UNSUBSCRIBE_SERVER_URL must start with https://")

    lang = (language or "en").strip().lower()

    return f"{base_url}/u/{token}?lang={lang}"