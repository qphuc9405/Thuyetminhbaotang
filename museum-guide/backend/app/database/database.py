from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from fastapi import Request

from ..config import get_settings


class Base(DeclarativeBase):
    pass


_engine = None
_Session = None


def get_engine(url: str | None = None):
    global _engine, _Session
    if _engine is None or url:
        u = url or get_settings().database_url
        kw = {"connect_args": {"check_same_thread": False}} if u.startswith("sqlite") else {}
        _engine = create_engine(u, future=True, **kw)
        if u.startswith("sqlite"):
            @event.listens_for(_engine, "connect")
            def _fk(dbapi_con, _):  # noqa: ANN001
                dbapi_con.execute("PRAGMA foreign_keys=ON")
        _Session = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    return _engine


def init_db(url: str | None = None) -> None:
    from . import models  # noqa: F401  (đăng ký bảng)
    Base.metadata.create_all(get_engine(url))


def get_session() -> Iterator[Session]:
    get_engine()
    s = _Session()
    try:
        yield s
    finally:
        s.close()


def runtime_sessions(path, source_engine):
    from .models import ChatMessage, Narration
    from .visitor_models import OPERATIONAL_TABLES

    engine = source_engine
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o600, exist_ok=True)
        path.chmod(0o600)
        engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine, tables=[ChatMessage.__table__, Narration.__table__, *OPERATIONAL_TABLES])
    add_missing_columns(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def add_missing_columns(engine):
    """Additive migration for runtime SQLite files created before a nullable column existed."""
    from .visitor_models import OPERATIONAL_TABLES

    with engine.begin() as connection:
        for table in OPERATIONAL_TABLES:
            present = {row[1] for row in connection.exec_driver_sql(f'PRAGMA table_info("{table.name}")')}
            for column in table.columns:
                if column.name not in present and column.nullable:
                    kind = column.type.compile(dialect=engine.dialect)
                    connection.exec_driver_sql(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {kind}')


def get_runtime_session(request: Request) -> Iterator[Session]:
    with request.app.state.runtime_sessions() as session:
        yield session


@contextmanager
def session_scope() -> Iterator[Session]:
    get_engine()
    s = _Session()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()
