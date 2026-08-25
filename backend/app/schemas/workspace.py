# backend/app/schemas/workspace.py
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import WorkspaceRole
from app.schemas.auth import UserRead


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class ChannelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    is_private: bool


class BoardColumnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    position: int


class BoardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    columns: list[BoardColumnRead]


class WorkspaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    created_at: datetime


class WorkspaceDetailRead(WorkspaceRead):
    channels: list[ChannelRead]
    boards: list[BoardRead]


class MembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    workspace: WorkspaceRead
    role: WorkspaceRole


class WorkspaceMemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserRead
    role: WorkspaceRole
    user_id: uuid.UUID
    workspace_id: uuid.UUID


class RoleUpdate(BaseModel):
    role: WorkspaceRole


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID | None
    actor_id: uuid.UUID
    action: str
    target_type: str
    target_id: uuid.UUID | None
    detail: str | None
    created_at: datetime