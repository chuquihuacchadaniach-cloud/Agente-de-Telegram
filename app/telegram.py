import logging

import httpx

from .config import settings

logger = logging.getLogger(__name__)

API_BASE = f"https://api.telegram.org/bot{settings.telegram_bot_token}"


async def send_message(chat_id: int, text: str, parse_mode: str = "HTML") -> None:
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.post(
                f"{API_BASE}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": parse_mode},
            )
            r.raise_for_status()
        except httpx.HTTPError as e:
            logger.error("telegram sendMessage failed: %s", e)
