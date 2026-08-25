# backend/alembic/versions/004_files.py
"""files for channel/card"""

from alembic import op
import sqlalchemy as sa

revision = "004_files"
down_revision = "003_cards"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "files",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel_id", sa.Uuid(), sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=True),
        sa.Column("card_id", sa.Uuid(), sa.ForeignKey("cards.id", ondelete="CASCADE"), nullable=True),
        sa.Column("uploader_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=127), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("(channel_id IS NOT NULL) != (card_id IS NOT NULL)", name="ck_files_channel_xor_card"),
        sa.UniqueConstraint("storage_key", name="uq_files_storage_key"),
    )
    op.create_index("ix_files_card_id", "files", ["card_id"])
    op.create_index("ix_files_channel_id", "files", ["channel_id"])
    op.create_index("ix_files_uploader_id", "files", ["uploader_id"])
    op.create_index("ix_files_workspace_id", "files", ["workspace_id"])


def downgrade() -> None:
    op.drop_index("ix_files_workspace_id", table_name="files")
    op.drop_index("ix_files_uploader_id", table_name="files")
    op.drop_index("ix_files_channel_id", table_name="files")
    op.drop_index("ix_files_card_id", table_name="files")
    op.drop_table("files")
