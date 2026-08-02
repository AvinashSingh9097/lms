from functools import lru_cache

from app.core.config import settings
from app.storage.base import StorageBackend
from app.storage.local import LocalStorageBackend


@lru_cache
def get_storage() -> StorageBackend:
    """FastAPI dependency: returns the configured storage backend (singleton)."""
    if settings.AWS_S3_BUCKET:
        from app.storage.s3 import S3StorageBackend

        return S3StorageBackend()
    return LocalStorageBackend()
