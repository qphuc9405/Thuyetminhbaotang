-- =====================================================================
-- VĨ TUYẾN 17 · DI SẢN SỐ - Cấu trúc cơ sở dữ liệu nghiệp vụ
-- Hệ quản trị: PostgreSQL 17. Gồm 18 bảng, khớp với bảng do backend tạo.
-- Chạy trên một cơ sở dữ liệu TRỐNG, theo thứ tự: 01 -> 02 -> 03.
--
-- Quy ước thời gian:
--   * Cột integer / double precision (created_at, started_at, at...) là giây Unix (UTC).
--   * visit_date là ngày theo giờ Việt Nam, dạng chuỗi YYYY-MM-DD.
-- Kho tư liệu lịch sử (chỉ đọc) nằm riêng trong SQLite, không thuộc file này.
-- =====================================================================
BEGIN;

-- ---------------------------------------------------------------------
-- 1. Tài khoản và đăng nhập
-- ---------------------------------------------------------------------
CREATE TABLE accounts (
    id            varchar(32)  PRIMARY KEY,
    email         varchar(254) NOT NULL UNIQUE,
    password_hash varchar(128) NOT NULL,
    role          varchar(8)   NOT NULL,
    display_name  varchar(80)  NOT NULL,
    disabled      boolean      NOT NULL,
    auto_renew    boolean      NOT NULL,
    created_at    integer      NOT NULL,
    CONSTRAINT ck_accounts_role CHECK (role IN ('visitor', 'admin'))
);

CREATE TABLE account_sessions (
    digest     varchar(64) PRIMARY KEY,
    account_id varchar(32) NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    expires_at integer     NOT NULL
);

CREATE TABLE admin_setup_tokens (
    digest     varchar(64) PRIMARY KEY,
    used       boolean     NOT NULL,
    expires_at integer     NOT NULL
);

-- ---------------------------------------------------------------------
-- 2. Giá vé và cấu hình
-- ---------------------------------------------------------------------
CREATE TABLE ticket_prices (
    kind      varchar(8) PRIMARY KEY,
    price_vnd integer    NOT NULL,
    CONSTRAINT ck_ticket_prices_kind  CHECK (kind IN ('adult', 'student', 'senior', 'child')),
    CONSTRAINT ck_ticket_prices_range CHECK (price_vnd BETWEEN 0 AND 10000000)
);

CREATE TABLE app_settings (
    key   varchar(40) PRIMARY KEY,
    value integer     NOT NULL
);

-- ---------------------------------------------------------------------
-- 3. Vé và lượt tham quan
-- ---------------------------------------------------------------------
CREATE TABLE tickets (
    id               varchar(32) PRIMARY KEY,
    account_id       varchar(32) NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    visit_date       varchar(10) NOT NULL,
    quantity         integer     NOT NULL,
    total_vnd        integer     NOT NULL,
    duration_seconds integer     NOT NULL,
    consumed_units   integer     NOT NULL,
    status           varchar(12) NOT NULL,
    qr_token         varchar(48) UNIQUE,
    payment_token    varchar(64) UNIQUE,
    created_at       integer     NOT NULL,
    used_at          integer,
    CONSTRAINT ck_tickets_status   CHECK (status IN ('pending', 'paid', 'used', 'cancelled')),
    CONSTRAINT ck_tickets_quantity CHECK (quantity BETWEEN 1 AND 10),
    CONSTRAINT ck_tickets_total    CHECK (total_vnd >= 0),
    CONSTRAINT ck_tickets_consumed CHECK (consumed_units >= 0 AND consumed_units <= quantity)
);

CREATE TABLE ticket_items (
    ticket_id      varchar(32) NOT NULL REFERENCES tickets (id) ON DELETE CASCADE,
    kind           varchar(8)  NOT NULL,
    quantity       integer     NOT NULL,
    unit_price_vnd integer     NOT NULL,
    PRIMARY KEY (ticket_id, kind),
    CONSTRAINT ck_ticket_items_kind     CHECK (kind IN ('adult', 'student', 'senior', 'child')),
    CONSTRAINT ck_ticket_items_quantity CHECK (quantity BETWEEN 1 AND 10)
);

CREATE TABLE ticket_events (
    id        serial           PRIMARY KEY,
    ticket_id varchar(32)      NOT NULL REFERENCES tickets (id) ON DELETE CASCADE,
    type      varchar(20)      NOT NULL,
    actor_id  varchar(32)      NOT NULL,
    at        double precision NOT NULL
);

