from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RankedChunk:
    chunk_id: UUID
    score: float
    retrieval_method: str


def reciprocal_rank_fusion(rankings: Iterable[list[RankedChunk]], k: int = 60) -> list[RankedChunk]:
    """Merge retrieval rankings without assuming their scores are comparable."""
    fused: dict[UUID, float] = {}
    methods: dict[UUID, set[str]] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            fused[item.chunk_id] = fused.get(item.chunk_id, 0.0) + 1 / (k + rank)
            methods.setdefault(item.chunk_id, set()).add(item.retrieval_method)
    return [
        RankedChunk(chunk_id, score, "+".join(sorted(methods[chunk_id])))
        for chunk_id, score in sorted(fused.items(), key=lambda pair: pair[1], reverse=True)
    ]
