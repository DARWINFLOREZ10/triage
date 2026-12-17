"""Añade la decisión y la ejecución a las investigaciones"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

OLD_STATUSES = "'pending', 'running', 'proposed', 'no_action', 'failed'"
NEW_STATUSES = (
    OLD_STATUSES
    + ", 'approved', 'rejected', 'expired', 'executing', 'executed', 'execution_failed'"
)

COLUMNS = [
    ("proposed_at", sa.DateTime(timezone=True)),
    ("decided_by", sa.Uuid()),
    ("decided_at", sa.DateTime(timezone=True)),
    ("decision_note", sa.String(500)),
    ("executed_at", sa.DateTime(timezone=True)),
    ("execution_result", sa.String(255)),
]


def replace_status_check(statuses: str) -> None:
    op.drop_constraint("ck_investigations_status", "investigations")
    op.create_check_constraint(
        "ck_investigations_status", "investigations", f"status IN ({statuses})"
    )


def upgrade() -> None:
    for name, column_type in COLUMNS:
        op.add_column("investigations", sa.Column(name, column_type))
    op.create_foreign_key(
        "investigations_decided_by_fkey",
        "investigations",
        "users",
        ["decided_by"],
        ["id"],
        ondelete="SET NULL",
    )
    replace_status_check(NEW_STATUSES)
    op.execute("UPDATE investigations SET proposed_at = created_at WHERE status = 'proposed'")


def downgrade() -> None:
    op.execute(f"DELETE FROM investigations WHERE status NOT IN ({OLD_STATUSES})")
    replace_status_check(OLD_STATUSES)
    op.drop_constraint("investigations_decided_by_fkey", "investigations")
    for name, _ in COLUMNS:
        op.drop_column("investigations", name)
