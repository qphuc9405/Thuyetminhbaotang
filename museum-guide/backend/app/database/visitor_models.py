"""Bảng nghiệp vụ (tài khoản, vé, lượt tham quan, quản trị) trên CSDL quan hệ.

Production dùng PostgreSQL (OPERATIONS_DATABASE_URL); khi chạy thử/test không khai báo thì dùng
SQLite runtime. Cùng một lược đồ SQLAlchemy cho cả hai, không có kho NoSQL.
"""
from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

TICKET_STATUSES = ("pending", "paid", "used", "cancelled")
TICKET_KINDS = ("adult", "student", "senior", "child")
ZONE_IDS = ("museum", "flag", "bridge", "donbienphong", "union", "monument")


def _in(column, values):
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(8), default="visitor")
    display_name: Mapped[str] = mapped_column(String(80), default="")
    disabled: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint("role IN ('visitor', 'admin')", name="ck_accounts_role"),)


class AccountSession(Base):
    """Phiên đăng nhập; chỉ lưu SHA-256 của cookie, không lưu cookie gốc."""
    __tablename__ = "account_sessions"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[int] = mapped_column(Integer, index=True)


class AdminSetupToken(Base):
    __tablename__ = "admin_setup_tokens"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[int] = mapped_column(Integer)


class TicketPrice(Base):
    """Bảng giá hiện hành theo loại vé (Admin chỉnh được). Đơn đã đặt giữ giá trong ticket_items."""
    __tablename__ = "ticket_prices"
    kind: Mapped[str] = mapped_column(String(8), primary_key=True)
    price_vnd: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint(_in("kind", TICKET_KINDS), name="ck_ticket_prices_kind"),
                      CheckConstraint("price_vnd BETWEEN 0 AND 10000000", name="ck_ticket_prices_range"))


class AppSetting(Base):
    """Tham số vận hành dạng khoá–giá trị số nguyên, ví dụ visit_duration_seconds."""
    __tablename__ = "app_settings"
    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    value: Mapped[int] = mapped_column(Integer)


class Ticket(Base):
    """Một đơn vé. quantity lượt vào cổng; consumed_units là số lượt tham quan web đã dùng."""
    __tablename__ = "tickets"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    visit_date: Mapped[str] = mapped_column(String(10), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    total_vnd: Mapped[int] = mapped_column(Integer)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=300)
    consumed_units: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(12), index=True)
    qr_token: Mapped[str | None] = mapped_column(String(48), unique=True)
    payment_token: Mapped[str | None] = mapped_column(String(64), unique=True)
    created_at: Mapped[int] = mapped_column(Integer)
    used_at: Mapped[int | None] = mapped_column(Integer)
    items: Mapped[list["TicketItem"]] = relationship(lazy="selectin", cascade="all, delete-orphan",
                                                     order_by="TicketItem.kind")
    __table_args__ = (
        CheckConstraint(_in("status", TICKET_STATUSES), name="ck_tickets_status"),
        CheckConstraint("quantity BETWEEN 1 AND 10", name="ck_tickets_quantity"),
        CheckConstraint("total_vnd >= 0", name="ck_tickets_total"),
        CheckConstraint("consumed_units >= 0 AND consumed_units <= quantity", name="ck_tickets_consumed"),
    )


class TicketItem(Base):
    """Chi tiết đơn: số khách theo từng loại vé và đơn giá tại thời điểm đặt."""
    __tablename__ = "ticket_items"
    ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(8), primary_key=True)
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price_vnd: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint(_in("kind", TICKET_KINDS), name="ck_ticket_items_kind"),
                      CheckConstraint("quantity BETWEEN 1 AND 10", name="ck_ticket_items_quantity"))


class TicketEvent(Base):
    """Nhật ký trạng thái đơn: created, paid, cancelled, admitted, admin_cancelled."""
    __tablename__ = "ticket_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(20))
    actor_id: Mapped[str] = mapped_column(String(32))
    at: Mapped[float] = mapped_column(Float)


