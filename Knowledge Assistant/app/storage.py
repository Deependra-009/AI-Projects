import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

ALLOWED_SUFFIXES = {".pdf", ".docx", ".txt", ".md", ".html", ".htm", ".csv", ".json"}


class LocalFileStorage:
    def __init__(self, root: Path, max_size_bytes: int) -> None:
        self.root = root
        self.max_size_bytes = max_size_bytes

    async def save(self, upload: UploadFile) -> tuple[str, str]:
        filename = upload.filename or "upload"
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise ValueError(f"Unsupported file type: {suffix or 'none'}")
        content = await upload.read()
        if not content:
            raise ValueError("Empty files cannot be ingested")
        if len(content) > self.max_size_bytes:
            raise ValueError(f"File exceeds the {self.max_size_bytes} byte upload limit")
        digest = hashlib.sha256(content).hexdigest()
        storage_key = f"{uuid4()}{suffix}"
        destination = self.root / storage_key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(content)
        return storage_key, digest

    def path_for(self, storage_key: str) -> Path:
        path = (self.root / storage_key).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError("Invalid storage key")
        return path
