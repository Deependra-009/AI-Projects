from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=8, ge=1, le=20)
    search_mode: Literal["semantic", "keyword", "hybrid"] = "hybrid"
    project: str | None = None


class SearchResult(BaseModel):
    chunk_id: UUID
    document_id: UUID
    document_name: str
    content: str
    score: float
    page: int | None
    section: str | None
    retrieval_method: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
