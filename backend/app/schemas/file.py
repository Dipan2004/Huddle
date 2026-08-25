# backend/app/schemas/file.py
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FilePresignRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=1, max_length=127)
    size_bytes: int = Field(ge=1)
    channel_id: uuid.UUID | None = None
    card_id: uuid.UUID | None = None


class FilePresignResponse(BaseModel):
    file_id: uuid.UUID
    storage_key: str
    upload_url: str
    upload_headers: dict[str, str]
    download_url: str | None = None


class FileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    channel_id: uuid.UUID | None
    card_id: uuid.UUID | None
    uploader_id: uuid.UUID
    filename: str
    original_filename: str
    mime_type: str
    size_bytes: int
    storage_key: str
    created_at: datetime
