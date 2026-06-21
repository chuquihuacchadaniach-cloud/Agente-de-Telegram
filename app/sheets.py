import json
import logging
from datetime import datetime, timezone
from typing import Any

import gspread
from google.oauth2.service_account import Credentials

from .config import settings

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

HEADERS = [
    "timestamp_utc",
    "chat_id",
    "username",
    "lead_text",
    "qualified",
    "reason",
    "missing_info",
    "model",
    "latency_ms",
]


_worksheet: Any | None = None


def _get_worksheet() -> Any:
    global _worksheet
    if _worksheet is not None:
        return _worksheet

    if settings.google_credentials_json_path:
        with open(settings.google_credentials_json_path, "r", encoding="utf-8") as f:
            creds_info = json.load(f)
    elif settings.google_credentials_json:
        creds_info = json.loads(settings.google_credentials_json)
    else:
        raise RuntimeError("Set GOOGLE_CREDENTIALS_JSON or GOOGLE_CREDENTIALS_JSON_PATH")
    creds = Credentials.from_service_account_info(creds_info, scopes=SCOPES)
    client = gspread.authorize(creds)
    sh = client.open_by_key(settings.google_sheet_id)
    ws = sh.sheet1

    existing = ws.row_values(1)
    if existing != HEADERS:
        if not existing:
            ws.append_row(HEADERS)
        else:
            logger.warning("sheet header mismatch (have=%s expected=%s) — not overwriting", existing, HEADERS)

    _worksheet = ws
    return ws


def log_lead(
    *,
    chat_id: int,
    username: str,
    lead_text: str,
    qualified: bool,
    reason: str,
    missing_info: list[str],
    model: str,
    latency_ms: int,
) -> None:
    """Append a row to the Sheet. Failures are logged but never raised."""
    try:
        ws = _get_worksheet()
        ws.append_row(
            [
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                str(chat_id),
                username,
                lead_text,
                "TRUE" if qualified else "FALSE",
                reason,
                ", ".join(missing_info),
                model,
                latency_ms,
            ],
            value_input_option="USER_ENTERED",
        )
    except Exception as e:
        logger.error("sheets append_row failed: %s", e, exc_info=True)
