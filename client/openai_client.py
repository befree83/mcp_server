"""Client OpenAI wrapper that can call local MCP server or OpenAI directly.
"""
import os
from typing import Optional

import httpx

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000")


async def call_mcp_convert(amount: float, src: str, dst: str) -> Optional[dict]:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{MCP_SERVER_URL}/tools/convert_currency", json={"amount": amount, "src": src, "dst": dst})
        if r.status_code == 200:
            return r.json()
        return None


async def call_mcp_geocode(city: str) -> Optional[dict]:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{MCP_SERVER_URL}/tools/geocode", json={"city": city})
        if r.status_code == 200:
            return r.json()
        return None


async def call_mcp_rates(base: str) -> Optional[dict]:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{MCP_SERVER_URL}/tools/get_exchange_rates", json={"base": base})
        if r.status_code == 200:
            return r.json()
        return None


async def call_mcp_forecast(lat: float, lon: float, days: int = 3) -> Optional[dict]:
    async with httpx.AsyncClient() as client:
        r = await client.post(
            f"{MCP_SERVER_URL}/tools/get_weather_forecast",
            json={"lat": lat, "lon": lon, "days": days},
        )
        if r.status_code == 200:
            return r.json()
        return None


async def call_mcp_weather(lat: float, lon: float) -> Optional[dict]:
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{MCP_SERVER_URL}/tools/weather", json={"lat": lat, "lon": lon})
        if r.status_code == 200:
            return r.json()
        return None
