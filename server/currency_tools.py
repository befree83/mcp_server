"""Currency conversion tools. Uses fixed sample rates when no external API is provided.
"""
from typing import Optional
import httpx

SAMPLE_RATES = {
    ("USD", "EUR"): 0.92,
    ("EUR", "USD"): 1.09,
    ("USD", "GBP"): 0.78,
}


def convert_currency(amount: float, src: str, dst: str) -> Optional[float]:
    src = src.upper()
    dst = dst.upper()
    if src == dst:
        return amount
    key = (src, dst)
    rate = SAMPLE_RATES.get(key)
    if rate:
        return round(amount * rate, 4)
    # Try external free API (exchangerate.host) as fallback
    try:
        r = httpx.get("https://api.exchangerate.host/convert", params={"from": src, "to": dst, "amount": 1}, timeout=10.0)
        r.raise_for_status()
        data = r.json()
        info = data.get("info") or {}
        rate = info.get("rate")
        if rate:
            return round(amount * float(rate), 4)
    except Exception:
        return None
    return None
