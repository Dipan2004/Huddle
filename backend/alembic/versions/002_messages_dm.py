# backend/alembic/versions/002_messages_dm.py
"""messages + dm channel support"""

from alembic import op
import sqlalchemy as sa

revision = "002_messages_dm"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("channels", recreate="auto") as batch_op:
        batch_op.add_column(sa.Column("is_dm", sa.Boolean(), server_default="false", nullable=False))
        batch_op.add_column(sa.Column("dm_key", sa.String(length=80), nullable=True))
        batch_op.create_unique_constraint("uq_workspace_dm_key", ["workspace_id", "dm_key"])

    op.create_table(
        "messages",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("channel_id", sa.Uuid(), sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_messages_channel_id", "messages", ["channel_id"])
    op.create_index("ix_messages_channel_id_created_at", "messages", ["channel_id", "created_at"])
    op.create_index("ix_messages_created_at", "messages", ["created_at"])
    op.create_index("ix_messages_user_id", "messages", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_messages_user_id", table_name="messages")
    op.drop_index("ix_messages_created_at", table_name="messages")
    op.drop_index("ix_messages_channel_id_created_at", table_name="messages")
    op.drop_index("ix_messages_channel_id", table_name="messages")
    op.drop_table("messages")
    with op.batch_alter_table("channels", recreate="auto") as batch_op:
        batch_op.drop_constraint("uq_workspace_dm_key", type_="unique")
        batch_op.drop_column("dm_key")
        batch_op.drop_column("is_dm")
