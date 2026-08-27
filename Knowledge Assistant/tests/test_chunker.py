from app.ingestion.chunker import StructureAwareChunker
from app.ingestion.parsers import ParsedSection


def test_chunker_preserves_heading_and_page_metadata() -> None:
    text = "# Security\n\n" + "authentication " * 130
    chunks = StructureAwareChunker(target_tokens=80, overlap_tokens=10, min_tokens=1).chunk(
        [ParsedSection(text, page_number=4)]
    )

    assert len(chunks) == 2
    assert all(chunk.page_number == 4 for chunk in chunks)
    assert all(chunk.heading_path == ["Security"] for chunk in chunks)
    assert chunks[0].content_hash != chunks[1].content_hash
