# backend/app/services/board_service.py
import uuid
from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import Forbidden, NotFound
from app.models.board import Board, BoardColumn, Card
from app.models.membership import Membership


async def _get_board(session: AsyncSession, workspace_id: uuid.UUID, board_id: uuid.UUID) -> Board:
    board = await session.scalar(
        select(Board)
        .options(selectinload(Board.columns), selectinload(Board.cards))
        .where(Board.id == board_id, Board.workspace_id == workspace_id)
    )
    if board is None:
        raise NotFound("board not found")
    return board


async def _get_column(session: AsyncSession, board_id: uuid.UUID, column_id: uuid.UUID) -> BoardColumn:
    col = await session.scalar(select(BoardColumn).where(BoardColumn.id == column_id, BoardColumn.board_id == board_id))
    if col is None:
        raise NotFound("column not found")
    return col


async def _ensure_assignee(session: AsyncSession, workspace_id: uuid.UUID, assignee_id: uuid.UUID | None):
    if assignee_id is None:
        return
    mem = await session.scalar(select(Membership).where(Membership.workspace_id == workspace_id, Membership.user_id == assignee_id))
    if mem is None:
        raise Forbidden("assignee must be a workspace member")


async def list_boards(session: AsyncSession, workspace_id: uuid.UUID) -> list[Board]:
    rows = await session.scalars(
        select(Board).options(selectinload(Board.columns), selectinload(Board.cards)).where(Board.workspace_id == workspace_id)
    )
    return list(rows.all())


async def get_board_detail(session: AsyncSession, workspace_id: uuid.UUID, board_id: uuid.UUID) -> Board:
    return await _get_board(session, workspace_id, board_id)


async def _increment_positions(session: AsyncSession, column_id: uuid.UUID, start: int):
    # shift up by 1 without violating (column_id, position) unique constraint
    # use a temporary high offset to avoid intermediate duplicates (works on both Postgres and SQLite)
    await session.execute(update(Card).where(Card.column_id == column_id, Card.position >= start).values(position=Card.position + 1000))
    await session.execute(update(Card).where(Card.column_id == column_id, Card.position >= start + 1000).values(position=Card.position - 999))


async def create_card(session: AsyncSession, workspace_id: uuid.UUID, board_id: uuid.UUID, title: str, description: str | None, column_id: uuid.UUID, assignee_id: uuid.UUID | None, due_date: date | None, position: int | None, card_key: str | None = None) -> Card:
    from datetime import datetime, UTC

    board = await _get_board(session, workspace_id, board_id)
    col = await _get_column(session, board.id, column_id)
    await _ensure_assignee(session, workspace_id, assignee_id)
    for attempt in range(3):
        try:
            await session.execute(select(Card.id).where(Card.column_id == column_id).with_for_update())
            q = select(func.max(Card.position)).where(Card.column_id == column_id)
            max_pos = await session.scalar(q)
            max_pos = -1 if max_pos is None else max_pos
            if position is None:
                pos = max_pos + 1
            else:
                pos = max(0, min(position, max_pos + 1))
                if pos <= max_pos:
                    await _increment_positions(session, column_id, pos)
            now = datetime.now(UTC)
            card = Card(board_id=board.id, column_id=col.id, title=title.strip(), description=description, assignee_id=assignee_id, due_date=due_date, position=pos, created_at=now, updated_at=now, card_key=(card_key.upper() if card_key else None))
            session.add(card)
            await session.commit()
            return card
        except IntegrityError:
            await session.rollback()
            if attempt == 2:
                raise
            continue
    raise IntegrityError("failed to create card after retries", None, None)


