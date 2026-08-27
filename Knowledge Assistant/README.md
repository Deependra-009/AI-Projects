# AI Engineering Knowledge Assistant

A production-oriented knowledge platform for engineering documents. The initial
foundation separates the API, infrastructure, and future RAG services so the
application can grow from document ingestion into grounded, citation-aware RAG.

## Current scope

- FastAPI service with liveness and dependency-aware readiness checks
- Async PostgreSQL and Redis resource lifecycle
- Streamlit placeholder UI, independent of the backend
- Versioned document uploads, local object storage, ingestion jobs, and chunks
- Parsers for PDF, DOCX, TXT, Markdown, HTML, CSV, and JSON
- Docker Compose development stack using PostgreSQL with pgvector and Redis
- Environment-based configuration and an initial API test

## Run locally

```bash
cp .env.example .env
docker compose up --build
```

In a second terminal, apply the schema (including pgvector):

```bash
docker compose exec -w /app api alembic upgrade head
```

Then open `http://localhost:8501` for the UI and `http://localhost:8000/docs`
for the API. Liveness is at `/api/v1/health`; readiness checks PostgreSQL and
Redis at `/api/v1/health/ready`.

Upload a document with `POST /api/v1/documents` (multipart `file`, optional
`title`, `description`, `project`, and comma-separated `tags`). The API returns
an ingestion job immediately; query its state at `/api/v1/ingestion/jobs/{id}`.
Once ingestion completes, use `POST /api/v1/search` with
`{"query": "...", "search_mode": "hybrid"}`. The endpoint supports
`semantic`, `keyword`, and `hybrid` modes, plus an optional `project` filter.
Hybrid mode combines PostgreSQL full-text search with vector retrieval using
reciprocal rank fusion.

## Verify

```bash
python3.12 -m pip install -e '.[dev,ui]'
pytest
ruff check .
```

## Architecture decisions

The API routes stay thin: persistence resources live under `app/db`, settings
under `app/core`, and feature routers under `app/api`. Future document,
retrieval, AI-provider, and RAG services will be added as separate layers.

Set `EMBEDDING_PROVIDER=openai`, `EMBEDDING_MODEL=text-embedding-3-small`,
`VECTOR_DIMENSION=1536`, and `OPENAI_API_KEY` to use OpenAI embeddings.
`HashEmbeddingProvider` remains available only for deterministic offline testing.




-------------------------------------------

docker compose up --build -d
docker compose exec -w /app api alembic upgrade head
docker compose ps
curl http://localhost:8000/api/v1/health
curl http://localhost:8000/api/v1/health/ready

curl -X POST http://localhost:8000/api/v1/documents \
  -F "file=@/path/to/document.pdf" \
  -F "title=My document" \
  -F "project=test" \
  -F "tags=python,architecture"

curl http://localhost:8000/api/v1/ingestion/jobs/JOB_ID

curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query":"your question","search_mode":"semantic"}'

docker compose up -d --force-recreate postgres api streamlit
docker compose exec -w /app api alembic upgrade head