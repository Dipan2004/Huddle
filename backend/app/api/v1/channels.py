# backend/app/api/v1/channels.py
import uuid

from fastapi import APIRouter, Request
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession, WorkspaceMembership
from app.core.exceptions import Forbidden, NotFound
from app.core.rate_limit import limiter
from app.models.channel import Channel
from app.schemas.channel import ChannelCreate, ChannelRead, DMCreate

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["channels"])


@router.get("/channels", response_model=list[ChannelRead])
async def list_channels(db: DbSession, membership: WorkspaceMembership) -> list[ChannelRead]:
    rows = await db.scalars(select(Channel).where(Channel.workspace_id == membership.workspace_id, Channel.is_dm == False).order_by(Channel.created_at.asc()))  # noqa: E712
    return [ChannelRead.model_validate(c) for c in rows.all()]


@router.post("/channels", response_model=ChannelRead, status_code=201)
async def create_channel(db: DbSession, membership: WorkspaceMembership, data: ChannelCreate) -> ChannelRead:
    ch = Channel(workspace_id=membership.workspace_id, name=data.name.strip(), is_private=data.is_private, is_dm=False)
    db.add(ch)
    await db.commit()
    await db.refresh(ch)
    return ChannelRead.model_validate(ch)


@router.post("/dms", response_model=ChannelRead, status_code=201)
async def get_or_create_dm(db: DbSession, current_user: CurrentUser, membership: WorkspaceMembership, data: DMCreate) -> ChannelRead:
    target_id = data.user_id
    if target_id == current_user.id:
        raise Forbidden("cannot dm yourself")
    pair = sorted([str(current_user.id), str(target_id)])
    dm_key = f"{pair[0]}:{pair[1]}"
    existing = await db.scalar(select(Channel).where(Channel.workspace_id == membership.workspace_id, Channel.dm_key == dm_key))
    if existing:
        return ChannelRead.model_validate(existing)
    ch = Channel(workspace_id=membership.workspace_id, name=f"dm-{dm_key[:8]}", is_private=True, is_dm=True, dm_key=dm_key)
    db.add(ch)
    await db.commit()
    await db.refresh(ch)
    return ChannelRead.model_validate(ch)


@router.get("/dms", response_model=list[ChannelRead])
async def list_dms(db: DbSession, current_user: CurrentUser, membership: WorkspaceMembership) -> list[ChannelRead]:
    rows = await db.scalars(select(Channel).where(Channel.workspace_id == membership.workspace_id, Channel.is_dm == True, Channel.dm_key.contains(str(current_user.id))))  # noqa: E712
    return [ChannelRead.model_validate(c) for c in rows.all()]


@router.get("/channels/{channel_id}", response_model=ChannelRead)
async def get_channel(db: DbSession, membership: WorkspaceMembership, channel_id: uuid.UUID) -> ChannelRead:
    ch = await db.scalar(select(Channel).where(Channel.id == channel_id, Channel.workspace_id == membership.workspace_id))
    if ch is None:
        raise NotFound("channel not found")
    if ch.is_dm and ch.dm_key and str(membership.user_id) not in ch.dm_key:
        raise Forbidden("not a participant of this dm")
    return ChannelRead.model_validate(ch)