async def update_card(session: AsyncSession, workspace_id: uuid.UUID, board_id: uuid.UUID, card_id: uuid.UUID, title: str | None, description: str | None, column_id: uuid.UUID | None, assignee_id: uuid.UUID | None, due_date: date | None, position: int | None, clear_assignee: bool = False, clear_due: bool = False, card_key: str | None = None, clear_card_key: bool = False) -> Card:
    card = await session.scalar(select(Card).where(Card.id == card_id, Card.board_id == board_id).with_for_update())
    if card is None:
        raise NotFound("card not found")
    board = await _get_board(session, workspace_id, board_id)
    _ = board
    if title is not None:
        card.title = title.strip()
    if description is not None:
        card.description = description
    if clear_card_key:
        card.card_key = None
    elif card_key is not None:
        card.card_key = card_key.upper()
    if clear_assignee:
        card.assignee_id = None
    elif assignee_id is not None:
        await _ensure_assignee(session, workspace_id, assignee_id)
        card.assignee_id = assignee_id
    if clear_due:
        card.due_date = None
    elif due_date is not None:
        card.due_date = due_date
    target_column_id = column_id if column_id is not None else card.column_id
    if target_column_id != card.column_id or position is not None:
        for attempt in range(3):
            try:
                await _move_card_position(session, card, target_column_id, position)
                break
            except IntegrityError:
                await session.rollback()
                # re-fetch card after rollback
                card = await session.scalar(select(Card).where(Card.id == card_id, Card.board_id == board_id).with_for_update())
                if card is None:
                    raise NotFound("card not found")
                if attempt == 2:
                    raise
                continue
    await session.commit()
    await session.refresh(card)
    return card


async def _move_card_position(session: AsyncSession, card: Card, target_column_id: uuid.UUID, target_pos: int | None):
    await _get_column(session, card.board_id, target_column_id)
    old_col = card.column_id
    old_pos = card.position
    if target_column_id == old_col and target_pos is None:
        return
    if target_column_id == old_col:
        await session.execute(select(Card.id).where(Card.column_id == old_col).with_for_update())
        q = select(func.max(Card.position)).where(Card.column_id == old_col)
        max_pos = await session.scalar(q)
        max_pos = -1 if max_pos is None else max_pos
        new_pos = max(0, min(target_pos if target_pos is not None else old_pos, max_pos))
        if new_pos == old_pos:
            return
        card.position = -1
        await session.flush()
        if new_pos < old_pos:
            await session.execute(update(Card).where(Card.column_id == old_col, Card.position >= new_pos, Card.position < old_pos).values(position=Card.position + 1000))
            await session.execute(update(Card).where(Card.column_id == old_col, Card.position >= new_pos + 1000, Card.position < old_pos + 1000).values(position=Card.position - 999))
        else:
            await session.execute(update(Card).where(Card.column_id == old_col, Card.position > old_pos, Card.position <= new_pos).values(position=Card.position + 1000))
            await session.execute(update(Card).where(Card.column_id == old_col, Card.position > old_pos + 1000, Card.position <= new_pos + 1000).values(position=Card.position - 1001))
        card.position = new_pos
        await session.flush()
        return
    # cross-column: lock both columns, shift source down via two-step to avoid UNIQUE clash
    await session.execute(select(Card.id).where(Card.column_id.in_([old_col, target_column_id])).with_for_update())
    await session.execute(update(Card).where(Card.column_id == old_col, Card.position > old_pos).values(position=Card.position + 1000))
    await session.execute(update(Card).where(Card.column_id == old_col, Card.position > old_pos + 1000).values(position=Card.position - 1001))
    await session.flush()
    q = select(func.max(Card.position)).where(Card.column_id == target_column_id)
    max_pos = await session.scalar(q)
    max_pos = -1 if max_pos is None else max_pos
    if target_pos is None:
        new_pos = max_pos + 1
    else:
        new_pos = max(0, min(target_pos, max_pos + 1))
        if new_pos <= max_pos:
            await _increment_positions(session, target_column_id, new_pos)
    card.column_id = target_column_id
    card.position = new_pos
    await session.flush()


async def delete_card(session: AsyncSession, workspace_id: uuid.UUID, board_id: uuid.UUID, card_id: uuid.UUID) -> None:
    card = await session.scalar(select(Card).where(Card.id == card_id, Card.board_id == board_id).with_for_update())
    if card is None:
        raise NotFound("card not found")
    await _get_board(session, workspace_id, board_id)
    col_id = card.column_id
    pos = card.position
    await session.execute(select(Card.id).where(Card.column_id == col_id).with_for_update())
    await session.delete(card)
    await session.flush()
    await session.execute(update(Card).where(Card.column_id == col_id, Card.position > pos).values(position=Card.position + 1000))
    await session.execute(update(Card).where(Card.column_id == col_id, Card.position > pos + 1000).values(position=Card.position - 1001))
    await session.commit()
