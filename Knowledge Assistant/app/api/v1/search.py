from fastapi import APIRouter, Request

from app.domain.schemas.search import SearchRequest, SearchResponse
from app.repositories.document_repository import DocumentRepository

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search(payload: SearchRequest, request: Request) -> SearchResponse:
    async with request.app.state.database.session_factory() as session:
        repository = DocumentRepository(session)
        if payload.search_mode == "semantic":
            results = await request.app.state.search_service.semantic_search(
                repository, payload.query, payload.top_k, payload.project
            )
        elif payload.search_mode == "keyword":
            results = await request.app.state.search_service.keyword_search(
                repository, payload.query, payload.top_k, payload.project
            )
        else:
            results = await request.app.state.search_service.hybrid_search(
                repository, payload.query, payload.top_k, payload.project
            )
    return SearchResponse(query=payload.query, results=results)
