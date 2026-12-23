import os
import uuid
from typing import Any

from dotenv import load_dotenv
from pymongo import MongoClient
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

load_dotenv()


def build_embedding_text(doc: dict[str, Any]) -> str:
    """Build a clean, context-rich text string from a structured cricket event."""
    parts = [
        f"Match {doc['match']}",
        f"Team: {doc['team']}",
        f"Player: {doc['player']}" + (f" ({doc['role']})" if doc.get("role") else ""),
        f"Event: {doc['event']}",
        f"Runs: {doc['runs']}",
        f"Over: {doc['over']}",
        f"Status: {doc['status']}",
    ]
    if doc.get("venue"):
        parts.append(f"Venue: {doc['venue']}")
    if doc.get("weather"):
        parts.append(f"Weather: {doc['weather']}")
    parts.append(f"Commentary: {doc['commentary']}")
    return " | ".join(parts)


def event_id_to_uuid(event_id: str) -> str:
    """Convert deterministic event_id into a deterministic UUIDv5 for Qdrant."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, event_id))


def index_to_qdrant(batch_size: int = 100) -> int:
    """Read cleaned events from MongoDB, embed them, and upsert into Qdrant."""
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGO_DB", "cricket_logs")
    mongo_col_name = os.getenv("MONGO_COLLECTION", "events")

    qdrant_host = os.getenv("QDRANT_HOST", "localhost")
    qdrant_port = int(os.getenv("QDRANT_PORT", "6333"))
    qdrant_collection = os.getenv("QDRANT_COLLECTION", "cricket_events")
    model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    docs = list(mongo_client[db_name][mongo_col_name].find({}, {"_id": 0}))
    mongo_client.close()

    if not docs:
        raise RuntimeError("No documents found in MongoDB. Run ingestion.ingest_mongo first.")

    print(f"Loaded {len(docs)} documents from MongoDB. Loading embedding model '{model_name}'...")
    model = SentenceTransformer(model_name)
    vector_size = model.get_sentence_embedding_dimension()

    qdrant = QdrantClient(host=qdrant_host, port=qdrant_port)
    existing = [c.name for c in qdrant.get_collections().collections]
    if qdrant_collection not in existing:
        qdrant.create_collection(
            collection_name=qdrant_collection,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )
        print(f"Created Qdrant collection '{qdrant_collection}' (dim={vector_size}, distance=COSINE)")

    texts = [build_embedding_text(doc) for doc in docs]
    embeddings = model.encode(texts, batch_size=batch_size, show_progress_bar=True, normalize_embeddings=True)

    points = []
    for doc, vec in zip(docs, embeddings):
        payload = {
            "event_id": doc["event_id"],
            "timestamp": doc["timestamp"].isoformat() if hasattr(doc["timestamp"], "isoformat") else str(doc["timestamp"]),
            "match": doc["match"],
            "team": doc["team"],
            "player": doc["player"],
            "role": doc.get("role"),
            "event": doc["event"],
            "runs": doc["runs"],
            "over": doc["over"],
            "status": doc["status"],
            "venue": doc.get("venue"),
            "weather": doc.get("weather"),
            "commentary": doc["commentary"],
        }
        points.append(PointStruct(id=event_id_to_uuid(doc["event_id"]), vector=vec.tolist(), payload=payload))

    for i in range(0, len(points), batch_size):
        qdrant.upsert(collection_name=qdrant_collection, points=points[i : i + batch_size])

    count = qdrant.count(collection_name=qdrant_collection).count
    print(f"Qdrant indexing complete. Total points in '{qdrant_collection}': {count}")
    return count


if __name__ == "__main__":
    index_to_qdrant()
