# backend/alembic/versions/005_search_audit.py
"""full-text search indexes + audit_logs"""

from alembic import op
import sqlalchemy as sa

revision = "005_search_audit"
down_revision = "004_files"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Postgres full-text indexes (PRD §5.6). SQLite has no tsvector; the search
    # service degrades to LIKE there, so these are PG-only and dialect-guarded.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE INDEX IF NOT EXISTS ix_messages_fts ON messages USING gin (to_tsvector('english', content))")
        op.execute("CREATE INDEX IF NOT EXISTS ix_cards_title_fts ON cards USING gin (to_tsvector('english', title))")

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id", ondelete="SET NULL"), nullable=True),
        sa.Column("actor_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("target_type", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"])
    op.create_index("ix_audit_logs_workspace_id_created_at", "audit_logs", ["workspace_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_audit_logs_workspace_id_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_actor_id", table_name="audit_logs")
    op.drop_table("audit_logs")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_cards_title_fts")
        op.execute("DROP INDEX IF EXISTS ix_messages_fts")
