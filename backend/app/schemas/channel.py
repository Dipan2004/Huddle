# backend/app/schemas/channel.py
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    is_private: bool = False


class DMCreate(BaseModel):
    user_id: uuid.UUID


class ChannelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    is_private: bool
    is_dm: bool
    dm_key: str | None = None
    created_at: datetime
    updated_at: datetime
