# backend/app/services/message_service.py
import uuid
from datetime import UTC, datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFound
from app.models.message import Message


async def create_message(session: AsyncSession, channel_id: uuid.UUID, user_id: uuid.UUID, content: str) -> Message:
    now = datetime.now(UTC)
    msg = Message(channel_id=channel_id, user_id=user_id, content=content.strip(), created_at=now, updated_at=now)
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    return msg


async def list_messages(session: AsyncSession, channel_id: uuid.UUID, cursor: str | None, limit: int = 20) -> tuple[list[Message], str | None, bool]:
    limit = min(max(limit, 1), 50)
    q = select(Message).where(Message.channel_id == channel_id)
    if cursor:
        try:
            cur_id = uuid.UUID(cursor)
        except ValueError:
            raise NotFound("invalid cursor")
        cur_msg = await session.scalar(select(Message).where(Message.id == cur_id))
        if cur_msg is None:
            raise NotFound("cursor not found")
        q = q.where(or_(Message.created_at < cur_msg.created_at, and_(Message.created_at == cur_msg.created_at, Message.id < cur_msg.id)))
    q = q.order_by(Message.created_at.desc(), Message.id.desc()).limit(limit + 1)
    rows = list(await session.scalars(q))
    has_more = len(rows) > limit
    page = rows[:limit]
    page.reverse()
    next_cursor = str(rows[limit - 1].id) if has_more else None
    return page, next_cursor, has_more
