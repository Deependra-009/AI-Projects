from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from app.db.models import IngestionStage
from app.domain.schemas.documents import IngestionJobResponse
from app.repositories.document_repository import DocumentRepository

router = APIRouter(prefix="/ingestion/jobs", tags=["ingestion"])


@router.get("/{job_id}", response_model=IngestionJobResponse)
async def get_job(job_id: UUID, request: Request) -> IngestionJobResponse:
    async with request.app.state.database.session_factory() as session:
        job = await DocumentRepository(session).get_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Ingestion job was not found")
        return IngestionJobResponse.model_validate(job)


@router.post("/{job_id}/cancel", response_model=IngestionJobResponse)
async def cancel_job(job_id: UUID, request: Request) -> IngestionJobResponse:
    async with request.app.state.database.session_factory() as session:
        repository = DocumentRepository(session)
        job = await repository.get_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Ingestion job was not found")
        if job.stage in {IngestionStage.completed, IngestionStage.failed, IngestionStage.cancelled}:
            raise HTTPException(status_code=409, detail="Completed jobs cannot be cancelled")
        await repository.cancel_job(job)
        await session.commit()
        return IngestionJobResponse.model_validate(job)
