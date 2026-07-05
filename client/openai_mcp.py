"""MCP-aware OpenAI client using the modern OpenAI Responses API."""
import json
import os
from typing import Any, Optional

import openai
from openai.types.responses.tool import Mcp
import httpx

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
MCP_SERVER_LABEL = "StartupMCP"

if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY


MCP_TOOL = Mcp(
    type="mcp",
    server_label=MCP_SERVER_LABEL,
    server_url=MCP_SERVER_URL,
    allowed_tools=[
        "get_exchange_rates",
        "convert_currency",
        "geocode_city",
        "get_current_weather",
        "get_weather_forecast",
    ],
)


async def call_tool(name: str, args: dict) -> Optional[Any]:
    """Ejecuta la herramienta local correspondiente llamando al servidor MCP HTTP."""
    async with httpx.AsyncClient(timeout=20.0) as client:
        if name == "get_exchange_rates":
            r = await client.post(f"{os.getenv('MCP_SERVER_URL', MCP_SERVER_URL)}/tools/get_exchange_rates", json={"base": args.get("base")})
            return r.json() if r.status_code == 200 else None
        if name == "convert_currency":
            r = await client.post(f"{os.getenv('MCP_SERVER_URL', MCP_SERVER_URL)}/tools/convert_currency", json={"amount": args.get("amount"), "src": args.get("src"), "dst": args.get("dst")})
            return r.json() if r.status_code == 200 else None
        if name == "geocode_city":
            r = await client.post(f"{os.getenv('MCP_SERVER_URL', MCP_SERVER_URL)}/tools/geocode", json={"city": args.get("city")})
            return r.json() if r.status_code == 200 else None
        if name == "get_current_weather":
            r = await client.post(f"{os.getenv('MCP_SERVER_URL', MCP_SERVER_URL)}/tools/get_current_weather", json={"lat": args.get("lat"), "lon": args.get("lon")})
            return r.json() if r.status_code == 200 else None
        if name == "get_weather_forecast":
            r = await client.post(f"{os.getenv('MCP_SERVER_URL', MCP_SERVER_URL)}/tools/get_weather_forecast", json={"lat": args.get("lat"), "lon": args.get("lon"), "days": args.get("days", 3)})
            return r.json() if r.status_code == 200 else None
    return None


def _extract_tool_call(response: dict) -> Optional[dict]:
    for item in response.get("output", []):
        if item.get("type") == "mcp_call":
            return item
    return None


def _extract_text_response(response: dict) -> str:
    for item in response.get("output", []):
        if item.get("type") == "message":
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    return content.get("text", "")
    return ""


async def handle_natural_query(text: str) -> str:
    """Orquesta llamadas a herramientas mediante OpenAI Responses y MCP."""
    if not OPENAI_API_KEY:
        return "OpenAI API key no configurada; no es posible orquestar herramientas."

    try:
        response = openai.responses.create(
            model=MODEL,
            input=text,
            tools=[MCP_TOOL],
            tool_choice={"type": "mcp", "server_label": MCP_SERVER_LABEL},
            temperature=0.0,
            max_output_tokens=400,
        )
        payload = response.model_dump() if hasattr(response, "model_dump") else response
        tool_call = _extract_tool_call(payload)
        if tool_call:
            name = tool_call.get("name")
            args = json.loads(tool_call.get("arguments", "{}"))
            result = await call_tool(name, args)
            if result is None:
                return "La herramienta no devolvió resultados o no está disponible."

            followup = (
                f"La herramienta {name} devolvió el siguiente resultado:\n{json.dumps(result, ensure_ascii=False)}"
            )
            followup_response = openai.responses.create(
                model=MODEL,
                input=followup,
                tools=[MCP_TOOL],
                tool_choice={"type": "mcp", "server_label": MCP_SERVER_LABEL},
                temperature=0.0,
                max_output_tokens=400,
            )
            followup_payload = followup_response.model_dump() if hasattr(followup_response, "model_dump") else followup_response
            return _extract_text_response(followup_payload) or json.dumps(result, ensure_ascii=False)

        return _extract_text_response(payload) or "No hay respuesta"
    except Exception as error:
        return f"Error orquestando herramientas: {error}"
