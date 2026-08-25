# backend/app/models/github.py
import uuid

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GithubConnection(Base):
    __tablename__ = "github_connections"
    __table_args__ = (
        UniqueConstraint("workspace_id", name="uq_github_connections_workspace"),
        UniqueConstraint("repo_full_name", name="uq_github_connections_repo"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    workspace_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    installation_id: Mapped[int] = mapped_column(nullable=False)
    repo_full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    default_branch: Mapped[str] = mapped_column(String(255), nullable=False, default="main")

    workspace: Mapped["Workspace"] = relationship(back_populates="github_connection")
