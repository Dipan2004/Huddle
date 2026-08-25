# backend/app/schemas/auth.py
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    display_name: str
    is_active: bool
    created_at: datetime


class MagicLinkRequest(BaseModel):
    email: EmailStr
    workspace_id: uuid.UUID | None = None


class MagicLinkConsume(BaseModel):
    token: str = Field(min_length=16)
    display_name: str | None = Field(default=None, max_length=120)