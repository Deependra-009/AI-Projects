from uuid import uuid4

from app.retrieval.hybrid import RankedChunk, reciprocal_rank_fusion


def test_rrf_rewards_agreement_between_retrievers() -> None:
    shared, semantic_only, keyword_only = uuid4(), uuid4(), uuid4()
    result = reciprocal_rank_fusion(
        [
            [RankedChunk(semantic_only, 0.9, "semantic"), RankedChunk(shared, 0.8, "semantic")],
            [RankedChunk(shared, 0.9, "keyword"), RankedChunk(keyword_only, 0.8, "keyword")],
        ]
    )

    assert result[0].chunk_id == shared
    assert result[0].retrieval_method == "keyword+semantic"
