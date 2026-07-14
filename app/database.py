import enum

from sqlalchemy import Enum as SAEnum
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings

connect_args = {}
engine_kwargs: dict = {"pool_pre_ping": True}

if settings.database_url.startswith("sqlite"):
    # Needed only for SQLite when used with FastAPI's threaded requests
    connect_args = {"check_same_thread": False}
    engine_kwargs = {"connect_args": connect_args}
else:
    engine_kwargs["connect_args"] = connect_args

engine = create_engine(settings.database_url, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


def str_enum(enum_cls: type[enum.Enum], **kwargs):
    """Persist Python enum .value (e.g. 'Card'), not the member name ('CARD')."""
    return SAEnum(
        enum_cls,
        values_callable=lambda members: [item.value for item in members],
        **kwargs,
    )
