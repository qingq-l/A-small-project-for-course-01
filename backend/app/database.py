from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from .config import settings


def _create_engine(url: str):
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url)


engine = _create_engine(settings.DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
_memory_engine = None
_memory_session_factory = None


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_memory_engine():
    global _memory_engine
    if _memory_engine is None:
        _memory_engine = _create_engine(settings.MEMORY_DATABASE_URL)
    return _memory_engine


def get_memory_session_factory():
    global _memory_session_factory
    if _memory_session_factory is None:
        _memory_session_factory = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=get_memory_engine(),
        )
    return _memory_session_factory


def init_db():
    Base.metadata.create_all(bind=engine)
