"""Entrypoint for the MCP tools server. Run from project root:
python main_server.py
"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("server.mcp_server:app", host="127.0.0.1", port=8000, reload=False)
