import os
import uuid

from fastapi import UploadFile

from app.core.config import settings
from app.storage.base import StorageBackend


class LocalStorageBackend(StorageBackend):
    def save(self, file: UploadFile, folder: str) -> str:
        folder_path = os.path.join(settings.LOCAL_UPLOAD_DIR, folder)
        os.makedirs(folder_path, exist_ok=True)

        ext = os.path.splitext(file.filename or "")[1]
        filename = f"{uuid.uuid4().hex}{ext}"
        path = os.path.join(folder_path, filename)

        with open(path, "wb") as f:
            f.write(file.file.read())
        return path
