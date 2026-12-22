# Cricket Log Semantic Search & RAG

## Architecture Overview

1. **Ingestion Pipeline (`ingestion/`)**
   - Parses raw `cricket_log.txt` into structured JSON documents.
   - Loads structured records into **MongoDB** (source of truth for full event documents).
   - Generates embeddings using an open-source `sentence-transformers` model and stores vectors + metadata in **Qdrant**.
   - Runs manually/independently from the API (per business requirements).

2. **Backend API (`backend/`)**
   - **Django REST Framework (DRF)** service exposing:
     - Similarity Search endpoint (embeds user query -> searches Qdrant -> returns top-N matching events).
     - RAG Chat endpoint (retrieves top-N context -> prompts **Ollama** local LLM -> returns grounded answer).
     - Health & Telemetry logging (structured logs, request latency, retrieval metrics).

3. **Infrastructure & CI/CD**
   - **Docker & Docker Compose** for MongoDB, Qdrant, and the Django app.
   - **Jenkins** pipeline for automated linting, testing, and Docker image builds.