class Visit(Base):
    """Một lượt tham quan web có hạn giờ, trừ từ một đơn vé. ended_at khi Admin dừng hoặc khóa tài khoản."""
    __tablename__ = "visits"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    ticket_id: Mapped[str] = mapped_column(ForeignKey("tickets.id", ondelete="CASCADE"), index=True)
    visit_date: Mapped[str] = mapped_column(String(10))
    started_at: Mapped[float] = mapped_column(Float, index=True)
    expires_at: Mapped[float] = mapped_column(Float, index=True)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    ended_at: Mapped[float | None] = mapped_column(Float)
    end_reason: Mapped[str | None] = mapped_column(String(20))
    ended_by: Mapped[str | None] = mapped_column(String(32))


class Journey(Base):
    __tablename__ = "journeys"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[float] = mapped_column(Float)


class JourneyZone(Base):
    """Khu vực đã ghé trong một hành trình; khoá chính kép chống ghi trùng khi gửi đồng thời."""
    __tablename__ = "journey_zones"
    journey_id: Mapped[str] = mapped_column(ForeignKey("journeys.id", ondelete="CASCADE"), primary_key=True)
    zone_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    visited_at: Mapped[float] = mapped_column(Float)
    __table_args__ = (CheckConstraint(_in("zone_id", ZONE_IDS), name="ck_journey_zones_zone"),)


class AdminAudit(Base):
    __tablename__ = "admin_audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[str] = mapped_column(String(32), index=True)
    action: Mapped[str] = mapped_column(String(40))
    target: Mapped[str] = mapped_column(String(64))
    at: Mapped[float] = mapped_column(Float, index=True)


class EditorialEntry(Base):
    __tablename__ = "editorial_entries"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    kind: Mapped[str] = mapped_column(String(8))
    zone_id: Mapped[str] = mapped_column(String(12), index=True)
    title: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    chunk_id: Mapped[str | None] = mapped_column(String(64))
    published: Mapped[bool]
    updated_at: Mapped[int]


class ChatFeedback(Base):
    """👍/👎 của khách cho một câu trả lời chat. Mọi cột trừ khoá chính đều nullable (add_missing_columns)."""
    __tablename__ = "chat_feedback"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[int | None] = mapped_column(Integer, index=True, nullable=True)
    vote: Mapped[str | None] = mapped_column(String(4), index=True, nullable=True)
    session_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    language: Mapped[str | None] = mapped_column(String(5), nullable=True)
    zone_id: Mapped[str | None] = mapped_column(String(12), nullable=True)
    topic_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    item_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mode: Mapped[str | None] = mapped_column(String(24), nullable=True)
    question: Mapped[str | None] = mapped_column(String(800), nullable=True)
    answer: Mapped[str | None] = mapped_column(String(4000), nullable=True)


class ChatConversation(Base):
    """Một cuộc trò chuyện của khách với trợ lý. `session_id` nối tới chat_messages (ngữ cảnh gửi LLM);
    xoá tài khoản thì xoá cuộc trò chuyện (CASCADE). Quản trị viên không có API đọc bảng này."""
    __tablename__ = "chat_conversations"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str] = mapped_column(String(64), unique=True)
    title: Mapped[str] = mapped_column(String(200))
    zone_id: Mapped[str | None] = mapped_column(String(12))
    language: Mapped[str | None] = mapped_column(String(5))
    created_at: Mapped[float] = mapped_column(Float)
    updated_at: Mapped[float] = mapped_column(Float, index=True)
    turn_count: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (CheckConstraint("turn_count >= 0", name="ck_chat_conversation_turns"),)


class ChatTurn(Base):
    """Một lượt hỏi–đáp đã kiểm nguồn, kèm phần hiển thị (nguồn, ảnh, nút điều hướng) để mở lại y như lúc hỏi."""
    __tablename__ = "chat_turns"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("chat_conversations.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[float] = mapped_column(Float)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(5))
    payload: Mapped[str | None] = mapped_column(Text)


OPERATIONAL_MODELS = (Account, AccountSession, AdminSetupToken, TicketPrice, AppSetting, Ticket, TicketItem,
                      TicketEvent, Visit, Journey, JourneyZone, AdminAudit, EditorialEntry, ChatFeedback,
                      ChatConversation, ChatTurn)
OPERATIONAL_TABLES = [m.__table__ for m in OPERATIONAL_MODELS]
