from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import (
    Document,
    DocumentChunk,
    DocumentStatus,
    DocumentVersion,
    IngestionJob,
    IngestionStage,
)
from app.ingestion.chunker import Chunk


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_document(
        self,
        title: str,
        description: str | None,
        project: str | None,
        tags: list[str],
        filename: str,
        media_type: str,
        content_hash: str,
        storage_key: str,
    ) -> tuple[Document, DocumentVersion, IngestionJob]:
        document = Document(
            title=title,
            description=description,
            project=project,
            tags=tags,
            source_filename=filename,
            media_type=media_type,
        )
        version = DocumentVersion(
            document=document, version_number=1, content_hash=content_hash, storage_key=storage_key
        )
        job = IngestionJob(document=document, version=version)
        self.session.add_all([document, version, job])
        await self.session.flush()
        return document, version, job

    async def create_reindex_job(self, document: Document) -> IngestionJob:
        version = await self.session.scalar(
            select(DocumentVersion).where(
                DocumentVersion.document_id == document.id,
                DocumentVersion.is_active.is_(True),
            )
        )
        if version is None:
            raise ValueError("Document has no active version")
        job = IngestionJob(document=document, version=version)
        self.session.add(job)
        await self.session.flush()
        return job

    async def get_document(self, document_id: UUID) -> Document | None:
        return await self.session.scalar(select(Document).where(Document.id == document_id))

    async def list_documents(self) -> list[Document]:
        result = await self.session.scalars(
            select(Document)
            .where(Document.status != DocumentStatus.deleted)
            .order_by(Document.created_at.desc())
        )
        return list(result)

    async def get_job(self, job_id: UUID) -> IngestionJob | None:
        return await self.session.scalar(select(IngestionJob).where(IngestionJob.id == job_id))

    async def load_job(self, job_id: UUID) -> IngestionJob | None:
        statement = (
            select(IngestionJob)
            .options(selectinload(IngestionJob.document))
            .where(IngestionJob.id == job_id)
        )
        return await self.session.scalar(statement)

    async def replace_chunks(self, version_id: UUID, chunks: list[Chunk]) -> None:
        version_exists = await self.session.scalar(
            select(DocumentVersion.id).where(DocumentVersion.id == version_id)
        )
        if version_exists is None:
            raise ValueError("Document version was not found")
        await self.session.execute(
            delete(DocumentChunk).where(DocumentChunk.version_id == version_id)
        )
        await self.session.flush()
        self.session.add_all(
            [
                DocumentChunk(
                    version_id=version_id,
                    chunk_index=index,
                    content=chunk.content,
                    content_hash=chunk.content_hash,
                    token_count=chunk.token_count,
                    page_number=chunk.page_number,
                    section=chunk.section,
                    heading_path=chunk.heading_path,
                    metadata_json={},
                )
                for index, chunk in enumerate(chunks)
            ]
        )

    async def store_embeddings(
        self, version_id: UUID, vectors: list[list[float]], model_name: str
    ) -> None:
        chunks = list(
            await self.session.scalars(
                select(DocumentChunk)
                .where(DocumentChunk.version_id == version_id)
                .order_by(DocumentChunk.chunk_index)
            )
        )
        if len(chunks) != len(vectors):
            raise ValueError("Embedding count does not match persisted chunk count")
        for chunk, vector in zip(chunks, vectors, strict=True):
            chunk.embedding = vector
            chunk.embedding_model = model_name

    async def semantic_search(
        self, vector: list[float], limit: int, project: str | None = None
    ) -> list[DocumentChunk]:
        distance = DocumentChunk.embedding.cosine_distance(vector)
        statement = (
            select(DocumentChunk)
            .options(selectinload(DocumentChunk.version).selectinload(DocumentVersion.document))
            .join(DocumentVersion)
            .join(Document)
            .where(Document.status == DocumentStatus.ready, DocumentVersion.is_active.is_(True))
            .order_by(distance)
            .limit(limit)
        )
        if project is not None:
            statement = statement.where(Document.project == project)
        return list(await self.session.scalars(statement))

    async def keyword_search(
        self, query: str, limit: int, project: str | None = None
    ) -> list[DocumentChunk]:
        document_text = func.to_tsvector("english", DocumentChunk.content)
        search_query = func.plainto_tsquery("english", query)
        rank = func.ts_rank_cd(document_text, search_query)
        statement = (
            select(DocumentChunk)
            .options(selectinload(DocumentChunk.version).selectinload(DocumentVersion.document))
            .join(DocumentVersion)
            .join(Document)
            .where(
                Document.status == DocumentStatus.ready,
                DocumentVersion.is_active.is_(True),
                document_text.op("@@")(search_query),
            )
            .order_by(rank.desc())
            .limit(limit)
        )
        if project is not None:
            statement = statement.where(Document.project == project)
        return list(await self.session.scalars(statement))

    async def set_job(
        self, job: IngestionJob, stage: IngestionStage, progress: int, error: str | None = None
    ) -> None:
        job.stage, job.progress, job.error_message = stage, progress, error
        document = await self.session.get(Document, job.document_id)
        if document is None:
            raise ValueError("Document was not found")
        if stage == IngestionStage.completed:
            document.status = DocumentStatus.ready
        elif stage == IngestionStage.failed:
            document.status = DocumentStatus.failed
        elif stage not in {IngestionStage.queued, IngestionStage.cancelled}:
            document.status = DocumentStatus.processing

    async def cancel_job(self, job: IngestionJob) -> None:
        job.stage = IngestionStage.cancelled
        job.error_message = None
