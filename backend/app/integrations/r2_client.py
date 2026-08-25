# backend/app/integrations/r2_client.py
import uuid
from typing import Protocol

import boto3
from botocore.client import Config

from app.config import get_settings

settings = get_settings()


class R2Client(Protocol):
    def presigned_upload(self, storage_key: str, mime_type: str, size_bytes: int) -> tuple[str, dict[str, str]]: ...
    def presigned_download(self, storage_key: str, filename: str) -> str: ...


class BotoR2Client:
    def __init__(self) -> None:
        self._client = boto3.client(
            "s3",
            endpoint_url=settings.r2_endpoint_url,
            aws_access_key_id=settings.r2_access_key_id,
            aws_secret_access_key=settings.r2_secret_access_key,
            config=Config(signature_version="s3v4", region_name="auto"),
        )
        self._bucket = settings.r2_bucket_name

    def presigned_upload(self, storage_key: str, mime_type: str, size_bytes: int) -> tuple[str, dict[str, str]]:
        url = self._client.generate_presigned_url(
            "put_object",
            Params={"Bucket": self._bucket, "Key": storage_key, "ContentType": mime_type, "ContentLength": size_bytes},
            ExpiresIn=settings.r2_presign_expires,
        )
        return url, {"Content-Type": mime_type, "Content-Length": str(size_bytes)}

    def presigned_download(self, storage_key: str, filename: str) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self._bucket, "Key": storage_key, "ResponseContentDisposition": f'attachment; filename="{filename}"'},
            ExpiresIn=settings.r2_presign_expires,
        )


class FakeR2Client:
    def __init__(self) -> None:
        self._expected: dict[str, tuple[str, int]] = {}

    def presigned_upload(self, storage_key: str, mime_type: str, size_bytes: int) -> tuple[str, dict[str, str]]:
        self._expected[storage_key] = (mime_type, size_bytes)
        return f"https://fake.r2/{storage_key}?upload&mime={mime_type}&size={size_bytes}", {"Content-Type": mime_type, "Content-Length": str(size_bytes)}

    def presigned_download(self, storage_key: str, filename: str) -> str:
        return f"https://fake.r2/{storage_key}?download&filename={filename}"

    def validate_upload(self, storage_key: str, mime_type: str, size_bytes: int) -> bool:
        exp = self._expected.get(storage_key)
        if exp is None:
            return False
        return exp == (mime_type, size_bytes)


def get_r2_client() -> R2Client:
    if settings.env == "testing":
        return FakeR2Client()
    if settings.r2_access_key_id.startswith("test-"):
        if settings.is_production:
            raise RuntimeError("R2 not configured: test credentials in production")
        return FakeR2Client()
    try:
        return BotoR2Client()
    except Exception:
        if settings.is_production:
            raise
        return FakeR2Client()


def build_storage_key(workspace_id: uuid.UUID, filename: str) -> str:
    safe = filename.replace("/", "_").replace("\\", "_")
    return f"workspaces/{workspace_id}/{uuid.uuid4().hex}/{safe}"
