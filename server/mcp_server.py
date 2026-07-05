"""Minimal MCP-style server exposing tool endpoints for currency, weather, geocoding.
This is intentionally lightweight and self-contained for the exercise.
"""
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import os
from fastapi.responses import JSONResponse

SENTRY_DSN = os.getenv("SENTRY_DSN")
if SENTRY_DSN:
    try:
        import sentry_sdk

        sentry_sdk.init(dsn=SENTRY_DSN)
    except Exception:
        pass
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .currency_tools import convert_currency
from .geocoding_tools import geocode_city
from .weather_tools import get_weather_for_coords
from .api_clients import call_openai_chat, OPENAI_API_KEY
from .db import engine, SessionLocal
from .models import ChatHistory

app = FastAPI(title="MCP Tools Server")

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class CurrencyRequest(BaseModel):
    amount: float
    src: str
    dst: str


class GeocodeRequest(BaseModel):
    city: str


class WeatherRequest(BaseModel):
    lat: float
    lon: float


class ChatRequest(BaseModel):
    user_message: str


@app.on_event("startup")
def on_startup():
    # Create DB tables
    # Import models so they are registered on the metadata
    from . import models  # noqa: F401
    from .db import Base

    Base.metadata.create_all(bind=engine)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logging.exception("HTTPException: %s", exc.detail)
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logging.exception("Unhandled exception: %s", exc)
    return JSONResponse(status_code=500, content={"error": "internal_server_error"})


@app.post("/tools/convert_currency")
async def convert_currency_endpoint(req: CurrencyRequest):
    res = convert_currency(req.amount, req.src, req.dst)
    if res is None:
        raise HTTPException(status_code=404, detail="Conversion rate not available")
    return {"amount": res, "src": req.src.upper(), "dst": req.dst.upper()}


@app.post("/tools/geocode")
async def geocode_endpoint(req: GeocodeRequest):
    result = await geocode_city(req.city)
    if result is None:
        raise HTTPException(status_code=404, detail="City not found")
    return result


@app.post("/tools/weather")
async def weather_endpoint(req: WeatherRequest):
    result = await get_weather_for_coords(req.lat, req.lon)
    if result is None:
        raise HTTPException(status_code=404, detail="Weather data unavailable")
    return result


async def generate_assistant_reply(user_message: str) -> str:
    """Prefer external OpenAI when available, otherwise deterministic local reply."""
    # Try external provider when configured
    if OPENAI_API_KEY:
        sys_prompt = (
            "Eres un asistente que responde en español de forma breve y útil. "
            "Si la pregunta pide convertir monedas, indica el endpoint /tools/convert_currency. "
            "Si pide clima, pide coordenadas. Si pide geocodificación, sugiere /tools/geocode."
        )
        ai = await call_openai_chat(sys_prompt, user_message)
        if ai:
            return ai.strip()

    # Fallback deterministic behavior
    text = user_message.lower()
    if "convert" in text or "currency" in text or "cambiar" in text:
        return "Parece que quieres convertir monedas. Usa el endpoint /tools/convert_currency o el comando 'convert'."
    if "weather" in text or "clima" in text or "temperatur" in text:
        return "Puedo obtener el clima si me das coordenadas. Usa el comando 'weather <lat> <lon>'."
    if "where" in text or "dónde" in text or "ciudad" in text:
        return "Puedo buscar coordenadas por ciudad con 'geocode <city>'."
    return f"Asistente: He recibido tu mensaje: {user_message}"


@app.post("/chat/message")
@app.post("/chat/message")
async def post_chat_message(req: ChatRequest, db: Session = Depends(get_db)):
    assistant = await generate_assistant_reply(req.user_message)
    provider = "openai" if OPENAI_API_KEY else "local"
    record = ChatHistory(user_message=req.user_message, assistant_message=assistant, provider=provider)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "user_message": record.user_message,
        "assistant_message": record.assistant_message,
        "provider": record.provider,
        "created_at": record.created_at.isoformat(),
    }


@app.get("/chat/history")
def get_chat_history(db: Session = Depends(get_db)):
    records = db.query(ChatHistory).order_by(ChatHistory.created_at).all()
    return [
        {
            "id": r.id,
            "user_message": r.user_message,
            "assistant_message": r.assistant_message,
            "provider": r.provider,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]


@app.delete("/chat/history")
def clear_chat_history(db: Session = Depends(get_db)):
    db.query(ChatHistory).delete()
    db.commit()
    return {"status": "ok"}
