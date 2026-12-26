-- =====================================================================
-- VĨ TUYẾN 17 · DI SẢN SỐ - Dữ liệu mẫu
-- Mọi người dùng, email và giao dịch dưới đây đều là GIẢ.
-- Chỉ nạp vào cơ sở dữ liệu thử; KHÔNG nạp vào máy chủ thật.
-- Mật khẩu chung của các tài khoản mẫu: MatKhauMau2026
--
-- Ngày tháng tính theo ngày chạy file, nên luôn có đơn của hôm nay, đơn sắp tới
-- và hai khách đang tham quan (trong khoảng 45 phút sau khi nạp).
-- =====================================================================
BEGIN;

-- Chặn nạp nhầm vào cơ sở dữ liệu đã có người dùng.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM accounts) THEN
        RAISE EXCEPTION 'Bảng accounts đã có dữ liệu. Chỉ nạp dữ liệu mẫu vào cơ sở dữ liệu trống.';
    END IF;
END $$;

-- Hàm tạm, tự mất khi đóng phiên. n = số ngày so với hôm nay (âm là quá khứ).
CREATE FUNCTION pg_temp.ngay(n integer) RETURNS varchar LANGUAGE sql AS
$$ SELECT to_char((now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date + n, 'YYYY-MM-DD') $$;

CREATE FUNCTION pg_temp.luc(n integer, gio time) RETURNS double precision LANGUAGE sql AS
$$ SELECT extract(epoch FROM ((now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date + n + gio)
                              AT TIME ZONE 'Asia/Ho_Chi_Minh')::double precision $$;

CREATE FUNCTION pg_temp.phut_truoc(phut integer) RETURNS double precision LANGUAGE sql AS
$$ SELECT extract(epoch FROM now())::double precision - phut * 60 $$;

-- ---------------------------------------------------------------------
-- Giá vé và cấu hình
-- ---------------------------------------------------------------------
INSERT INTO ticket_prices (kind, price_vnd) VALUES
    ('adult', 30000), ('student', 15000), ('senior', 15000), ('child', 0)
ON CONFLICT (kind) DO UPDATE SET price_vnd = EXCLUDED.price_vnd;

INSERT INTO app_settings (key, value) VALUES
    ('visit_duration_seconds', 3600),
    ('chat_history_v1', 1)   -- backend đánh dấu đã chuyển sang lịch sử trò chuyện theo tài khoản
ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;

-- ---------------------------------------------------------------------
-- Tài khoản: 1 quản trị, 5 khách (Dũng đang bị khóa)
-- ---------------------------------------------------------------------
INSERT INTO accounts (id, email, password_hash, role, display_name, disabled, auto_renew, created_at)
SELECT md5(ma), email,
       '64752d6c6965752d6d61752d32303236:681df756394853e425c2692e2acdc4f3788c85cb606edcdd0c2cd087618e7a53',
       role, ten, khoa, tu_gia_han, pg_temp.luc(n, '08:00')::integer
FROM (VALUES
    ('tk-admin', 'admin@example.com', 'admin',   'Quản trị mẫu', false, true,  -30),
    ('tk-an',    'an@example.com',    'visitor', 'Khách An',     false, true,  -10),
    ('tk-binh',  'binh@example.com',  'visitor', 'Khách Bình',   false, true,   -9),
    ('tk-chi',   'chi@example.com',   'visitor', 'Khách Chi',    false, false,  -7),
    ('tk-dung',  'dung@example.com',  'visitor', 'Khách Dũng',   true,  true,   -5),
    ('tk-emily', 'emily@example.com', 'visitor', 'Emily',        false, true,   -4)
) AS t (ma, email, role, ten, khoa, tu_gia_han, n);

INSERT INTO account_sessions (digest, account_id, expires_at)
SELECT encode(sha256(convert_to('cookie-mau-' || ma, 'UTF8')), 'hex'), md5(ma),
       (extract(epoch FROM now()) + 12 * 3600)::integer
FROM (VALUES ('tk-admin'), ('tk-an'), ('tk-binh')) AS t (ma);

INSERT INTO admin_setup_tokens (digest, used, expires_at) VALUES
    (encode(sha256(convert_to('link-thiet-lap-mau', 'UTF8')), 'hex'), true, pg_temp.luc(-29, '08:00')::integer);

-- ---------------------------------------------------------------------
-- Đơn vé: đủ bốn trạng thái pending, paid, used, cancelled
-- ---------------------------------------------------------------------
INSERT INTO tickets (id, account_id, visit_date, quantity, total_vnd, duration_seconds, consumed_units,
                     status, qr_token, payment_token, created_at, used_at)
SELECT md5(ma), md5(tk), pg_temp.ngay(ngay_di), sl, tien, 3600, da_dung, tt,
       CASE WHEN tt IN ('paid', 'used') THEN md5('qr-' || ma) END, md5('tt-' || ma),
       pg_temp.luc(ngay_dat, '09:00')::integer,
       CASE WHEN tt = 'used' THEN
           CASE WHEN ngay_di = 0 THEN pg_temp.phut_truoc(85) ELSE pg_temp.luc(ngay_di, '08:25') END::integer END
FROM (VALUES
    -- mã đơn, tài khoản, ngày đi, số lượt, tiền, đã dùng, trạng thái, ngày đặt
    ('don-01', 'tk-an',    -6, 3, 75000, 2, 'used',      -7),
    ('don-02', 'tk-binh',  -5, 3, 45000, 3, 'used',      -6),
    ('don-03', 'tk-chi',   -3, 1, 30000, 0, 'cancelled', -5),
    ('don-04', 'tk-emily', -2, 2, 60000, 1, 'paid',      -3),
    ('don-05', 'tk-dung',  -1, 1, 30000, 1, 'used',      -2),
    ('don-06', 'tk-an',     0, 3, 60000, 1, 'paid',      -1),
    ('don-07', 'tk-binh',   0, 2, 60000, 2, 'used',      -1),
    ('don-08', 'tk-chi',    0, 1, 15000, 0, 'paid',      -1),
    ('don-09', 'tk-emily',  2, 3, 90000, 0, 'pending',   -1),
    ('don-10', 'tk-chi',    4, 3, 30000, 0, 'paid',      -1),
    ('don-11', 'tk-an',     1, 1, 30000, 0, 'cancelled', -2)
) AS t (ma, tk, ngay_di, sl, tien, da_dung, tt, ngay_dat);

INSERT INTO ticket_items (ticket_id, kind, quantity, unit_price_vnd)
SELECT md5(ma), loai, sl, gia
FROM (VALUES
    ('don-01', 'adult', 2, 30000), ('don-01', 'student', 1, 15000),
    ('don-02', 'adult', 1, 30000), ('don-02', 'senior',  1, 15000), ('don-02', 'child', 1, 0),
    ('don-03', 'adult', 1, 30000),
    ('don-04', 'adult', 2, 30000),
    ('don-05', 'adult', 1, 30000),
    ('don-06', 'adult', 1, 30000), ('don-06', 'student', 2, 15000),
    ('don-07', 'adult', 2, 30000),
    ('don-08', 'student', 1, 15000),
    ('don-09', 'adult', 3, 30000),
    ('don-10', 'adult', 1, 30000), ('don-10', 'child', 2, 0),
    ('don-11', 'adult', 1, 30000)
) AS t (ma, loai, sl, gia);

-- Nhật ký đơn: tạo, thanh toán, soát vé, hủy
INSERT INTO ticket_events (ticket_id, type, actor_id, at)
SELECT id, 'created', account_id, created_at FROM tickets ORDER BY created_at, id;

INSERT INTO ticket_events (ticket_id, type, actor_id, at)
SELECT id, 'paid', account_id, created_at + 120 FROM tickets
WHERE status IN ('paid', 'used') ORDER BY created_at, id;

INSERT INTO ticket_events (ticket_id, type, actor_id, at)
SELECT id, 'admitted', md5('tk-admin'), used_at FROM tickets
WHERE status = 'used' ORDER BY used_at, id;

INSERT INTO ticket_events (ticket_id, type, actor_id, at) VALUES
    (md5('don-03'), 'cancelled',       md5('tk-chi'),   pg_temp.luc(-5, '10:00')),
    (md5('don-11'), 'admin_cancelled', md5('tk-admin'), pg_temp.luc(-2, '15:00'));

-- ---------------------------------------------------------------------
-- Lượt tham quan: số lượt mỗi đơn bằng tickets.consumed_units
-- ---------------------------------------------------------------------
INSERT INTO visits (id, account_id, ticket_id, visit_date, started_at, expires_at, duration_seconds,
                    ended_at, end_reason, ended_by)
SELECT md5(ma), t.account_id, t.id, t.visit_date, bat_dau, bat_dau + 3600, 3600, ket_thuc, ly_do,
       CASE WHEN ly_do IS NOT NULL THEN md5('tk-admin') END
FROM (VALUES
    ('luot-01', 'don-01', pg_temp.luc(-6, '08:30'), NULL::double precision, NULL),
    ('luot-02', 'don-01', pg_temp.luc(-6, '09:30'), NULL, NULL),
    ('luot-03', 'don-02', pg_temp.luc(-5, '08:30'), NULL, NULL),
    ('luot-04', 'don-02', pg_temp.luc(-5, '09:30'), NULL, NULL),
    ('luot-05', 'don-02', pg_temp.luc(-5, '14:00'), NULL, NULL),
    ('luot-06', 'don-04', pg_temp.luc(-2, '10:00'), NULL, NULL),
    ('luot-07', 'don-05', pg_temp.luc(-1, '08:30'), pg_temp.luc(-1, '08:50'), 'account_locked'),
    ('luot-08', 'don-07', pg_temp.phut_truoc(80),   pg_temp.phut_truoc(50),   'admin_ended'),
    ('luot-09', 'don-07', pg_temp.phut_truoc(15),   NULL, NULL),
    ('luot-10', 'don-06', pg_temp.phut_truoc(5),    NULL, NULL)
) AS v (ma, don, bat_dau, ket_thuc, ly_do)
JOIN tickets t ON t.id = md5(v.don);

-- ---------------------------------------------------------------------
-- Hành trình qua sáu khu
-- ---------------------------------------------------------------------
INSERT INTO journeys (id, account_id, created_at) VALUES
    (md5('ht-1'), md5('tk-an'),    pg_temp.luc(-6, '08:31')),
    (md5('ht-2'), md5('tk-binh'),  pg_temp.luc(-5, '08:31')),
    (md5('ht-3'), md5('tk-emily'), pg_temp.luc(-2, '10:01')),
    (md5('ht-4'), md5('tk-dung'),  pg_temp.luc(-1, '08:31')),
    (md5('ht-5'), md5('tk-an'),    pg_temp.phut_truoc(5));

INSERT INTO journey_zones (journey_id, zone_id, visited_at)
SELECT j.id, z.khu, j.created_at + z.phut * 60
FROM (VALUES
    ('ht-1', 'museum', 1), ('ht-1', 'bridge', 20), ('ht-1', 'flag', 35), ('ht-1', 'union', 65),
    ('ht-1', 'monument', 80), ('ht-1', 'donbienphong', 95),
    ('ht-2', 'museum', 1), ('ht-2', 'bridge', 25), ('ht-2', 'flag', 50),
    ('ht-3', 'bridge', 2), ('ht-3', 'museum', 18),
    ('ht-4', 'bridge', 3),
    ('ht-5', 'museum', 1), ('ht-5', 'bridge', 4)
) AS z (ht, khu, phut)
JOIN journeys j ON j.id = md5(z.ht);

-- ---------------------------------------------------------------------
-- Trợ lý AI và thuyết minh
-- ---------------------------------------------------------------------
INSERT INTO chat_messages (session_id, role, content, language, created_at)
SELECT phien, vai, noi_dung, nn, (now() AT TIME ZONE 'UTC') - make_interval(days => ngay, secs => 60 - giay)
FROM (VALUES
    (1, 'phien-mau-1', 'user',      'Cầu Hiền Lương bắc qua sông nào?', 'vi', 6, 0),
    (2, 'phien-mau-1', 'assistant', 'Cầu Hiền Lương bắc qua sông Bến Hải, tỉnh Quảng Trị [S1].', 'vi', 6, 5),
    (3, 'phien-mau-1', 'user',      'Khu phi quân sự mỗi bên rộng tối đa bao nhiêu?', 'vi', 6, 40),
    (4, 'phien-mau-1', 'assistant', 'Mỗi bên rộng tối đa 5 km tính từ giới tuyến quân sự tạm thời [S1].', 'vi', 6, 46),
    (5, 'phien-mau-2', 'user',      'Which river does the Hien Luong Bridge cross?', 'en', 2, 0),
    (6, 'phien-mau-2', 'assistant', 'The Hien Luong Bridge crosses the Ben Hai River [S1].', 'en', 2, 6),
    (7, 'phien-mau-3', 'user',      'Hôm nay thời tiết thế nào?', 'vi', 1, 0),
    (8, 'phien-mau-3', 'assistant', 'Kho tư liệu chưa có thông tin này.', 'vi', 1, 1)
) AS t (stt, phien, vai, noi_dung, nn, ngay, giay)
ORDER BY stt;

-- Lịch sử trò chuyện: gắn mỗi phiên ở trên với một tài khoản
INSERT INTO chat_conversations (id, account_id, session_id, title, zone_id, language, created_at, updated_at, turn_count)
SELECT md5(t.ma), md5(t.tk), t.phien,
       (array_agg(m.content ORDER BY m.id))[1], 'bridge', min(m.language),
       min(extract(epoch FROM m.created_at AT TIME ZONE 'UTC'))::double precision,
       max(extract(epoch FROM m.created_at AT TIME ZONE 'UTC'))::double precision,
       count(*) FILTER (WHERE m.role = 'assistant')
FROM (VALUES
    ('tc-1', 'tk-an',    'phien-mau-1'),
    ('tc-2', 'tk-emily', 'phien-mau-2'),
    ('tc-3', 'tk-dung',  'phien-mau-3')
) AS t (ma, tk, phien)
JOIN chat_messages m ON m.session_id = t.phien
GROUP BY t.ma, t.tk, t.phien;

-- Mỗi lượt gồm câu hỏi và câu trả lời ngay sau nó trong cùng phiên
INSERT INTO chat_turns (conversation_id, created_at, question, answer, language, payload)
SELECT c.id, extract(epoch FROM m.tra_loi_luc AT TIME ZONE 'UTC')::double precision, m.content, m.tra_loi, m.language,
       json_build_object('insufficient_evidence', c.session_id = 'phien-mau-3',
                         'sources', '[]'::json, 'images', '[]'::json, 'navigation', '[]'::json)::text
FROM (SELECT id, session_id, role, content, language,
             lead(content)    OVER (PARTITION BY session_id ORDER BY id) AS tra_loi,
             lead(created_at) OVER (PARTITION BY session_id ORDER BY id) AS tra_loi_luc
      FROM chat_messages) m
JOIN chat_conversations c ON c.session_id = m.session_id
WHERE m.role = 'user'
ORDER BY m.id;

INSERT INTO chat_feedback (id, created_at, vote, session_id, language, zone_id, topic_id, item_id, mode, question, answer)
VALUES
    (md5('dg-1'), pg_temp.luc(-6, '08:45')::integer, 'up', 'phien-mau-1', 'vi', 'bridge', NULL, NULL, NULL,
     'Cầu Hiền Lương bắc qua sông nào?', 'Cầu Hiền Lương bắc qua sông Bến Hải, tỉnh Quảng Trị [S1].'),
    (md5('dg-2'), pg_temp.luc(-2, '10:20')::integer, 'up', 'phien-mau-2', 'en', 'bridge', NULL, NULL, NULL,
     'Which river does the Hien Luong Bridge cross?', 'The Hien Luong Bridge crosses the Ben Hai River [S1].'),
    (md5('dg-3'), pg_temp.luc(-1, '08:40')::integer, 'down', 'phien-mau-3', 'vi', 'bridge', NULL, NULL, 'abstain',
     'Hôm nay thời tiết thế nào?', 'Kho tư liệu chưa có thông tin này.');

INSERT INTO narrations (audio_id, language, voice_id, model, text_chars, n_segments, path, status, error, created_at) VALUES
    (md5('am-1'), 'vi', 'giong-mau-vi', 'tinyvoca-onnx', 820, 4, 'mau-1.wav', 'ready', NULL, (now() AT TIME ZONE 'UTC') - interval '6 days'),
    (md5('am-2'), 'en', 'giong-mau-en', 'piper',         760, 4, 'mau-2.wav', 'ready', NULL, (now() AT TIME ZONE 'UTC') - interval '2 days'),
    (md5('am-3'), 'zh', 'giong-mau-zh', 'piper',         310, 3, 'mau-3.wav', 'ready', NULL, (now() AT TIME ZONE 'UTC') - interval '2 days');

-- ---------------------------------------------------------------------
-- Quản trị và biên tập
-- ---------------------------------------------------------------------
INSERT INTO admin_audit_logs (actor_id, action, target, at) VALUES
    (md5('tk-admin'), 'update_demo_settings', 'demo',         pg_temp.luc(-29, '09:00')),
    (md5('tk-admin'), 'cancel_pending_order', md5('don-11'),  pg_temp.luc(-2, '15:00')),
    (md5('tk-admin'), 'lock_account',         md5('tk-dung'), pg_temp.luc(-1, '08:50')),
    (md5('tk-admin'), 'end_visit',            md5('tk-binh'), pg_temp.phut_truoc(50));

INSERT INTO editorial_entries (id, kind, zone_id, title, text, url, chunk_id, published, updated_at) VALUES
    (md5('bt-1'), 'zone', 'museum', 'Hướng dẫn tham quan (mẫu)', 'Nên bắt đầu từ nhà trưng bày rồi ra cầu Hiền Lương.',
     NULL, NULL, true, pg_temp.luc(-8, '09:00')::integer),
    (md5('bt-2'), 'zone', 'flag', 'Ghi chú chờ duyệt (mẫu)', 'Nội dung nháp, chưa hiển thị cho khách.',
     NULL, NULL, false, pg_temp.luc(-3, '09:00')::integer);

COMMIT;
