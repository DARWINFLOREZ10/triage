from getpass import getpass

from pydantic import ValidationError

from app.api.schemas import UserCreate
from app.core.config import get_settings
from app.data.database import create_session_factory
from app.data.models import Role
from app.services import user_service


def main() -> None:
    email = input("Correo: ")
    password = getpass("Contraseña (mínimo 12 caracteres): ")
    if password != getpass("Repite la contraseña: "):
        raise SystemExit("Las contraseñas no coinciden.")

    try:
        data = UserCreate(email=email, password=password, role=Role.ADMIN)
    except ValidationError as error:
        raise SystemExit("\n".join(f"{e['loc'][0]}: {e['msg']}" for e in error.errors()))

    session_factory = create_session_factory(get_settings().database_url)
    with session_factory() as session:
        try:
            user_service.create_user(session, data.email, data.password, data.role)
        except user_service.EmailAlreadyExists:
            raise SystemExit("Ese correo ya está registrado.")
    print("Administrador creado.")


if __name__ == "__main__":
    main()
