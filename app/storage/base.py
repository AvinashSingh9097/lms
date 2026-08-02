from abc import ABC, abstractmethod

from fastapi import UploadFile


class StorageBackend(ABC):
    """Strategy interface for saving uploaded files. Swap implementations
    (local disk, S3, ...) without touching any calling code."""

    @abstractmethod
    def save(self, file: UploadFile, folder: str) -> str:
        """Persist the file under `folder` and return a URL/path to store in the DB."""
        ...
