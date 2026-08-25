# backend/alembic/versions/003_cards.py
"""cards for kanban board"""

from alembic import op
import sqlalchemy as sa

revision = "003_cards"
down_revision = "002_messages_dm"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cards",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("board_id", sa.Uuid(), sa.ForeignKey("boards.id", ondelete="CASCADE"), nullable=False),
        sa.Column("column_id", sa.Uuid(), sa.ForeignKey("board_columns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("assignee_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("column_id", "position", name="uq_cards_column_position"),
    )
    op.create_index("ix_cards_assignee_id", "cards", ["assignee_id"])
    op.create_index("ix_cards_board_id", "cards", ["board_id"])
    op.create_index("ix_cards_column_id", "cards", ["column_id"])
    op.create_index("ix_cards_column_id_position", "cards", ["column_id", "position"])


def downgrade() -> None:
    op.drop_index("ix_cards_column_id_position", table_name="cards")
    op.drop_index("ix_cards_column_id", table_name="cards")
    op.drop_index("ix_cards_board_id", table_name="cards")
    op.drop_index("ix_cards_assignee_id", table_name="cards")
    op.drop_table("cards")
