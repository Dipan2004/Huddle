# backend/app/models/board.py
import uuid
from datetime import date

import sqlalchemy as sa
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import BoardColumnKey


class Board(TimestampMixin, Base):
    __tablename__ = "boards"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    workspace: Mapped["Workspace"] = relationship(back_populates="boards")
    columns: Mapped[list["BoardColumn"]] = relationship(
        back_populates="board", cascade="all, delete-orphan", order_by="BoardColumn.position"
    )
    cards: Mapped[list["Card"]] = relationship(back_populates="board", cascade="all, delete-orphan", order_by="Card.position")


class BoardColumn(TimestampMixin, Base):
    __tablename__ = "board_columns"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    board_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), index=True)
    key: Mapped[BoardColumnKey] = mapped_column(
        sa.Enum(BoardColumnKey, native_enum=False, validate_strings=True), nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    board: Mapped["Board"] = relationship(back_populates="columns")
    cards: Mapped[list["Card"]] = relationship(back_populates="column", cascade="all, delete-orphan", order_by="Card.position")


class Card(TimestampMixin, Base):
    __tablename__ = "cards"
    __table_args__ = (
        sa.UniqueConstraint("column_id", "position", name="uq_cards_column_position"),
        sa.UniqueConstraint("board_id", "card_key", name="uq_cards_board_card_key"),
        sa.Index("ix_cards_column_id_position", "column_id", "position"),
        sa.Index("ix_cards_assignee_id", "assignee_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    board_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("boards.id", ondelete="CASCADE"), nullable=False, index=True)
    column_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("board_columns.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(sa.Text(), nullable=True)
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_date: Mapped[date | None] = mapped_column(sa.Date(), nullable=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    card_key: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)

    board: Mapped["Board"] = relationship(back_populates="cards")
    column: Mapped["BoardColumn"] = relationship(back_populates="cards")
    assignee: Mapped["User | None"] = relationship()