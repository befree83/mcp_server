"""Clientes HTTP para servicios externos requeridos por el enunciado.

Se priorizan las APIs solicitadas: ExchangeRate-API para divisas y Open-Meteo
para geocodificación y clima. Si no hay clave/configuración disponible, las
funciones retornan None o valores deterministas cuando procede.
"""
from typing import Optional
import os

import httpx

EXCHANGE_API_KEY = os.getenv("EXCHANGE_RATES_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


async def fetch_json(url: str, params: dict | None = None, headers: dict | None = None) -> Optional[dict]:
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.get(url, params=params, headers=headers)
            r.raise_for_status()
            return r.json()
    except Exception:
        return None


async def get_exchange_rates(base: str = "USD") -> Optional[dict]:
    """Llama a ExchangeRate-API para obtener tipos de cambio.

    Requiere `EXCHANGE_RATES_API_KEY` en el entorno. Si no está presente,
    devuelve None.
    """
    if not EXCHANGE_API_KEY:
        return None
    url = f"https://v6.exchangerate-api.com/v6/{EXCHANGE_API_KEY}/latest/{base}"
    return await fetch_json(url)


async def geocode_open_meteo(city: str) -> Optional[dict]:
    """Usa la API de geocodificación de Open-Meteo.

    Endpoint: https://geocoding-api.open-meteo.com/v1/search
    """
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city, "count": 1}
    data = await fetch_json(url, params=params)
    if not data or "results" not in data or not data["results"]:
        return None
    r = data["results"][0]
    return {"lat": r.get("latitude"), "lon": r.get("longitude"), "name": r.get("name"), "country": r.get("country")}


async def fetch_open_meteo_weather(lat: float, lon: float) -> Optional[dict]:
    """Obtiene estado meteorológico actual mediante Open-Meteo.

    Endpoint: https://api.open-meteo.com/v1/forecast?current_weather=true
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {"latitude": lat, "longitude": lon, "current_weather": True, "timezone": "UTC"}
    return await fetch_json(url, params=params)


async def fetch_open_meteo_forecast(lat: float, lon: float, days: int = 3) -> Optional[dict]:
    """Obtiene pronóstico con Open-Meteo para varios días.

    Devuelve el bloque `daily` cuando esté disponible.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "UTC",
        "forecast_days": days,
    }
    return await fetch_json(url, params=params)


async def call_openai_chat(system_prompt: str, user_message: str) -> Optional[str]:
    """Llamada simple a la API de OpenAI si `OPENAI_API_KEY` está configurada.

    Nota: esta función es un helper no especializado; la orquestación MCP se
    implementa por separado en el cliente.
    """
    if not OPENAI_API_KEY:
        return None
    import os
    import httpx

    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}],
        "max_tokens": 300,
        "temperature": 0.0,
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            return data.get("choices", [])[0].get("message", {}).get("content")
    except Exception:
        return None
