"""CLI that talks to the local MCP tools server.

Supports English commands and Spanish special commands requested in the exercise
such as `/salir`, `/clear`, and `/status`.

Run:
  python -m client.cli_interface
"""
import asyncio
import httpx
from client.openai_client import (
    call_mcp_convert,
    call_mcp_geocode,
    call_mcp_rates,
    call_mcp_forecast,
    call_mcp_weather,
)
try:
    from client.openai_mcp import handle_natural_query
except Exception:
    handle_natural_query = None


HELP_TEXT = """
Comandos disponibles:
  convert <amount> <src> <dst>    - Convert currency (e.g. convert 10 USD EUR)
  geocode <city>                  - Get coordinates for a city (e.g. geocode Madrid)
  rates <base>                    - Get exchange rates for a base currency (e.g. rates USD)
  forecast <lat> <lon> [days]     - Get weather forecast for coordinates (e.g. forecast 40.41 -3.7 3)
  weather <lat> <lon>             - Get weather for coordinates (e.g. weather 40.41 -3.7)

Comandos especiales (en castellano):
  /salir                          - Salir del CLI
  /clear                          - Limpiar historial local (si lo hubiera)
  /status                         - Comprobar estado del servidor MCP
  /help                           - Mostrar esta ayuda

También se aceptan los comandos en inglés: exit, quit
"""


async def check_server_status(mcp_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{mcp_url}/openapi.json")
            return r.status_code == 200
    except Exception:
        return False


async def interactive():
    mcp_url = "http://127.0.0.1:8000"
    print("Startup MVP CLI — escribe /help para ver comandos (incluye comandos en castellano)")
    print(HELP_TEXT)
    while True:
        try:
            line = input("$ ").strip()
        except EOFError:
            return
        if not line:
            continue

        # Special Spanish commands start with '/'
        if line.startswith("/"):
            cmd = line.lower().strip()
            if cmd == "/salir":
                print("Saliendo. ¡Hasta luego!")
                return
            if cmd == "/clear":
                # No persistent chat history endpoint in MCP tools; inform user
                print("Historial local borrado (no hay historial persistente en el servidor MCP).")
                continue
            if cmd == "/status":
                ok = await check_server_status(mcp_url)
                if ok:
                    print(f"Servidor MCP alcanzable en {mcp_url}")
                else:
                    print(f"Servidor MCP no disponible en {mcp_url}")
                continue
            if cmd == "/help":
                print(HELP_TEXT)
                continue
            if cmd.startswith("/monedas"):
                # modo natural para preguntas sobre divisas
                if handle_natural_query is None:
                    print("Módulo OpenAI no disponible o clave no configurada.")
                    continue
                # allow '/monedas' or '/monedas <query>'
                query = line[len("/monedas"):].strip() or input("Consulta sobre monedas: ")
                if query:
                    resp = await handle_natural_query(query)
                    print(resp)
                continue
            print("Comando especial desconocido. Usa /help para ver los comandos.")
            continue

        # English-style non-special commands
        parts = line.split()
        cmd = parts[0].lower()
        if cmd in ("exit", "quit"):
            print("Exiting. Bye!")
            return

        # Convert
        if cmd == "convert" and len(parts) == 4:
            try:
                amount = float(parts[1])
            except ValueError:
                print("Cantidad inválida")
                continue
            src = parts[2]
            dst = parts[3]
            res = await call_mcp_convert(amount, src, dst)
            print(res or "No conversion available")
            continue

        # Geocode
        if cmd == "geocode" and len(parts) >= 2:
            city = " ".join(parts[1:])
            res = await call_mcp_geocode(city)
            print(res or "Ciudad no encontrada")
            continue

        # Rates
        if cmd == "rates" and len(parts) == 2:
            base = parts[1]
            res = await call_mcp_rates(base.upper())
            print(res or "No se encontraron tipos de cambio")
            continue

        # Forecast
        if cmd == "forecast" and len(parts) >= 3:
            try:
                lat = float(parts[1])
                lon = float(parts[2])
                days = int(parts[3]) if len(parts) == 4 else 3
            except ValueError:
                print("Coordenadas o días inválidos")
                continue
            res = await call_mcp_forecast(lat, lon, days)
            print(res or "No se encontró el pronóstico")
            continue

        # Weather
        if cmd == "weather" and len(parts) == 3:
            try:
                lat = float(parts[1])
                lon = float(parts[2])
            except ValueError:
                print("Coordenadas inválidas")
                continue
            res = await call_mcp_weather(lat, lon)
            print(res or "Datos de clima no disponibles")
            continue

        print("Comando desconocido o argumentos incorrectos. Usa /help para ver ayuda.")


if __name__ == "__main__":
    asyncio.run(interactive())
