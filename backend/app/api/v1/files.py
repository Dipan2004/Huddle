# backend/app/api/v1/files.py
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSession, WorkspaceMembership
from app.integrations.r2_client import R2Client, get_r2_client
from app.schemas.file import FilePresignRequest, FilePresignResponse, FileRead
from app.services.file_service import get_download_url, list_files, presign_upload

router = APIRouter(prefix="/workspaces/{workspace_id}/files", tags=["files"])


def _r2() -> R2Client:
    return get_r2_client()


R2Dep = Annotated[R2Client, Depends(_r2)]


@router.post("/presign", response_model=FilePresignResponse, status_code=201)
async def presign(
    db: DbSession,
    membership: WorkspaceMembership,
    r2: R2Dep,
    workspace_id: uuid.UUID,
    data: FilePresignRequest,
) -> FilePresignResponse:
    file, upload_url, headers = await presign_upload(
        db,
        r2,
        workspace_id,
        membership.user_id,
        data.filename,
        data.mime_type,
        data.size_bytes,
        data.channel_id,
        data.card_id,
    )
    return FilePresignResponse(file_id=file.id, storage_key=file.storage_key, upload_url=upload_url, upload_headers=headers)


@router.get("", response_model=list[FileRead])
async def list_workspace_files(
    db: DbSession,
    membership: WorkspaceMembership,
    workspace_id: uuid.UUID,
    channel_id: uuid.UUID | None = Query(default=None),
    card_id: uuid.UUID | None = Query(default=None),
) -> list[FileRead]:
    files = await list_files(db, workspace_id, channel_id, card_id)
    return [FileRead.model_validate(f) for f in files]


@router.get("/{file_id}/download", response_model=dict)
async def download(
    db: DbSession,
    membership: WorkspaceMembership,
    r2: R2Dep,
    workspace_id: uuid.UUID,
    file_id: uuid.UUID,
) -> dict:
    _, url = await get_download_url(db, r2, workspace_id, file_id)
    return {"download_url": url}
