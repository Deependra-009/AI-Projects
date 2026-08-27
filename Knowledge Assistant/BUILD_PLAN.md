# Delivery Plan

This plan translates the architecture specification into incremental, runnable
deliverables. Each phase preserves the separation between API routes,
application services, provider interfaces, and persistence.

## Completed: Foundation

- FastAPI application lifecycle, configuration, CORS, liveness, and readiness
- Async PostgreSQL and Redis infrastructure boundary
- Docker Compose local stack with pgvector-ready PostgreSQL
- Separate Streamlit shell and initial health API test

## Completed: Documents and ingestion

1. Add SQLAlchemy models and Alembic migrations for documents, versions,
   ingestion jobs, and chunks.
2. Implement local object storage plus validated uploads and duplicate hashes.
3. Add parsers for TXT, Markdown, PDF, and DOCX, preserving page metadata.
4. Add structure-aware chunking and a retry-safe background ingestion service.

## In progress: Retrieval and grounded answers

1. Introduce provider protocols and an embedding implementation. A deterministic
   local provider is available for development; a hosted provider requires its
   API configuration.
2. Add pgvector storage and semantic search, then PostgreSQL full-text search
   and Reciprocal Rank Fusion.
3. Add citation-safe RAG generation, conversations, authentication, worker
   queues, evaluation, and production hardening in that order.

## Intentional early exclusions

Authentication, Celery, S3, cross-encoder reranking, and AWS deployment are
not included in the foundation. They depend on the document and retrieval data
models; adding them first would create configuration without a working core.