CREATE TABLE visits (
    id               varchar(32)      PRIMARY KEY,
    account_id       varchar(32)      NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    ticket_id        varchar(32)      NOT NULL REFERENCES tickets (id) ON DELETE CASCADE,
    visit_date       varchar(10)      NOT NULL,
    started_at       double precision NOT NULL,
    expires_at       double precision NOT NULL,
    duration_seconds integer          NOT NULL,
    ended_at         double precision,
    end_reason       varchar(20),
    ended_by         varchar(32)
);

-- ---------------------------------------------------------------------
-- 4. Hành trình qua các khu
-- ---------------------------------------------------------------------
CREATE TABLE journeys (
    id         varchar(32)      PRIMARY KEY,
    account_id varchar(32)      NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    created_at double precision NOT NULL
);

CREATE TABLE journey_zones (
    journey_id varchar(32)      NOT NULL REFERENCES journeys (id) ON DELETE CASCADE,
    zone_id    varchar(16)      NOT NULL,
    visited_at double precision NOT NULL,
    PRIMARY KEY (journey_id, zone_id),
    CONSTRAINT ck_journey_zones_zone
        CHECK (zone_id IN ('museum', 'flag', 'bridge', 'donbienphong', 'union', 'monument'))
);

-- ---------------------------------------------------------------------
-- 5. Trợ lý AI và thuyết minh
-- ---------------------------------------------------------------------
CREATE TABLE chat_messages (
    id         serial      PRIMARY KEY,
    session_id varchar(64) NOT NULL,
    role       varchar(12) NOT NULL,
    content    text        NOT NULL,
    language   varchar(8),
    created_at timestamp   NOT NULL
);

-- Lịch sử trò chuyện theo tài khoản. session_id khớp với chat_messages.session_id
-- (liên kết logic, không phải khóa ngoại vì chat_messages có nhiều dòng cho một phiên).
CREATE TABLE chat_conversations (
    id         varchar(32)      PRIMARY KEY,
    account_id varchar(32)      NOT NULL REFERENCES accounts (id) ON DELETE CASCADE,
    session_id varchar(64)      NOT NULL UNIQUE,
    title      varchar(200)     NOT NULL,
    zone_id    varchar(12),
    language   varchar(5),
    created_at double precision NOT NULL,
    updated_at double precision NOT NULL,
    turn_count integer          NOT NULL,
    CONSTRAINT ck_chat_conversation_turns CHECK (turn_count >= 0)
);

CREATE TABLE chat_turns (
    id              serial           PRIMARY KEY,
    conversation_id varchar(32)      NOT NULL REFERENCES chat_conversations (id) ON DELETE CASCADE,
    created_at      double precision NOT NULL,
    question        text             NOT NULL,
    answer          text             NOT NULL,
    language        varchar(5),
    payload         text
);

CREATE TABLE chat_feedback (
    id         varchar(32) PRIMARY KEY,
    created_at integer,
    vote       varchar(4),
    session_id varchar(64),
    language   varchar(5),
    zone_id    varchar(12),
    topic_id   varchar(32),
    item_id    varchar(64),
    mode       varchar(24),
    question   varchar(800),
    answer     varchar(4000)
);

CREATE TABLE narrations (
    audio_id   varchar(64) PRIMARY KEY,
    language   varchar(8)  NOT NULL,
    voice_id   varchar(64) NOT NULL,
    model      varchar(48) NOT NULL,
    text_chars integer     NOT NULL,
    n_segments integer     NOT NULL,
    path       text,
    status     varchar(16) NOT NULL,
    error      text,
    created_at timestamp   NOT NULL
);

-- ---------------------------------------------------------------------
-- 6. Quản trị và biên tập
-- ---------------------------------------------------------------------
CREATE TABLE admin_audit_logs (
    id       serial           PRIMARY KEY,
    actor_id varchar(32)      NOT NULL,
    action   varchar(40)      NOT NULL,
    target   varchar(64)      NOT NULL,
    at       double precision NOT NULL
);

CREATE TABLE editorial_entries (
    id         varchar(32) PRIMARY KEY,
    kind       varchar(8)  NOT NULL,
    zone_id    varchar(12) NOT NULL,
    title      text        NOT NULL,
    text       text        NOT NULL,
    url        text,
    chunk_id   varchar(64),
    published  boolean     NOT NULL,
    updated_at integer     NOT NULL
);

