# backend/app/services/search_service.py
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.board import Board, Card
from app.models.channel import Channel
from app.models.message import Message


async def _dm_participating_ids(session: AsyncSession, workspace_id: uuid.UUID, user_id: uuid.UUID) -> set[uuid.UUID]:
    rows = await session.scalars(
        select(Channel.id).where(
            Channel.workspace_id == workspace_id,
            Channel.is_dm == True,  # noqa: E712
            Channel.dm_key.contains(str(user_id)),
        )
    )
    return set(rows.all())


async def search_workspace(session: AsyncSession, workspace_id: uuid.UUID, user_id: uuid.UUID, query: str, limit: int = 20):
    """Workspace-scoped full-text search over messages + card titles (PRD §5.6).

    to_tsvector/plainto_tsquery on Postgres; case-insensitive LIKE elsewhere
    (tests run on SQLite). Messages in DM channels only surface when the searcher
    is a participant of that DM.
    """
    limit = min(max(limit, 1), 50)
    q = query.strip()
    if not q:
        return {"messages": [], "cards": [], "query": q}

    is_pg = session.bind.dialect.name == "postgresql"

    # --- messages (workspace channels; DMs filtered to participant) ---
    mq = select(Message).where(
        Message.channel_id.in_(select(Channel.id).where(Channel.workspace_id == workspace_id))
    )
    participating = await _dm_participating_ids(session, workspace_id, user_id)

    # filter out non-participant DMs via a NOT IN subquery
    all_dm_subq = (
        select(Channel.id)
        .where(Channel.workspace_id == workspace_id, Channel.is_dm == True)  # noqa: E712
    )
    if participating:
        from sqlalchemy import except_

        hidden_subq = except_(all_dm_subq, select(Channel.id).where(Channel.id.in_(participating)))
        mq = mq.where(Message.channel_id.not_in(hidden_subq))
    else:
        mq = mq.where(Message.channel_id.not_in(all_dm_subq))

    if is_pg:
        from sqlalchemy import text as sa_text

        mq = mq.where(sa_text("to_tsvector('english', content) @@ plainto_tsquery('english', :q)")).params(q=q)
    else:
        mq = mq.where(Message.content.ilike(f"%{q}%"))
    mq = mq.order_by(Message.created_at.desc()).limit(limit)
    messages = (await session.scalars(mq)).all()

    # --- cards (workspace boards) ---
    cq = select(Card).join(Board, Card.board_id == Board.id).where(Board.workspace_id == workspace_id)
    if is_pg:
        from sqlalchemy import text as sa_text

        cq = cq.where(sa_text("to_tsvector('english', title) @@ plainto_tsquery('english', :q)")).params(q=q)
    else:
        cq = cq.where(Card.title.ilike(f"%{q}%"))
    cq = cq.order_by(Card.updated_at.desc()).limit(limit)
    cards = (await session.scalars(cq)).all()

    return {"messages": list(messages), "cards": list(cards), "query": q}
