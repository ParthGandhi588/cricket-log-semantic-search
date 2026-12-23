import os
from typing import Any, Optional

import requests
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000/api").rstrip("/")

mcp = MCPServer("cricket-log-mcp")


def _build_filters(**kwargs: Optional[str]) -> dict[str, str]:
    return {k: v for k, v in kwargs.items() if v is not None and v.strip() != ""}


@mcp.tool()
def check_api_health() -> dict[str, Any]:
    """Check whether the Cricket REST API, MongoDB, and Qdrant are healthy."""
    resp = requests.get(f"{API_BASE_URL}/health/", timeout=10)
    resp.raise_for_status()
    return resp.json()


@mcp.tool()
def search_cricket_logs(
    query: str,
    top_k: int = 5,
    team: Optional[str] = None,
    event: Optional[str] = None,
    player: Optional[str] = None,
    weather: Optional[str] = None,
) -> dict[str, Any]:
    """Semantic similarity search over cricket match logs via the Django REST API.

    Args:
        query: Natural language search query (e.g. 'six hit in overcast weather').
        top_k: Number of similar events to return (1-50).
        team: Optional exact team filter (e.g. 'Team A').
        event: Optional exact event filter (e.g. 'six hit', 'LBW given', 'wicket taken').
        player: Optional exact player filter (e.g. 'Player 7').
        weather: Optional exact weather filter (e.g. 'overcast', 'rainy').
    """
    payload: dict[str, Any] = {"query": query, "top_k": top_k}
    filters = _build_filters(team=team, event=event, player=player, weather=weather)
    if filters:
        payload["filters"] = filters

    resp = requests.post(f"{API_BASE_URL}/search/", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


@mcp.tool()
def ask_cricket_rag(
    question: str,
    top_k: int = 5,
    team: Optional[str] = None,
    event: Optional[str] = None,
) -> dict[str, Any]:
    """Ask a natural-language question answered by the RAG pipeline (Qdrant + Ollama).

    Args:
        question: Question about the cricket match logs.
        top_k: Number of retrieved events to pass as context (1-20).
        team: Optional exact team filter (e.g. 'Team C').
        event: Optional exact event filter (e.g. 'wicket taken').
    """
    payload: dict[str, Any] = {"question": question, "top_k": top_k}
    filters = _build_filters(team=team, event=event)
    if filters:
        payload["filters"] = filters

    resp = requests.post(f"{API_BASE_URL}/chat/", json=payload, timeout=90)
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    mcp.run()
