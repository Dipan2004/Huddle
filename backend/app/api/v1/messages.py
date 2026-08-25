# backend/app/api/v1/messages.py
import uuid

from fastapi import APIRouter, Query, Request
from sqlalchemy import select

from app.api.deps import DbSession, WorkspaceMembership
from app.core.exceptions import Forbidden, NotFound
from app.core.rate_limit import MESSAGE_RATE_LIMIT, limiter
from app.models.channel import Channel
from app.schemas.message import MessageCreate, MessagePage, MessageRead
from app.services.message_service import create_message, list_messages
from app.sockets.manager import sio

router = APIRouter(prefix="/workspaces/{workspace_id}/channels/{channel_id}", tags=["messages"])


async def _ensure_channel(db: DbSession, membership: WorkspaceMembership, channel_id: uuid.UUID) -> Channel:
    ch = await db.scalar(select(Channel).where(Channel.id == channel_id, Channel.workspace_id == membership.workspace_id))
    if ch is None:
        raise NotFound("channel not found")
    if ch.is_dm and ch.dm_key and str(membership.user_id) not in ch.dm_key:
        raise Forbidden("not a participant of this dm")
    return ch


@router.post("/messages", response_model=MessageRead, status_code=201)
@limiter.limit(MESSAGE_RATE_LIMIT)
async def post_message(request: Request, db: DbSession, membership: WorkspaceMembership, channel_id: uuid.UUID, data: MessageCreate) -> MessageRead:
    await _ensure_channel(db, membership, channel_id)
    msg = await create_message(db, channel_id, membership.user_id, data.content)
    payload = {"id": str(msg.id), "channel_id": str(msg.channel_id), "user_id": str(msg.user_id), "content": msg.content, "created_at": msg.created_at.isoformat()}
    try:
        await sio.emit("new_message", payload, room=f"channel:{channel_id}")
    except Exception:
        pass
    return MessageRead.model_validate(msg)


@router.get("/messages", response_model=MessagePage)
async def get_messages(db: DbSession, membership: WorkspaceMembership, channel_id: uuid.UUID, cursor: str | None = Query(default=None), limit: int = Query(default=20, ge=1, le=50)) -> MessagePage:
    await _ensure_channel(db, membership, channel_id)
    messages, next_cursor, has_more = await list_messages(db, channel_id, cursor, limit)
    return MessagePage(messages=[MessageRead.model_validate(m) for m in messages], next_cursor=next_cursor, has_more=has_more)
