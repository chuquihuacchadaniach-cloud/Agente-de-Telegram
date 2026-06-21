import asyncio
import logging
from collections import deque

from fastapi import FastAPI, Header, HTTPException, Request

from . import llm, sheets, telegram
from .config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s | %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Orbyn Lead Qualifier")

_seen_update_ids: deque[int] = deque(maxlen=1000)
_seen_set: set[int] = set()


def _is_duplicate(update_id: int) -> bool:
    if update_id in _seen_set:
        return True
    if len(_seen_update_ids) == _seen_update_ids.maxlen:
        evicted = _seen_update_ids[0]
        _seen_set.discard(evicted)
    _seen_update_ids.append(update_id)
    _seen_set.add(update_id)
    return False


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/webhook/telegram")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict[str, str]:
    if x_telegram_bot_api_secret_token != settings.telegram_webhook_secret:
        logger.warning("rejected webhook with invalid secret token")
        raise HTTPException(status_code=403, detail="forbidden")

    update = await request.json()
    update_id = update.get("update_id")
    if not isinstance(update_id, int):
        return {"status": "ignored"}
    if _is_duplicate(update_id):
        return {"status": "duplicate"}

    message = update.get("message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()
    user = message.get("from") or {}
    username = user.get("username") or user.get("first_name") or "anon"

    if not isinstance(chat_id, int):
        return {"status": "ignored"}

    if not text:
        await telegram.send_message(
            chat_id,
            "Envíame el lead como <b>texto</b> (sector, número de empleados, país, qué buscan).",
        )
        return {"status": "non_text_ignored"}

    if text.startswith("/start"):
        await telegram.send_message(
            chat_id,
            (
                "👋 Hola, soy el agente de cualificación de leads.\n\n"
                "Envíame los datos de un lead en un mensaje. Ejemplo:\n"
                "<i>\"Consultora de RRHH, 30 empleados, Barcelona, quieren automatizar screening de CVs\"</i>\n\n"
                "Te responderé si cualifica para nuestro ICP y por qué."
            ),
        )
        return {"status": "ok"}

    try:
        result = await asyncio.to_thread(llm.qualify, text)
    except Exception as e:
        logger.error("qualify failed: %s", e, exc_info=True)
        await telegram.send_message(
            chat_id,
            "⚠️ Estoy teniendo problemas para procesar el lead ahora mismo. Prueba en unos segundos.",
        )
        await asyncio.to_thread(
            sheets.log_lead,
            chat_id=chat_id,
            username=username,
            lead_text=text,
            qualified=False,
            reason=f"ERROR: {type(e).__name__}",
            missing_info=["llm_error"],
            model=settings.groq_model,
            latency_ms=0,
        )
        return {"status": "llm_error"}

    reply = llm.format_reply(result)
    await telegram.send_message(chat_id, reply)
    await asyncio.to_thread(
        sheets.log_lead,
        chat_id=chat_id,
        username=username,
        lead_text=text,
        qualified=result.qualified,
        reason=result.reason,
        missing_info=result.missing_info,
        model=result.model,
        latency_ms=result.latency_ms,
    )

    return {"status": "ok"}
