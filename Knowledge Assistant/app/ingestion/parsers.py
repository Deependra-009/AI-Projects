import csv
import io
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pypdf import PdfReader


@dataclass(frozen=True)
class ParsedSection:
    text: str
    page_number: int | None = None


class DocumentParser(Protocol):
    def supports(self, suffix: str) -> bool: ...
    def parse(self, path: Path) -> list[ParsedSection]: ...


class PlainTextParser:
    suffixes = {".txt", ".md"}

    def supports(self, suffix: str) -> bool:
        return suffix.lower() in self.suffixes

    def parse(self, path: Path) -> list[ParsedSection]:
        return [ParsedSection(path.read_text(encoding="utf-8", errors="replace"))]


class PdfParser:
    def supports(self, suffix: str) -> bool:
        return suffix.lower() == ".pdf"

    def parse(self, path: Path) -> list[ParsedSection]:
        return [
            ParsedSection(page.extract_text() or "", number)
            for number, page in enumerate(PdfReader(path).pages, 1)
        ]


class DocxParser:
    def supports(self, suffix: str) -> bool:
        return suffix.lower() == ".docx"

    def parse(self, path: Path) -> list[ParsedSection]:
        return [ParsedSection("\n".join(p.text for p in DocxDocument(path).paragraphs))]


class HtmlParser:
    def supports(self, suffix: str) -> bool:
        return suffix.lower() in {".html", ".htm"}

    def parse(self, path: Path) -> list[ParsedSection]:
        soup = BeautifulSoup(path.read_text(encoding="utf-8", errors="replace"), "html.parser")
        return [ParsedSection(soup.get_text("\n", strip=True))]


class StructuredDataParser:
    def supports(self, suffix: str) -> bool:
        return suffix.lower() in {".json", ".csv"}

    def parse(self, path: Path) -> list[ParsedSection]:
        if path.suffix.lower() == ".json":
            return [
                ParsedSection(
                    json.dumps(
                        json.loads(path.read_text(encoding="utf-8")), indent=2, ensure_ascii=False
                    )
                )
            ]
        rows = csv.reader(io.StringIO(path.read_text(encoding="utf-8", errors="replace")))
        return [ParsedSection("\n".join(", ".join(cell for cell in row) for row in rows))]


class ParserRegistry:
    def __init__(self) -> None:
        self.parsers: list[DocumentParser] = [
            PlainTextParser(),
            PdfParser(),
            DocxParser(),
            HtmlParser(),
            StructuredDataParser(),
        ]

    def parse(self, path: Path) -> list[ParsedSection]:
        parser = next((item for item in self.parsers if item.supports(path.suffix)), None)
        if parser is None:
            raise ValueError(f"Unsupported file type: {path.suffix}")
        sections = [section for section in parser.parse(path) if section.text.strip()]
        if not sections:
            raise ValueError("The document contains no extractable text")
        return sections
