import hashlib
import re
from dataclasses import dataclass

from app.ingestion.parsers import ParsedSection


@dataclass(frozen=True)
class Chunk:
    content: str
    token_count: int
    page_number: int | None
    section: str | None
    heading_path: list[str]
    content_hash: str


class StructureAwareChunker:
    """A deterministic, heading-aware tokenizer approximation for initial ingestion."""

    def __init__(
        self, target_tokens: int = 700, overlap_tokens: int = 100, min_tokens: int = 100
    ) -> None:
        self.target_tokens = target_tokens
        self.overlap_tokens = overlap_tokens
        self.min_tokens = min_tokens

    def chunk(self, sections: list[ParsedSection]) -> list[Chunk]:
        chunks: list[Chunk] = []
        heading_path: list[str] = []
        for parsed in sections:
            for block in re.split(r"\n\s*\n", parsed.text):
                block = block.strip()
                if not block:
                    continue
                heading = re.match(r"^(#{1,6})\s+(.+)$", block)
                if heading:
                    depth, title = len(heading.group(1)), heading.group(2).strip()
                    heading_path = heading_path[: depth - 1] + [title]
                    continue
                chunks.extend(self._split(block, parsed.page_number, heading_path))
        return self._merge_small(chunks)

    def _split(self, text: str, page: int | None, headings: list[str]) -> list[Chunk]:
        words = text.split()
        result: list[Chunk] = []
        step = max(1, self.target_tokens - self.overlap_tokens)
        for start in range(0, len(words), step):
            selected = words[start : start + self.target_tokens]
            if not selected:
                break
            content = " ".join(selected)
            result.append(
                Chunk(
                    content,
                    len(selected),
                    page,
                    headings[-1] if headings else None,
                    list(headings),
                    hashlib.sha256(content.encode()).hexdigest(),
                )
            )
            if start + self.target_tokens >= len(words):
                break
        return result

    def _merge_small(self, chunks: list[Chunk]) -> list[Chunk]:
        if len(chunks) < 2:
            return chunks
        merged: list[Chunk] = []
        for chunk in chunks:
            if (
                merged
                and chunk.token_count < self.min_tokens
                and merged[-1].page_number == chunk.page_number
            ):
                prior = merged.pop()
                content = f"{prior.content}\n\n{chunk.content}"
                merged.append(
                    Chunk(
                        content,
                        prior.token_count + chunk.token_count,
                        chunk.page_number,
                        chunk.section or prior.section,
                        chunk.heading_path or prior.heading_path,
                        hashlib.sha256(content.encode()).hexdigest(),
                    )
                )
            else:
                merged.append(chunk)
        return merged
