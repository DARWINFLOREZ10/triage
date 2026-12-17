from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.data.models import Role, User

# No es un hash válido: ninguna contraseña coincide.
NO_PASSWORD = "!"


def create_guest(session: Session, lifetime_hours: int) -> User:
    _delete_expired(session, lifetime_hours)
    user = User(
        email=f"invitado-{uuid4().hex[:12]}@demo.invalid",
        password_hash=NO_PASSWORD,
        role=Role.GUEST,
    )
    session.add(user)
    session.commit()
    return user


def _delete_expired(session: Session, lifetime_hours: int) -> None:
    """Borra invitados antiguos junto con sus conversaciones."""
    limit = datetime.now(UTC) - timedelta(hours=lifetime_hours)
    session.execute(delete(User).where(User.role == Role.GUEST, User.created_at < limit))
