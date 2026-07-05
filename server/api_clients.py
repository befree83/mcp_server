"""Simple API clients used by server tools. Keep external calls optional and pluggable.
"""
from typing import Optional
import os

import httpx

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEOCODING_USER_AGENT = "startup-mvp-geocoder/1.0"


async def fetch_json(url: str, params: dict | None = None) -> Optional[dict]:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            return r.json()
    except Exception:
        return None


async def reverse_geocode(lat: float, lon: float) -> Optional[dict]:
    # Placeholder for reverse geocode via external API
    return {"lat": lat, "lon": lon}


async def fetch_weather(lat: float, lon: float) -> Optional[dict]:
    if not OPENWEATHER_API_KEY:
        return None
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"lat": lat, "lon": lon, "appid": OPENWEATHER_API_KEY, "units": "metric"}
    return await fetch_json(url, params)


async def call_openai_chat(system_prompt: str, user_message: str) -> Optional[str]:
    """Call OpenAI Chat Completions REST API if API key is available."""
    if not OPENAI_API_KEY:
        return None
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "max_tokens": 300,
        "temperature": 0.0,
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            return data.get("choices", [])[0].get("message", {}).get("content")
    except Exception:
        return None
