import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


database_url = os.environ["DATABASE_URL"]
for prefix in ("postgres://", "postgresql://"):
    if database_url.startswith(prefix):
        database_url = database_url.replace(prefix, "postgresql+psycopg://", 1)
        break
engine = create_engine(database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_session() -> Generator[Session, None, None]:
    with SessionLocal() as session:
        yield session
