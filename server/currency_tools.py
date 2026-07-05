"""Herramientas de divisas.

Incluye `convert_currency` y un intento de obtener tasas desde
ExchangeRate-API cuando esté disponible en el entorno mediante
`EXCHANGE_RATES_API_KEY`.
"""
from typing import Optional
import asyncio

from .api_clients import get_exchange_rates

SAMPLE_RATES = {
    ("USD", "EUR"): 0.92,
    ("EUR", "USD"): 1.09,
    ("USD", "GBP"): 0.78,
}


def _apply_rate(amount: float, rate: float) -> float:
    return round(amount * rate, 4)


def convert_currency(amount: float, src: str, dst: str) -> Optional[float]:
    """Convierte `amount` de `src` a `dst` usando tasas estáticas o ExchangeRate-API.

    Esta función intenta primero usar tasas locales `SAMPLE_RATES`. Si no existe
    la tasa pedida, intentará obtener las tasas desde ExchangeRate-API si la
    clave está en el entorno. Como `get_exchange_rates` es asíncrona, aquí se
    ejecuta de forma sincrónica con `asyncio.run` para compatibilidad con la
    API sincrónica del servidor.
    """
    src = src.upper()
    dst = dst.upper()
    if src == dst:
        return amount
    key = (src, dst)
    rate = SAMPLE_RATES.get(key)
    if rate:
        return _apply_rate(amount, rate)

    # Intentar ExchangeRate-API
    try:
        data = asyncio.run(get_exchange_rates(src))
        if data and "conversion_rates" in data:
            rates = data["conversion_rates"]
            r = rates.get(dst)
            if r:
                return _apply_rate(amount, float(r))
    except Exception:
        return None
    return None
