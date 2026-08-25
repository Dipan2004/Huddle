# backend/app/api/v1/boards.py
import uuid
from datetime import date

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.api.deps import DbSession, WorkspaceMembership
from app.schemas.board import BoardDetailRead, BoardRead, CardCreate, CardRead, CardUpdate
from app.services.board_service import create_card, delete_card, get_board_detail, list_boards, update_card

router = APIRouter(prefix="/workspaces/{workspace_id}/boards", tags=["boards"])


@router.get("", response_model=list[BoardRead])
async def list_workspace_boards(db: DbSession, membership: WorkspaceMembership) -> list[BoardRead]:
    boards = await list_boards(db, membership.workspace_id)
    return [BoardRead.model_validate(b) for b in boards]


@router.get("/{board_id}", response_model=BoardDetailRead)
async def get_board(db: DbSession, membership: WorkspaceMembership, board_id: uuid.UUID) -> BoardDetailRead:
    board = await get_board_detail(db, membership.workspace_id, board_id)
    return BoardDetailRead.model_validate(board)


@router.post("/{board_id}/cards", response_model=CardRead, status_code=201)
async def create_board_card(db: DbSession, membership: WorkspaceMembership, board_id: uuid.UUID, data: CardCreate) -> CardRead:
    card = await create_card(db, membership.workspace_id, board_id, data.title, data.description, data.column_id, data.assignee_id, data.due_date, data.position, data.card_key)
    return CardRead(
        id=card.id,
        board_id=card.board_id,
        column_id=card.column_id,
        title=card.title,
        description=card.description,
        assignee_id=card.assignee_id,
        due_date=card.due_date,
        position=card.position,
        card_key=card.card_key,
        created_at=card.created_at,
        updated_at=card.updated_at,
    )


class MovePayload(BaseModel):
    column_id: uuid.UUID | None = None
    position: int | None = None


@router.patch("/{board_id}/cards/{card_id}", response_model=CardRead)
async def patch_card(db: DbSession, membership: WorkspaceMembership, board_id: uuid.UUID, card_id: uuid.UUID, data: CardUpdate) -> CardRead:
    has_assignee = "assignee_id" in data.model_fields_set
    has_due = "due_date" in data.model_fields_set
    has_key = "card_key" in data.model_fields_set
    clear_assignee = has_assignee and data.assignee_id is None
    clear_due = has_due and data.due_date is None
    card = await update_card(
        db,
        membership.workspace_id,
        board_id,
        card_id,
        title=data.title,
        description=data.description,
        column_id=data.column_id,
        assignee_id=data.assignee_id if has_assignee and not clear_assignee else None,
        due_date=data.due_date if has_due and not clear_due else None,
        position=data.position,
        clear_assignee=clear_assignee,
        clear_due=clear_due,
        card_key=data.card_key if has_key and data.card_key else None,
        clear_card_key=has_key and data.card_key is None,
    )
    return CardRead(
        id=card.id,
        board_id=card.board_id,
        column_id=card.column_id,
        title=card.title,
        description=card.description,
        assignee_id=card.assignee_id,
        due_date=card.due_date,
        position=card.position,
        card_key=card.card_key,
        created_at=card.created_at,
        updated_at=card.updated_at,
    )


@router.delete("/{board_id}/cards/{card_id}", status_code=204)
async def remove_card(db: DbSession, membership: WorkspaceMembership, board_id: uuid.UUID, card_id: uuid.UUID) -> None:
    await delete_card(db, membership.workspace_id, board_id, card_id)
