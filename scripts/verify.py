"""Script de verificación end-to-end (sin Telegram).

Llama al LLM con 2 leads y escribe ambos en la Google Sheet.
Si esto funciona, Telegram + Railway es solo conectar cables.

Uso: python -m scripts.verify
"""
from app import llm, sheets

CASES = [
    "Consultora de RRHH, 30 empleados, Barcelona, queremos automatizar el screening de CVs con IA",
    "Fábrica de muebles en México con 80 empleados, quieren IA en producción",
]


def main() -> int:
    for i, text in enumerate(CASES, 1):
        print(f"\n=== Caso {i} ===")
        print(f"Lead: {text}")
        result = llm.qualify(text)
        print(f"Cualificado: {result.qualified}")
        print(f"Motivo: {result.reason}")
        print(f"Missing: {result.missing_info}")
        print(f"Latencia: {result.latency_ms} ms")

        sheets.log_lead(
            chat_id=0,
            username="verify-script",
            lead_text=text,
            qualified=result.qualified,
            reason=result.reason,
            missing_info=result.missing_info,
            model=result.model,
            latency_ms=result.latency_ms,
        )
        print("-> Logueado en Sheet")

    print("\n[OK] Verificacion completa. Revisa la Sheet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
