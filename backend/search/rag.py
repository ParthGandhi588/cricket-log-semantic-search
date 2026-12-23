import os
import time
from typing import Any, Optional

import requests

from search.services import search_similar_events

SYSTEM_PROMPT = (
    "You are a cricket match log analyst. Answer the user's question using ONLY "
    "the retrieved cricket event logs below. Be concise, accurate, and cite specific "
    "players, teams, overs, runs, or commentary from the logs. If the logs do not "
    "contain enough information to answer, say so clearly."
)


def format_context(events: list[dict[str, Any]]) -> str:
    """Format retrieved Qdrant event payloads into a grounded context block."""
    if not events:
        return "No matching cricket events found."

    lines = []
    for idx, ev in enumerate(events, start=1):
        details = [
            f"[{idx}] Match={ev.get('match')}",
            f"Team={ev.get('team')}",
            f"Player={ev.get('player')}" + (f" ({ev['role']})" if ev.get("role") else ""),
            f"Event={ev.get('event')}",
            f"Runs={ev.get('runs')}",
            f"Over={ev.get('over')}",
            f"Status={ev.get('status')}",
        ]
        if ev.get("venue"):
            details.append(f"Venue={ev['venue']}")
        if ev.get("weather"):
            details.append(f"Weather={ev['weather']}")
        details.append(f"Commentary=\"{ev.get('commentary')}\"")
        lines.append(" | ".join(details))
    return "\n".join(lines)


def ask_rag(
    question: str,
    top_k: int = 5,
    filters: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """Retrieve top-K relevant cricket logs and generate a grounded answer via Ollama."""
    retrieval = search_similar_events(query=question, top_k=top_k, filters=filters)
    context_text = format_context(retrieval["results"])

    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model_name = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:1.5b")

    user_prompt = f"Retrieved Cricket Logs:\n{context_text}\n\nQuestion: {question}"

    t0 = time.perf_counter()
    resp = requests.post(
        f"{ollama_url}/api/chat",
        json={
            "model": model_name,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
        },
        timeout=60,
    )
    resp.raise_for_status()
    llm_ms = round((time.perf_counter() - t0) * 1000, 2)

    answer = resp.json().get("message", {}).get("content", "").strip()

    return {
        "question": question,
        "model": model_name,
        "answer": answer,
        "timings_ms": {
            **retrieval["timings_ms"],
            "llm": llm_ms,
        },
        "sources": retrieval["results"],
    }
