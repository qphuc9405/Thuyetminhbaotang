from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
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


def runtime_sessions(path, source_engine, url=None):
    """Session factory cho dữ liệu ghi lúc chạy (nghiệp vụ, nhật ký chat, thuyết minh).

    `url` (OPERATIONS_DATABASE_URL, vd. PostgreSQL) được ưu tiên; nếu không có thì dùng tệp SQLite
    `path`, cuối cùng là chính CSDL kho (chỉ dùng trong test)."""
    from .models import ChatMessage, Narration
    from .visitor_models import OPERATIONAL_TABLES

    engine = source_engine
    if url:
        engine = create_engine(url, future=True, pool_pre_ping=True)
    elif path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o600, exist_ok=True)
        path.chmod(0o600)
        # timeout: luồng ghi đồng thời chờ khoá SQLite thay vì lỗi ngay "database is locked".
        engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False, "timeout": 30})

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine, tables=[ChatMessage.__table__, Narration.__table__, *OPERATIONAL_TABLES])
    add_missing_columns(engine)
    seed_operations(engine)
    if engine is not source_engine:
        purge_anonymous_chat(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)


def runtime_url(settings):
    value = getattr(settings, "operations_database_url", None)
    return value.get_secret_value() if value is not None and value.get_secret_value() else None


def add_missing_columns(engine):
    """Additive migration: thêm cột nullable mới vào bảng đã có (SQLite hoặc PostgreSQL)."""
    from sqlalchemy import inspect
    from .visitor_models import OPERATIONAL_TABLES

    with engine.begin() as connection:
        inspector = inspect(connection)
        for table in OPERATIONAL_TABLES:
            present = {column["name"] for column in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name not in present and column.nullable:
                    kind = column.type.compile(dialect=engine.dialect)
                    connection.exec_driver_sql(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {kind}')


def purge_anonymous_chat(engine):
    """Chạy một lần: xoá tin nhắn chat cũ không gắn với cuộc trò chuyện nào (trước khi có lịch sử theo tài khoản).
    Đánh dấu bằng app_settings.chat_history_v1 để lần khởi động sau không xoá nữa."""
    from sqlalchemy import delete, select
    from .models import ChatMessage
    from .visitor_models import AppSetting, ChatConversation

    with Session(engine) as db:
        if db.get(AppSetting, "chat_history_v1") is not None:
            return
        owned = select(ChatConversation.session_id)
        db.execute(delete(ChatMessage).where(ChatMessage.session_id.not_in(owned)))
        db.add(AppSetting(key="chat_history_v1", value=1))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()


def seed_operations(engine):
    """Giá vé và thời lượng mặc định; không ghi đè giá trị Admin đã chỉnh."""
    from sqlalchemy import select
    from .visitor_models import AppSetting, TicketPrice
    from ..services.pricing import DEFAULT_DURATION_SECONDS, DEFAULT_PRICES

    with Session(engine) as db:
        known = set(db.scalars(select(TicketPrice.kind)))
        db.add_all(TicketPrice(kind=k, price_vnd=v) for k, v in DEFAULT_PRICES.items() if k not in known)
        if db.get(AppSetting, "visit_duration_seconds") is None:
            db.add(AppSetting(key="visit_duration_seconds", value=DEFAULT_DURATION_SECONDS))
        try:
            db.commit()
        except IntegrityError:  # Hai tiến trình khởi động cùng lúc: bên kia đã ghi.
            db.rollback()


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
