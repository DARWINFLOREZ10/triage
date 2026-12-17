from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.data import models  # noqa: F401
from app.data.database import Base

url = context.config.attributes.get("url") or get_settings().database_url

with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
