import hashlib
import math
from typing import Protocol

from openai import AsyncOpenAI

from app.core.config import Settings


class EmbeddingProvider(Protocol):
    model_name: str
    dimension: int

    async def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    async def embed_query(self, text: str) -> list[float]: ...


class HashEmbeddingProvider:
    """Deterministic development-only embedding provider.

    It makes local ingestion/search testable without claiming production-grade
    semantic quality. Configure a hosted provider before production use.
    """

    model_name = "hash-embedding-v1"

    def __init__(self, dimension: int = 256) -> None:
        self.dimension = dimension

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    async def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for word in text.lower().split():
            index = (
                int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big") % self.dimension
            )
            vector[index] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class OpenAIEmbeddingProvider:
    def __init__(self, model_name: str, dimension: int, api_key: str) -> None:
        self.model_name = model_name
        self.dimension = dimension
        self._api_key = api_key
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(api_key=self._api_key)
        return self._client

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = await self.client.embeddings.create(model=self.model_name, input=texts)
        return [item.embedding for item in sorted(response.data, key=lambda item: item.index)]

    async def embed_query(self, text: str) -> list[float]:
        return (await self.embed_documents([text]))[0]


def get_embedding_provider(settings: Settings) -> EmbeddingProvider:
    provider = settings.embedding_provider.lower()
    if provider == "hash":
        return HashEmbeddingProvider(settings.vector_dimension)
    if provider == "openai":
        if settings.openai_api_key is None:
            raise ValueError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai")
        return OpenAIEmbeddingProvider(
            settings.embedding_model,
            settings.vector_dimension,
            settings.openai_api_key.get_secret_value(),
        )
    raise ValueError(f"Unsupported embedding provider: {provider}")
