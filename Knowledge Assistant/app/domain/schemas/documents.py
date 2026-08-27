from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.db.models import DocumentStatus, IngestionStage


class DocumentResponse(BaseModel):
    id: UUID
    title: str
    description: str | None
    project: str | None
    tags: list[str]
    source_filename: str
    media_type: str
    status: DocumentStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class IngestionJobResponse(BaseModel):
    id: UUID
    document_id: UUID
    stage: IngestionStage
    progress: int = Field(ge=0, le=100)
    error_message: str | None

    model_config = {"from_attributes": True}
