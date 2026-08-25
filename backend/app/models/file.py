# backend/app/models/file.py
import uuid

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class FileRecord(TimestampMixin, Base):
    __tablename__ = "files"
    __table_args__ = (
        CheckConstraint("(channel_id IS NOT NULL) != (card_id IS NOT NULL)", name="ck_files_channel_xor_card"),
        Index("ix_files_workspace_id", "workspace_id"),
        Index("ix_files_channel_id", "channel_id"),
        Index("ix_files_card_id", "card_id"),
        Index("ix_files_uploader_id", "uploader_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    channel_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("channels.id", ondelete="CASCADE"), nullable=True)
    card_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("cards.id", ondelete="CASCADE"), nullable=True)
    uploader_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(127), nullable=False)
    size_bytes: Mapped[int] = mapped_column(nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)

    workspace: Mapped["Workspace"] = relationship()
    channel: Mapped["Channel | None"] = relationship()
    card: Mapped["Card | None"] = relationship()
    uploader: Mapped["User"] = relationship()
