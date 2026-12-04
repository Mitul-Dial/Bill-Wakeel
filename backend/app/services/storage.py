"""Storage abstraction supporting private local filesystem and future cloud object storage."""

from abc import ABC, abstractmethod
from pathlib import Path
import re
import uuid

from app.core.config import get_settings


class StorageBackend(ABC):
    """Abstract storage interface for private bill uploads, regulatory PDFs, and generated reports."""

    @abstractmethod
    def save_bytes(self, folder: str, filename: str, data: bytes) -> str:
        """Persist bytes and return an opaque storage_key."""

    @abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        """Read bytes for a given storage_key."""

    @abstractmethod
    def get_local_path(self, storage_key: str) -> Path:
        """Resolve local filesystem path (for local backend or temp cache)."""

    @abstractmethod
    def exists(self, storage_key: str) -> bool:
        """Return True if the object exists."""


class LocalStorageBackend(StorageBackend):
    """Private local storage backend (never exposed as public static files)."""

    def __init__(self, root_path: str) -> None:
        self.root = Path(root_path).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_filename(filename: str) -> str:
        clean = re.sub(r"[^a-zA-Z0-9._-]", "_", Path(filename).name)
        return clean[:120] or "document.bin"

    def save_bytes(self, folder: str, filename: str, data: bytes) -> str:
        safe_folder = re.sub(r"[^a-zA-Z0-9_-]", "", folder) or "misc"
        target_dir = self.root / safe_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        unique_name = f"{uuid.uuid4().hex}_{self._safe_filename(filename)}"
        full_path = target_dir / unique_name
        full_path.write_bytes(data)
        return f"{safe_folder}/{unique_name}"

    def get_local_path(self, storage_key: str) -> Path:
        resolved = (self.root / storage_key).resolve()
        if not str(resolved).startswith(str(self.root)):
            raise ValueError("Invalid storage key traversal attempt.")
        return resolved

    def read_bytes(self, storage_key: str) -> bytes:
        return self.get_local_path(storage_key).read_bytes()

    def exists(self, storage_key: str) -> bool:
        try:
            return self.get_local_path(storage_key).is_file()
        except ValueError:
            return False


def get_storage_backend() -> StorageBackend:
    """Factory returning the configured storage backend."""
    settings = get_settings()
    if settings.STORAGE_BACKEND.lower() == "local":
        return LocalStorageBackend(settings.LOCAL_STORAGE_PATH)
    # Future S3 / R2 / GCS backend hook
    raise NotImplementedError(
        f"Storage backend '{settings.STORAGE_BACKEND}' is not configured yet. Use STORAGE_BACKEND=local."
    )
