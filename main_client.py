"""Entrypoint for the client CLI.
Run from project root:
python main_client.py
"""
import asyncio
from client.cli_interface import interactive

if __name__ == "__main__":
    asyncio.run(interactive())
