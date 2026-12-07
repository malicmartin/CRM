import json
import os
import urllib.request
from pathlib import Path
import urllib.error
from dotenv import load_dotenv

from ..helpers.stop_outreach import stop_outreach
from .execution.db_sessions import transaction

APP_DIR = Path(__file__).resolve().parent.parent
load_dotenv(APP_DIR / "config" / ".env")

REQUEST_TIMEOUT_SECONDS = 15


class UnsubscribeSyncError(Exception):
    """The unsubscribe server could not be checked."""


def _fetch_tokens():
    base_url = os.environ.get("UNSUBSCRIBE_SERVER_URL")
    api_key = os.environ.get("UNSUBSCRIBE_API_KEY")

    if not base_url or not api_key:
        raise UnsubscribeSyncError(
            "UNSUBSCRIBE_SERVER_URL and UNSUBSCRIBE_API_KEY "
            "must be set in app/config/.env."
        )

    
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/unsubscribes",
        headers={
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "MartinMalic-Outbound/1.0",
            "Accept": "application/json",
        },
    )


    try:
        with urllib.request.urlopen(
            request,
            timeout=REQUEST_TIMEOUT_SECONDS,
        ) as response:
            payload = json.load(response)

        return [item["token"] for item in payload["unsubscribes"]]

    except urllib.error.HTTPError as exc:
        # The response body may explain why the server denied access.
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except OSError:
            body = "(could not read response body)"

        raise UnsubscribeSyncError(
            f"Unsubscribe server returned HTTP {exc.code}: {body}"
        ) from exc

    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise UnsubscribeSyncError(
            f"Could not read the unsubscribe server: {exc}"
        ) from exc


def sync_unsubscribes():
    """
    Pull every token from the unsubscribe server and stop the matching
    outreach records. Idempotent: tokens that are unknown locally, or
    already unsubscribed, are skipped.

    Raises UnsubscribeSyncError if the server cannot be checked, so the
    caller can abort sending (fail closed).
    """

    tokens = _fetch_tokens()
    stopped = 0

    for token in tokens:

        with transaction() as (conn, cursor):

            cursor.execute(
                """
                SELECT lead_id, status
                FROM outreach
                WHERE unsubscribe_token = ?
                """,
                (token,),
            )

            outreach = cursor.fetchone()

            if outreach is None or outreach["status"] == "unsubscribed":
                continue

            stop_outreach(cursor, outreach["lead_id"], "unsubscribed")

            conn.commit()

        stopped += 1

    return stopped