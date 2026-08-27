from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)

from app.db.models import DocumentStatus
from app.domain.schemas.documents import DocumentResponse, IngestionJobResponse
from app.repositories.document_repository import DocumentRepository
from app.storage import LocalFileStorage

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=IngestionJobResponse)
async def upload_document(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str | None = Form(None),
    description: str | None = Form(None),
    project: str | None = Form(None),
    tags: str = Form(""),
) -> IngestionJobResponse:
    storage = LocalFileStorage(
        request.app.state.settings.storage_path, request.app.state.settings.max_upload_size_bytes
    )
    try:
        storage_key, content_hash = await storage.save(file)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)
        ) from error
    async with request.app.state.database.session_factory() as session:
        repository = DocumentRepository(session)
        document, _, job = await repository.create_document(
            title=title or (file.filename or "Untitled"),
            description=description,
            project=project,
            tags=[tag.strip() for tag in tags.split(",") if tag.strip()],
            filename=file.filename or "upload",
            media_type=file.content_type or "application/octet-stream",
            content_hash=content_hash,
            storage_key=storage_key,
        )
        await session.commit()
        await session.refresh(job)
    background_tasks.add_task(request.app.state.ingestion_service.ingest, job.id)
    return IngestionJobResponse.model_validate(job)


@router.get("", response_model=list[DocumentResponse])
async def list_documents(request: Request) -> list[DocumentResponse]:
    async with request.app.state.database.session_factory() as session:
        documents = await DocumentRepository(session).list_documents()
        return [DocumentResponse.model_validate(document) for document in documents]


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: UUID, request: Request) -> DocumentResponse:
    async with request.app.state.database.session_factory() as session:
        document = await DocumentRepository(session).get_document(document_id)
        if document is None or document.status == DocumentStatus.deleted:
            raise HTTPException(status_code=404, detail="Document was not found")
        return DocumentResponse.model_validate(document)


@router.get("/{document_id}/status", response_model=IngestionJobResponse)
async def document_status(document_id: UUID, request: Request) -> IngestionJobResponse:
    async with request.app.state.database.session_factory() as session:
        from sqlalchemy import select

        from app.db.models import IngestionJob

        job = await session.scalar(
            select(IngestionJob)
            .where(IngestionJob.document_id == document_id)
            .order_by(IngestionJob.created_at.desc())
        )
        if job is None:
            raise HTTPException(status_code=404, detail="Ingestion job was not found")
        return IngestionJobResponse.model_validate(job)


@router.post(
    "/{document_id}/reindex",
    response_model=IngestionJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def reindex_document(
    document_id: UUID, request: Request, background_tasks: BackgroundTasks
) -> IngestionJobResponse:
    async with request.app.state.database.session_factory() as session:
        repository = DocumentRepository(session)
        document = await repository.get_document(document_id)
        if document is None or document.status == DocumentStatus.deleted:
            raise HTTPException(status_code=404, detail="Document was not found")
        job = await repository.create_reindex_job(document)
        await session.commit()
        await session.refresh(job)
    background_tasks.add_task(request.app.state.ingestion_service.ingest, job.id)
    return IngestionJobResponse.model_validate(job)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(document_id: UUID, request: Request) -> None:
    async with request.app.state.database.session_factory() as session:
        document = await DocumentRepository(session).get_document(document_id)
        if document is None or document.status == DocumentStatus.deleted:
            raise HTTPException(status_code=404, detail="Document was not found")
        document.status = DocumentStatus.deleted
        await session.commit()
