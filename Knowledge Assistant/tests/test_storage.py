from pathlib import Path

import pytest
from starlette.datastructures import UploadFile

from app.storage import LocalFileStorage


@pytest.mark.asyncio
async def test_storage_rejects_unsupported_extension(tmp_path: Path) -> None:
    storage = LocalFileStorage(tmp_path, max_size_bytes=10)
    upload = UploadFile(filename="malware.exe", file=__import__("io").BytesIO(b"x"))

    with pytest.raises(ValueError, match="Unsupported"):
        await storage.save(upload)
