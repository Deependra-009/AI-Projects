from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis

from app.ai.embeddings import get_embedding_provider
from app.api.v1.documents import router as documents_router
from app.api.v1.health import router as health_router
from app.api.v1.ingestion import router as ingestion_router
from app.api.v1.search import router as search_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import Database
from app.ingestion.chunker import StructureAwareChunker
from app.ingestion.parsers import ParserRegistry
from app.services.ingestion_service import IngestionService
from app.services.search_service import SearchService
from app.storage import LocalFileStorage


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings)
    settings.storage_path.mkdir(parents=True, exist_ok=True)
    app.state.settings = settings
    app.state.database = Database(settings)
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    embedding_provider = get_embedding_provider(settings)
    app.state.ingestion_service = IngestionService(
        app.state.database.session_factory,
        LocalFileStorage(settings.storage_path, settings.max_upload_size_bytes),
        ParserRegistry(),
        StructureAwareChunker(),
        embedding_provider,
    )
    app.state.search_service = SearchService(embedding_provider)
    yield
    await app.state.redis.aclose()
    await app.state.database.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router, prefix=settings.api_v1_prefix)
    app.include_router(documents_router, prefix=settings.api_v1_prefix)
    app.include_router(ingestion_router, prefix=settings.api_v1_prefix)
    app.include_router(search_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
