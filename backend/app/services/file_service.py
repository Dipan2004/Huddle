# backend/app/services/file_service.py
import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import Forbidden, NotFound
from app.integrations.r2_client import R2Client, build_storage_key
from app.models.board import Card
from app.models.channel import Channel
from app.models.file import FileRecord
from app.models.membership import Membership

settings = get_settings()
_ALLOWED = {m.strip() for m in settings.allowed_mime_types.split(",") if m.strip()}
_FILENAME_RE = re.compile(r"^[^/\\]+$")


def _validate_file(filename: str, mime_type: str, size_bytes: int) -> None:
    if size_bytes > settings.max_file_size_bytes:
        raise Forbidden(f"file too large: {size_bytes} > {settings.max_file_size_bytes} (25MB cap)")
    if len(filename) > 255 or not _FILENAME_RE.match(filename):
        raise Forbidden("invalid filename")
    if mime_type not in _ALLOWED:
        # allow any image/*, text/*, video/* if prefix matches
        prefix = mime_type.split("/")[0] + "/*"
        if prefix not in {"image/*", "text/*", "video/*"} and mime_type not in _ALLOWED:
            raise Forbidden(f"mime type not allowed: {mime_type}")


async def presign_upload(
    session: AsyncSession,
    r2: R2Client,
    workspace_id: uuid.UUID,
    uploader_id: uuid.UUID,
    filename: str,
    mime_type: str,
    size_bytes: int,
    channel_id: uuid.UUID | None,
    card_id: uuid.UUID | None,
) -> tuple[FileRecord, str, dict[str, str]]:
    if (channel_id is None) == (card_id is None):
        raise Forbidden("exactly one of channel_id or card_id must be set")
    _validate_file(filename, mime_type, size_bytes)
    mem = await session.scalar(select(Membership).where(Membership.workspace_id == workspace_id, Membership.user_id == uploader_id))
    if mem is None:
        raise Forbidden("not a workspace member")
    if channel_id is not None:
        ch = await session.scalar(select(Channel).where(Channel.id == channel_id, Channel.workspace_id == workspace_id))
        if ch is None:
            raise NotFound("channel not found")
        if ch.is_dm and ch.dm_key and str(uploader_id) not in ch.dm_key:
            raise Forbidden("not a participant of this dm")
    if card_id is not None:
        card = await session.scalar(select(Card).where(Card.id == card_id))
        if card is None:
            raise NotFound("card not found")
        # verify card's board belongs to workspace
        from app.models.board import Board

        board = await session.scalar(select(Board).where(Board.id == card.board_id, Board.workspace_id == workspace_id))
        if board is None:
            raise NotFound("card not in this workspace")
    storage_key = build_storage_key(workspace_id, filename)
    file = FileRecord(
        workspace_id=workspace_id,
        channel_id=channel_id,
        card_id=card_id,
        uploader_id=uploader_id,
        filename=storage_key.split("/")[-1],
        original_filename=filename,
        mime_type=mime_type,
        size_bytes=size_bytes,
        storage_key=storage_key,
    )
    session.add(file)
    await session.commit()
    await session.refresh(file)
    upload_url, headers = r2.presigned_upload(storage_key, mime_type, size_bytes)
    return file, upload_url, headers


async def list_files(session: AsyncSession, workspace_id: uuid.UUID, channel_id: uuid.UUID | None, card_id: uuid.UUID | None) -> list[FileRecord]:
    q = select(FileRecord).where(FileRecord.workspace_id == workspace_id).order_by(FileRecord.created_at.desc())
    if channel_id is not None:
        q = q.where(FileRecord.channel_id == channel_id)
    if card_id is not None:
        q = q.where(FileRecord.card_id == card_id)
    rows = await session.scalars(q)
    return list(rows.all())


async def get_download_url(session: AsyncSession, r2: R2Client, workspace_id: uuid.UUID, file_id: uuid.UUID) -> tuple[FileRecord, str]:
    file = await session.scalar(select(FileRecord).where(FileRecord.id == file_id, FileRecord.workspace_id == workspace_id))
    if file is None:
        raise NotFound("file not found")
    url = r2.presigned_download(file.storage_key, file.original_filename)
    return file, url
