from app.ai.embeddings import EmbeddingProvider
from app.domain.schemas.search import SearchResult
from app.repositories.document_repository import DocumentRepository
from app.retrieval.hybrid import RankedChunk, reciprocal_rank_fusion


class SearchService:
    def __init__(self, embedding_provider: EmbeddingProvider) -> None:
        self.embedding_provider = embedding_provider

    async def semantic_search(
        self, repository: DocumentRepository, query: str, top_k: int, project: str | None = None
    ) -> list[SearchResult]:
        vector = await self.embedding_provider.embed_query(query)
        chunks = await repository.semantic_search(vector, top_k, project)
        return self._results(chunks, ["semantic"] * len(chunks))

    async def keyword_search(
        self, repository: DocumentRepository, query: str, top_k: int, project: str | None = None
    ) -> list[SearchResult]:
        chunks = await repository.keyword_search(query, top_k, project)
        return self._results(chunks, ["keyword"] * len(chunks))

    async def hybrid_search(
        self, repository: DocumentRepository, query: str, top_k: int, project: str | None = None
    ) -> list[SearchResult]:
        candidate_k = max(top_k * 3, 20)
        vector = await self.embedding_provider.embed_query(query)
        semantic_chunks = await repository.semantic_search(vector, candidate_k, project)
        keyword_chunks = await repository.keyword_search(query, candidate_k, project)
        semantic_ranked = [RankedChunk(chunk.id, 0.0, "semantic") for chunk in semantic_chunks]
        keyword_ranked = [RankedChunk(chunk.id, 0.0, "keyword") for chunk in keyword_chunks]
        fused = reciprocal_rank_fusion([semantic_ranked, keyword_ranked])[:top_k]
        chunks_by_id = {chunk.id: chunk for chunk in semantic_chunks + keyword_chunks}
        return self._results(
            [chunks_by_id[item.chunk_id] for item in fused],
            [item.retrieval_method for item in fused],
            [item.score for item in fused],
        )

    @staticmethod
    def _results(chunks, methods, scores=None) -> list[SearchResult]:
        scores = scores or [0.0] * len(chunks)
        return [
            SearchResult(
                chunk_id=chunk.id,
                document_id=chunk.version.document.id,
                document_name=chunk.version.document.source_filename,
                content=chunk.content,
                score=score,
                page=chunk.page_number,
                section=chunk.section,
                retrieval_method=method,
            )
            for chunk, method, score in zip(chunks, methods, scores, strict=True)
        ]
