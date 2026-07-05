"""Official MCP server with FastMCP and a lightweight FastAPI tool wrapper."""
import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastmcp import FastMCP

from .api_clients import (
    get_exchange_rates,
    geocode_open_meteo,
    fetch_open_meteo_forecast,
    fetch_open_meteo_weather,
)
from .currency_tools import convert_currency
from .geocoding_tools import geocode_city
from .weather_tools import get_weather_for_coords

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Startup MCP Tools Server")

# CORS configuration
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*")
if allowed_origins:
    origins = [o.strip() for o in allowed_origins.split(",")] if allowed_origins != "*" else ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Mount UI static files if present
ui_path = Path(__file__).parent.parent / "ui"
if ui_path.exists():
    app.mount("/ui", StaticFiles(directory=str(ui_path)), name="ui")


class CurrencyRequest(BaseModel):
    amount: float
    src: str
    dst: str


class ExchangeRatesRequest(BaseModel):
    base: str


class CurrentWeatherRequest(BaseModel):
    lat: float
    lon: float


class ForecastRequest(BaseModel):
    lat: float
    lon: float
    days: int = 3


class GeocodeRequest(BaseModel):
    city: str


class WeatherRequest(BaseModel):
    lat: float
    lon: float


@app.get("/")
def root():
    return {"status": "ok", "mcp_endpoint": "/mcp"}


@app.post("/tools/convert_currency")
async def convert_currency_endpoint(req: CurrencyRequest):
    result = convert_currency(req.amount, req.src, req.dst)
    if result is None:
        raise HTTPException(status_code=404, detail="Conversion rate not available")
    return {"amount": result, "src": req.src.upper(), "dst": req.dst.upper()}


@app.post("/tools/get_exchange_rates")
async def get_exchange_rates_endpoint(req: ExchangeRatesRequest):
    data = await get_exchange_rates(req.base.upper())
    if not data:
        raise HTTPException(status_code=404, detail="Exchange rates not available")
    return data


@app.post("/tools/geocode")
async def geocode_endpoint(req: GeocodeRequest):
    result = await geocode_open_meteo(req.city)
    if not result:
        result = await geocode_city(req.city)
    if not result:
        raise HTTPException(status_code=404, detail="City not found")
    return result


@app.post("/tools/get_current_weather")
async def get_current_weather_endpoint(req: CurrentWeatherRequest):
    raw = await fetch_open_meteo_weather(req.lat, req.lon)
    if not raw or "current_weather" not in raw:
        raise HTTPException(status_code=404, detail="Current weather not available")
    cur = raw["current_weather"]
    return {
        "source": "open-meteo",
        "temperature_c": cur.get("temperature"),
        "windspeed": cur.get("windspeed"),
        "weather_code": cur.get("weathercode"),
    }


@app.post("/tools/get_weather_forecast")
async def get_weather_forecast_endpoint(req: ForecastRequest):
    raw = await fetch_open_meteo_forecast(req.lat, req.lon, days=req.days)
    if not raw or "daily" not in raw:
        raise HTTPException(status_code=404, detail="Forecast not available")
    return {"source": "open-meteo", "daily": raw.get("daily")}


@app.post("/tools/weather")
async def weather_endpoint(req: WeatherRequest):
    raw = await fetch_open_meteo_weather(req.lat, req.lon)
    if raw and raw.get("current_weather"):
        cur = raw["current_weather"]
        return {
            "source": "open-meteo",
            "temperature_c": cur.get("temperature"),
            "windspeed": cur.get("windspeed"),
            "weather_code": cur.get("weathercode"),
        }
    result = await get_weather_for_coords(req.lat, req.lon)
    if result is None:
        raise HTTPException(status_code=404, detail="Weather data unavailable")
    return result


# Official MCP server mounted under /mcp with FastMCP tool definitions.
mcp_app = FastMCP("StartupMCP")
app.mount("/mcp", mcp_app.http_app(path="/", json_response=True, stateless_http=True))


@mcp_app.tool(name="convert_currency")
async def convert_currency_tool(amount: float, src: str, dst: str) -> dict:
    result = convert_currency(amount, src, dst)
    return {"amount": result, "src": src.upper(), "dst": dst.upper()} if result is not None else {"error": "Conversion rate not available"}


@mcp_app.tool(name="get_exchange_rates")
async def get_exchange_rates_tool(base: str) -> dict:
    result = await get_exchange_rates(base.upper())
    return result or {"error": "Exchange rates not available"}


@mcp_app.tool(name="geocode_city")
async def geocode_city_tool(city: str) -> dict:
    result = await geocode_open_meteo(city)
    if not result:
        result = await geocode_city(city)
    return result or {"error": "City not found"}


@mcp_app.tool(name="get_current_weather")
async def get_current_weather_tool(lat: float, lon: float) -> dict:
    result = await fetch_open_meteo_weather(lat, lon)
    if result and result.get("current_weather"):
        cur = result["current_weather"]
        return {
            "source": "open-meteo",
            "temperature_c": cur.get("temperature"),
            "windspeed": cur.get("windspeed"),
            "weather_code": cur.get("weathercode"),
        }
    return {"error": "Current weather not available"}


@mcp_app.tool(name="get_weather_forecast")
async def get_weather_forecast_tool(lat: float, lon: float, days: int = 3) -> dict:
    result = await fetch_open_meteo_forecast(lat, lon, days=days)
    if not result or "daily" not in result:
        return {"error": "Forecast not available"}
    return {"source": "open-meteo", "daily": result.get("daily")}
