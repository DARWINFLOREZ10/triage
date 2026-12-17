from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.data.models import Role, User


class EmailAlreadyExists(Exception):
    pass


def normalize_email(email: str) -> str:
    return email.strip().lower()


def create_user(session: Session, email: str, password: str, role: Role) -> User:
    if role == Role.GUEST:
        raise ValueError("Los invitados se crean con guest_service")
    user = User(email=normalize_email(email), password_hash=hash_password(password), role=role)
    session.add(user)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        raise EmailAlreadyExists from error
    return user
