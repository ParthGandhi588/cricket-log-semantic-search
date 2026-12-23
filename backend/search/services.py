import os
import time
from functools import lru_cache
from typing import Any, Optional

from pymongo import MongoClient
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue
from sentence_transformers import SentenceTransformer

ALLOWED_FILTER_FIELDS = {"match", "team", "player", "role", "event", "status", "venue", "weather"}


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    return SentenceTransformer(model_name)


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    host = os.getenv("QDRANT_HOST", "localhost")
    port = int(os.getenv("QDRANT_PORT", "6333"))
    return QdrantClient(host=host, port=port)


@lru_cache(maxsize=1)
def get_mongo_client() -> MongoClient:
    uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    return MongoClient(uri, serverSelectionTimeoutMS=3000)


def check_health() -> dict[str, Any]:
    """Verify MongoDB and Qdrant connectivity."""
    status: dict[str, Any] = {"mongodb": "ok", "qdrant": "ok"}
    healthy = True

    try:
        get_mongo_client().admin.command("ping")
    except Exception as exc:
        status["mongodb"] = f"error: {exc}"
        healthy = False

    try:
        get_qdrant_client().get_collections()
    except Exception as exc:
        status["qdrant"] = f"error: {exc}"
        healthy = False

    return {"status": "healthy" if healthy else "degraded", "services": status}


def _build_qdrant_filter(filters: Optional[dict[str, str]]) -> Optional[Filter]:
    if not filters:
        return None
    conditions = [
        FieldCondition(key=k, match=MatchValue(value=v))
        for k, v in filters.items()
        if k in ALLOWED_FILTER_FIELDS and v is not None
    ]
    return Filter(must=conditions) if conditions else None


def search_similar_events(
    query: str,
    top_k: int = 5,
    filters: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """Embed query and return top-N semantically similar cricket events from Qdrant."""
    collection_name = os.getenv("QDRANT_COLLECTION", "cricket_events")

    t0 = time.perf_counter()
    vector = get_embedding_model().encode(query, normalize_embeddings=True).tolist()
    embedding_ms = round((time.perf_counter() - t0) * 1000, 2)

    t1 = time.perf_counter()
    response = get_qdrant_client().query_points(
        collection_name=collection_name,
        query=vector,
        query_filter=_build_qdrant_filter(filters),
        limit=top_k,
        with_payload=True,
    )
    qdrant_ms = round((time.perf_counter() - t1) * 1000, 2)

    results = [
        {
            "score": round(point.score, 4),
            **(point.payload or {}),
        }
        for point in response.points
    ]

    return {
        "query": query,
        "top_k": top_k,
        "count": len(results),
        "timings_ms": {"embedding": embedding_ms, "qdrant": qdrant_ms},
        "results": results,
    }
