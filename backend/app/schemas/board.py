# backend/app/schemas/board.py
import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class CardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    column_id: uuid.UUID
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None
    position: int | None = Field(default=None, ge=0)
    card_key: str | None = Field(default=None, min_length=2, max_length=32)


class CardUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    column_id: uuid.UUID | None = None
    assignee_id: uuid.UUID | None = None
    due_date: date | None = None
    position: int | None = Field(default=None, ge=0)
    card_key: str | None = Field(default=None, min_length=2, max_length=32)


class CardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    board_id: uuid.UUID
    column_id: uuid.UUID
    title: str
    description: str | None
    assignee_id: uuid.UUID | None
    due_date: date | None
    position: int
    card_key: str | None = None
    created_at: datetime
    updated_at: datetime


class BoardColumnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    key: str
    position: int


class BoardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    created_at: datetime
    updated_at: datetime


class BoardDetailRead(BoardRead):
    columns: list[BoardColumnRead]
    cards: list[CardRead]
