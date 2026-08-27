from app.ai.embeddings import HashEmbeddingProvider


async def test_hash_embeddings_are_deterministic_and_normalized() -> None:
    provider = HashEmbeddingProvider(dimension=16)
    first = await provider.embed_query("JWT authentication")
    second = await provider.embed_query("JWT authentication")
    assert first == second
    assert round(sum(value * value for value in first), 8) == 1.0
