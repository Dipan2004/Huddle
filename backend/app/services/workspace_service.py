# backend/app/services/workspace_service.py
import re
import secrets
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.board import Board, BoardColumn
from app.models.channel import Channel
from app.models.enums import BOARD_COLUMN_SEED, WorkspaceRole
from app.models.membership import Membership
from app.models.user import User
from app.models.workspace import Workspace

_SLUG_INVALID_CHARS = re.compile(r"[^a-z0-9]+")
_DEFAULT_CHANNEL_NAME = "general"


def _build_slug(name: str) -> str:
    base = _SLUG_INVALID_CHARS.sub("-", name.strip().lower()).strip("-") or "workspace"
    return f"{base}-{secrets.token_hex(3)}"


async def create_workspace_with_seed(session: AsyncSession, owner: User, name: str) -> Workspace:
    workspace = Workspace(name=name, slug=_build_slug(name))
    session.add(workspace)
    await session.flush()

    session.add(Membership(user_id=owner.id, workspace_id=workspace.id, role=WorkspaceRole.OWNER))
    session.add(Channel(workspace_id=workspace.id, name=_DEFAULT_CHANNEL_NAME, is_private=False))

    board = Board(workspace_id=workspace.id, name=f"{name} board")
    session.add(board)
    await session.flush()

    for key, column_name, position in BOARD_COLUMN_SEED:
        session.add(BoardColumn(board_id=board.id, key=key, name=column_name, position=position))

    await session.commit()
    return await get_workspace_detail(session, workspace.id)


async def get_workspace_detail(session: AsyncSession, workspace_id: uuid.UUID) -> Workspace:
    result = await session.scalar(
        select(Workspace)
        .options(
            selectinload(Workspace.channels),
            selectinload(Workspace.boards).selectinload(Board.columns),
        )
        .where(Workspace.id == workspace_id)
    )
    assert result is not None
    return result


async def list_user_workspaces(session: AsyncSession, user_id: uuid.UUID) -> list[Membership]:
    result = await session.scalars(
        select(Membership)
        .options(selectinload(Membership.workspace))
        .where(Membership.user_id == user_id)
        .order_by(Membership.created_at.desc())
    )
    return list(result.all())


async def list_workspace_members(session: AsyncSession, workspace_id: uuid.UUID) -> list[Membership]:
    result = await session.scalars(
        select(Membership).options(selectinload(Membership.user)).where(Membership.workspace_id == workspace_id).order_by(Membership.created_at.asc())
    )
    return list(result.all())