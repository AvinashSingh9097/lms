import os
import uuid

from fastapi import UploadFile

from app.core.config import settings
from app.storage.base import StorageBackend


class S3StorageBackend(StorageBackend):
    def __init__(self):
        import boto3  # imported lazily so boto3 isn't required unless S3 is actually used

        self._client = boto3.client(
            "s3",
            region_name=settings.AWS_REGION,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
        )

    def save(self, file: UploadFile, folder: str) -> str:
        ext = os.path.splitext(file.filename or "")[1]
        key = f"{folder}/{uuid.uuid4().hex}{ext}"
        self._client.upload_fileobj(file.file, settings.AWS_S3_BUCKET, key)
        return f"https://{settings.AWS_S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/{key}"
