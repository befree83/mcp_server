"""Geocoding tools: city -> coordinates. Uses Nominatim-like service if available.
"""
from typing import Optional
import httpx


async def geocode_city(city: str) -> Optional[dict]:
    # Use Nominatim public API as a fallback. Keep this optional.
    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": city, "format": "json", "limit": 1}
        async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "startup-mvp/1.0"}) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()
            if not data:
                return None
            item = data[0]
            return {"lat": float(item["lat"]), "lon": float(item["lon"]), "display_name": item.get("display_name")}
    except Exception:
        return None
