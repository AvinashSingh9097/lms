import os
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session

from app.core.config import settings

# Make sure the sqlite folder exists
if settings.DATABASE_URL.startswith("sqlite"):
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Single shared declarative base - every module's models.py inherits from this.

    Using SQLAlchemy 2.0's typed declarative style (DeclarativeBase + Mapped[...])
    instead of the legacy declarative_base()/Column(...) style so that static
    type checkers (Pylance/mypy) see real Python types (int, str, datetime, ...)
    on model attributes instead of opaque Column[...] objects.
    """


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