-- ---------------------------------------------------------------------
-- 7. Chỉ mục phục vụ tra cứu
-- ---------------------------------------------------------------------
CREATE INDEX ix_account_sessions_account_id ON account_sessions (account_id);
CREATE INDEX ix_account_sessions_expires_at ON account_sessions (expires_at);
CREATE INDEX ix_tickets_account_id          ON tickets (account_id);
CREATE INDEX ix_tickets_status              ON tickets (status);
CREATE INDEX ix_tickets_visit_date          ON tickets (visit_date);
CREATE INDEX ix_ticket_events_ticket_id     ON ticket_events (ticket_id);
CREATE INDEX ix_visits_account_id           ON visits (account_id);
CREATE INDEX ix_visits_ticket_id            ON visits (ticket_id);
CREATE INDEX ix_visits_started_at           ON visits (started_at);
CREATE INDEX ix_visits_expires_at           ON visits (expires_at);
CREATE INDEX ix_journeys_account_id         ON journeys (account_id);
CREATE INDEX ix_chat_messages_session_id    ON chat_messages (session_id);
CREATE INDEX ix_chat_conversations_account_id ON chat_conversations (account_id);
CREATE INDEX ix_chat_conversations_updated_at ON chat_conversations (updated_at);
CREATE INDEX ix_chat_turns_conversation_id  ON chat_turns (conversation_id);
CREATE INDEX ix_chat_feedback_created_at    ON chat_feedback (created_at);
CREATE INDEX ix_chat_feedback_vote          ON chat_feedback (vote);
CREATE INDEX ix_admin_audit_logs_actor_id   ON admin_audit_logs (actor_id);
CREATE INDEX ix_admin_audit_logs_at         ON admin_audit_logs (at);
CREATE INDEX ix_editorial_entries_zone_id   ON editorial_entries (zone_id);

-- ---------------------------------------------------------------------
-- 8. Mô tả bảng
-- ---------------------------------------------------------------------
COMMENT ON TABLE accounts           IS 'Tài khoản khách và quản trị; mật khẩu băm bằng scrypt, dạng salt:khóa';
COMMENT ON TABLE account_sessions   IS 'Phiên đăng nhập; chỉ lưu SHA-256 của cookie';
COMMENT ON TABLE admin_setup_tokens IS 'Link thiết lập quản trị viên dùng một lần; chỉ lưu mã băm';
COMMENT ON TABLE ticket_prices      IS 'Giá hiện hành của bốn loại vé';
COMMENT ON TABLE app_settings       IS 'Tham số vận hành, ví dụ visit_duration_seconds';
COMMENT ON TABLE tickets            IS 'Đơn vé; quantity là số lượt đã mua, consumed_units là số lượt đã dùng';
COMMENT ON TABLE ticket_items       IS 'Chi tiết đơn; giữ đơn giá tại thời điểm đặt';
COMMENT ON TABLE ticket_events      IS 'Nhật ký đơn: created, paid, cancelled, admitted, admin_cancelled';
COMMENT ON TABLE visits             IS 'Lượt tham quan có hạn giờ, trừ từ một đơn vé';
COMMENT ON TABLE journeys           IS 'Hành trình tham quan của một tài khoản';
COMMENT ON TABLE journey_zones      IS 'Khu đã mở trong hành trình; khóa chính kép chống ghi trùng';
COMMENT ON TABLE chat_messages      IS 'Tin nhắn giữa khách và trợ lý AI';
COMMENT ON TABLE chat_conversations IS 'Cuộc trò chuyện của một tài khoản; xóa tài khoản thì xóa theo';
COMMENT ON TABLE chat_turns         IS 'Từng lượt hỏi đáp; payload là JSON gồm nguồn, ảnh, nút điều hướng để hiển thị lại';
COMMENT ON TABLE chat_feedback      IS 'Đánh giá up/down cho câu trả lời của trợ lý';
COMMENT ON TABLE narrations         IS 'Bản ghi các tệp thuyết minh đã tạo';
COMMENT ON TABLE admin_audit_logs   IS 'Nhật ký thao tác quản trị';
COMMENT ON TABLE editorial_entries  IS 'Nội dung bổ sung do quản trị viên biên tập';

COMMIT;
