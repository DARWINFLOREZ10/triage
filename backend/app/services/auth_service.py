from sqlalchemy.orm import Session

from app.core.security import DUMMY_HASH, verify_password
from app.data import user_repository
from app.data.models import Role, User
from app.services.user_service import normalize_email


def authenticate(session: Session, email: str, password: str) -> User | None:
    user = user_repository.get_by_email(session, normalize_email(email))
    if user is not None and user.role == Role.GUEST:
        user = None
    password_matches = verify_password(password, user.password_hash if user else DUMMY_HASH)
    if user is None or not user.is_active or not password_matches:
        return None
    return user
