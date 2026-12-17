"""Añade el rol de invitado"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def replace_role_check(roles: str) -> None:
    op.drop_constraint("ck_users_role", "users")
    op.create_check_constraint("ck_users_role", "users", f"role IN ({roles})")


def upgrade() -> None:
    replace_role_check("'admin', 'operator', 'guest'")


def downgrade() -> None:
    op.execute("DELETE FROM users WHERE role = 'guest'")
    replace_role_check("'admin', 'operator'")
