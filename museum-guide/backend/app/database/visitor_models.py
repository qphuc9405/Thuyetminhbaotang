"""Operational tables in the existing runtime SQLite."""
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Account(Base):
    __tablename__ = "visitor_accounts"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(8), default="visitor")


class AccountSession(Base):
    __tablename__ = "visitor_sessions"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("visitor_accounts.id"), index=True)
    expires_at: Mapped[int] = mapped_column(Integer, index=True)


class Ticket(Base):
    __tablename__ = "visitor_tickets"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("visitor_accounts.id"), index=True)
    visit_date: Mapped[str] = mapped_column(String(10))
    quantity: Mapped[int]
    # JSON {"adult": 2, "child": 1}; NULL on rows booked before ticket types (all adult).
    items: Mapped[str | None] = mapped_column(String(200), default=None)
    total_vnd: Mapped[int]
    status: Mapped[str] = mapped_column(String(12), index=True)
    qr_token: Mapped[str | None] = mapped_column(String(48), unique=True)
    created_at: Mapped[int]
    used_at: Mapped[int | None]


class EditorialEntry(Base):
    __tablename__ = "editorial_entries"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kind: Mapped[str] = mapped_column(String(8))
    zone_id: Mapped[str] = mapped_column(String(12), index=True)
    title: Mapped[str]
    text: Mapped[str]
    url: Mapped[str | None]
    chunk_id: Mapped[str | None]
    published: Mapped[bool]
    updated_at: Mapped[int]


OPERATIONAL_TABLES = [m.__table__ for m in (Account, AccountSession, Ticket, EditorialEntry)]
