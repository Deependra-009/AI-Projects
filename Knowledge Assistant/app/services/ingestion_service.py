import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import async_sessionmaker

from app.ai.embeddings import EmbeddingProvider
from app.db.models import DocumentVersion, IngestionStage
from app.ingestion.chunker import StructureAwareChunker
from app.ingestion.parsers import ParserRegistry
from app.repositories.document_repository import DocumentRepository
from app.storage import LocalFileStorage

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(
        self,
        session_factory: async_sessionmaker,
        storage: LocalFileStorage,
        parsers: ParserRegistry,
        chunker: StructureAwareChunker,
        embedding_provider: EmbeddingProvider,
    ) -> None:
        self.session_factory, self.storage, self.parsers, self.chunker, self.embedding_provider = (
            session_factory,
            storage,
            parsers,
            chunker,
            embedding_provider,
        )

    async def ingest(self, job_id: UUID) -> None:
        async with self.session_factory() as session:
            repository = DocumentRepository(session)
            job = await repository.load_job(job_id)
            if job is None or job.stage == IngestionStage.cancelled:
                return
            try:
                await repository.set_job(job, IngestionStage.validating, 10)
                await session.commit()
                await repository.set_job(job, IngestionStage.parsing, 30)
                version = await session.get(DocumentVersion, job.version_id)
                if version is None:
                    raise ValueError("Document version was not found")
                sections = self.parsers.parse(self.storage.path_for(version.storage_key))
                await session.commit()
                await repository.set_job(job, IngestionStage.chunking, 60)
                chunks = self.chunker.chunk(sections)
                if not chunks:
                    raise ValueError("No chunks were produced from this document")
                await repository.replace_chunks(job.version_id, chunks)
                await repository.set_job(job, IngestionStage.embedding, 75)
                await session.commit()
                vectors = await self.embedding_provider.embed_documents(
                    [chunk.content for chunk in chunks]
                )
                await repository.store_embeddings(
                    job.version_id, vectors, self.embedding_provider.model_name
                )
                await repository.set_job(job, IngestionStage.indexing, 90)
                await session.commit()
                await repository.set_job(job, IngestionStage.completed, 100)
                await session.commit()
            except Exception as error:
                logger.exception("ingestion_failed", extra={"job_id": str(job_id)})
                await session.rollback()
                job = await repository.load_job(job_id)
                if job:
                    await repository.set_job(job, IngestionStage.failed, 100, str(error))
                    await session.commit()
