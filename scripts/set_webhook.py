"""Registra el webhook del bot contra Telegram.

Uso:
    python -m scripts.set_webhook

Requiere que TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET y PUBLIC_BASE_URL
estén en el entorno (o en .env).
"""
import sys

import httpx

from app.config import settings


def main() -> int:
    if not settings.public_base_url:
        print("ERROR: PUBLIC_BASE_URL no está configurada.", file=sys.stderr)
        return 1

    url = f"{settings.public_base_url.rstrip('/')}/webhook/telegram"
    api = f"https://api.telegram.org/bot{settings.telegram_bot_token}/setWebhook"

    r = httpx.post(
        api,
        json={
            "url": url,
            "secret_token": settings.telegram_webhook_secret,
            "allowed_updates": ["message"],
            "drop_pending_updates": True,
        },
        timeout=10.0,
    )
    print("Status:", r.status_code)
    print("Body:", r.text)
    return 0 if r.status_code == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
