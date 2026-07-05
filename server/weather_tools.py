"""Weather tools: requires coordinates to fetch current weather (optional external API).
"""
from typing import Optional

from .api_clients import fetch_weather


async def get_weather_for_coords(lat: float, lon: float) -> dict | None:
    # If external API not configured, return a deterministic placeholder
    result = await fetch_weather(lat, lon)
    if result:
        # Normalize some useful fields
        return {
            "source": "openweathermap",
            "temperature_c": result.get("main", {}).get("temp"),
            "description": result.get("weather", [{}])[0].get("description"),
        }

    # Deterministic placeholder response
    return {"source": "local", "temperature_c": 20.0, "description": "clear sky"}
