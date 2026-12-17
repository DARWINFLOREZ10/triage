"""Index the text search in English"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def replace_search_column(language: str) -> None:
    # A generated column cannot change its expression: it is dropped and rebuilt.
    op.drop_index("ix_chunks_search", "chunks")
    op.drop_column("chunks", "search")
    op.add_column(
        "chunks",
        sa.Column(
            "search",
            postgresql.TSVECTOR(),
            sa.Computed(f"to_tsvector('{language}', text)", persisted=True),
            nullable=False,
        ),
    )
    op.create_index("ix_chunks_search", "chunks", ["search"], postgresql_using="gin")


def upgrade() -> None:
    replace_search_column("english")


def downgrade() -> None:
    replace_search_column("spanish")
