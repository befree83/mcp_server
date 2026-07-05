"""Weather tools: requires coordinates to fetch current weather (optional external API).
"""
from typing import Optional

from .api_clients import fetch_open_meteo_weather


async def get_weather_for_coords(lat: float, lon: float) -> dict | None:
    # Prefer Open-Meteo current weather when available.
    result = await fetch_open_meteo_weather(lat, lon)
    if result and result.get("current_weather"):
        cur = result["current_weather"]
        return {
            "source": "open-meteo",
            "temperature_c": cur.get("temperature"),
            "windspeed": cur.get("windspeed"),
            "weather_code": cur.get("weathercode"),
        }

    # Deterministic placeholder response when no external weather is available.
    return {"source": "local", "temperature_c": 20.0, "description": "clear sky"}
