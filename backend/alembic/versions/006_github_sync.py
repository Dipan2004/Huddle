# backend/alembic/versions/006_github_sync.py
"""github connections + card checkpoint keys"""

from alembic import op
import sqlalchemy as sa

revision = "006_github_sync"
down_revision = "005_search_audit"
branch_labels = None
depends_on = None


_NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def upgrade() -> None:
    with op.batch_alter_table("cards", recreate="auto", naming_convention=_NAMING) as batch_op:
        batch_op.add_column(sa.Column("card_key", sa.String(length=32), nullable=True))
        batch_op.create_unique_constraint("uq_cards_board_card_key", ["board_id", "card_key"])
    op.create_index("ix_cards_card_key", "cards", ["card_key"])

    op.create_table(
        "github_connections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("installation_id", sa.Integer(), nullable=False),
        sa.Column("repo_full_name", sa.String(length=255), nullable=False),
        sa.Column("default_branch", sa.String(length=255), server_default="main", nullable=False),
        sa.UniqueConstraint("workspace_id", name="uq_github_connections_workspace"),
        sa.UniqueConstraint("repo_full_name", name="uq_github_connections_repo"),
    )


def downgrade() -> None:
    op.drop_table("github_connections")
    op.drop_index("ix_cards_card_key", table_name="cards")
    with op.batch_alter_table("cards", recreate="auto", naming_convention=_NAMING) as batch_op:
        batch_op.drop_constraint("uq_cards_board_card_key", type_="unique")
        batch_op.drop_column("card_key")
