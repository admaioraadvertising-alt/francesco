"""Storage backend abstraction for uploaded files.

`LocalStorage` is the only implementation today (files go under
UPLOAD_DIR). A future `GoogleDriveStorage` implementing the same
`StorageBackend` interface is an additive change — nothing in
`file_processing.py` or the upload route needs to change, only which
backend is constructed.
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.config import get_settings


class StorageBackend(ABC):
    @abstractmethod
    async def save(self, *, project_id: str, filename: str, content: bytes) -> str:
        """Persists the file and returns a storage_path/key that `read` can use later."""

    @abstractmethod
    async def read(self, storage_path: str) -> bytes:
        """Reads back previously-saved file content."""


class LocalStorage(StorageBackend):
    def __init__(self, base_dir: str | None = None) -> None:
        settings = get_settings()
        self.base_dir = Path(base_dir or settings.upload_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, *, project_id: str, filename: str, content: bytes) -> str:
        project_dir = self.base_dir / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        safe_name = f"{uuid.uuid4().hex}_{Path(filename).name}"
        path = project_dir / safe_name
        path.write_bytes(content)
        return str(path)

    async def read(self, storage_path: str) -> bytes:
        return Path(storage_path).read_bytes()


def get_storage_backend() -> StorageBackend:
    return LocalStorage()
