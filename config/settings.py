"""Application configuration and environment variables."""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Settings:
    mcp_host: str = os.getenv("MCP_HOST", "127.0.0.1")
    mcp_port: int = int(os.getenv("MCP_PORT", "8000"))
    mcp_server_url: str = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")


settings = Settings()
