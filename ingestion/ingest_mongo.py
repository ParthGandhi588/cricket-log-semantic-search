import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import ASCENDING, MongoClient, UpdateOne

from ingestion.parser import parse_log_file

load_dotenv()


def ingest_to_mongodb(log_path: str) -> int:
    """Parse raw cricket logs and upsert structured documents into MongoDB."""
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGO_DB", "cricket_logs")
    collection_name = os.getenv("MONGO_COLLECTION", "events")

    documents = parse_log_file(log_path)

    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    collection = client[db_name][collection_name]

    # Unique index on event_id guarantees idempotent upserts; secondary indexes speed up filters.
    collection.create_index([("event_id", ASCENDING)], unique=True)
    collection.create_index([("match", ASCENDING), ("team", ASCENDING), ("player", ASCENDING)])
    collection.create_index([("event", ASCENDING)])

    operations = [
        UpdateOne({"event_id": doc["event_id"]}, {"$set": doc}, upsert=True)
        for doc in documents
    ]
    if operations:
        result = collection.bulk_write(operations, ordered=False)
        print(
            f"MongoDB ingestion complete: {len(documents)} processed "
            f"(inserted={result.upserted_count}, modified={result.modified_count})"
        )

    total_count = collection.count_documents({})
    client.close()
    return total_count


if __name__ == "__main__":
    default_log = Path(__file__).resolve().parent.parent / "cricket_log.txt"
    total = ingest_to_mongodb(str(default_log))
    print(f"Total documents in MongoDB collection: {total}")
