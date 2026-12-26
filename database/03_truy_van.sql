-- =====================================================================
-- VĨ TUYẾN 17 · DI SẢN SỐ - Truy vấn tiêu biểu
-- Chạy sau 01_schema.sql và 02_du_lieu_mau.sql. File này không làm đổi dữ liệu:
-- câu 12 có UPDATE nhưng nằm trong giao dịch được ROLLBACK.
-- =====================================================================

-- 1. Doanh thu và số lượt bán theo ngày tham quan (chỉ đơn đã thanh toán)
SELECT visit_date                       AS ngay_tham_quan,
       count(*)                         AS so_don,
       sum(quantity)                    AS so_luot,
       sum(total_vnd)                   AS doanh_thu_vnd,
       sum(sum(total_vnd)) OVER (ORDER BY visit_date) AS luy_ke_vnd
FROM tickets
WHERE status IN ('paid', 'used')
GROUP BY visit_date
ORDER BY visit_date;

-- 2. Doanh thu theo loại vé, dùng đơn giá tại thời điểm đặt
SELECT p.kind                                             AS loai_ve,
       coalesce(sum(i.quantity) FILTER (WHERE t.id IS NOT NULL), 0)                    AS so_ve,
       coalesce(sum(i.quantity * i.unit_price_vnd) FILTER (WHERE t.id IS NOT NULL), 0) AS doanh_thu_vnd
FROM ticket_prices p
LEFT JOIN ticket_items i ON i.kind = p.kind
LEFT JOIN tickets t      ON t.id = i.ticket_id AND t.status IN ('paid', 'used')
GROUP BY p.kind
ORDER BY doanh_thu_vnd DESC, p.kind;

-- 3. Số đơn theo trạng thái và tỷ lệ phần trăm
SELECT status AS trang_thai,
       count(*) AS so_don,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS ty_le_phan_tram
FROM tickets
GROUP BY status
ORDER BY so_don DESC, status;

-- 4. Số lượt còn dùng được trong hôm nay của từng khách
SELECT a.email,
       sum(t.quantity - t.consumed_units) AS luot_con_lai
FROM accounts a
JOIN tickets t ON t.account_id = a.id
WHERE t.status IN ('paid', 'used')
  AND t.visit_date = to_char(now() AT TIME ZONE 'Asia/Ho_Chi_Minh', 'YYYY-MM-DD')
GROUP BY a.id, a.email
HAVING sum(t.quantity - t.consumed_units) > 0
ORDER BY luot_con_lai DESC, a.email;

-- 5. Khách đang tham quan và thời gian còn lại
SELECT a.display_name AS khach,
       to_char(to_timestamp(v.started_at) AT TIME ZONE 'Asia/Ho_Chi_Minh', 'HH24:MI') AS bat_dau,
       ceil((v.expires_at - extract(epoch FROM now())) / 60) AS con_lai_phut
FROM visits v
JOIN accounts a ON a.id = v.account_id
WHERE v.ended_at IS NULL
  AND v.expires_at > extract(epoch FROM now())
ORDER BY v.expires_at;

-- 6. Khu được mở nhiều nhất
SELECT zone_id AS khu,
       count(*) AS so_hanh_trinh,
       rank() OVER (ORDER BY count(*) DESC) AS hang
FROM journey_zones
GROUP BY zone_id
ORDER BY hang, khu;

-- 7. Khách đã đi đủ 6 khu trong một hành trình
SELECT a.display_name AS khach,
       round(((max(z.visited_at) - min(z.visited_at)) / 60)::numeric) AS tong_phut
FROM journeys j
JOIN accounts a      ON a.id = j.account_id
JOIN journey_zones z ON z.journey_id = j.id
GROUP BY j.id, a.display_name
HAVING count(*) = 6;

-- 8. Khách chi nhiều nhất; khách chưa mua vẫn hiện với 0 đồng
SELECT a.display_name AS khach,
       count(t.id) AS so_don_da_tra,
       coalesce(sum(t.total_vnd), 0) AS tong_chi_vnd
FROM accounts a
LEFT JOIN tickets t ON t.account_id = a.id AND t.status IN ('paid', 'used')
WHERE a.role = 'visitor'
GROUP BY a.id, a.display_name
ORDER BY tong_chi_vnd DESC, khach;

-- 9. Lịch sử một đơn vé kèm người thực hiện (đơn mẫu don-01)
SELECT to_char(to_timestamp(e.at) AT TIME ZONE 'Asia/Ho_Chi_Minh', 'YYYY-MM-DD HH24:MI') AS luc,
       e.type AS su_kien,
       a.display_name AS nguoi_thuc_hien
FROM ticket_events e
LEFT JOIN accounts a ON a.id = e.actor_id
WHERE e.ticket_id = md5('don-01')
ORDER BY e.at, e.id;

-- 10. Mức hài lòng với trợ lý AI theo ngôn ngữ
SELECT language AS ngon_ngu,
       count(*) FILTER (WHERE vote = 'up')   AS hai_long,
       count(*) FILTER (WHERE vote = 'down') AS khong_hai_long,
       round(100.0 * count(*) FILTER (WHERE vote = 'up') / count(*), 1) AS ty_le_hai_long
FROM chat_feedback
GROUP BY language
ORDER BY language;

-- 11. Kiểm tra toàn vẹn: phải trả về 0 dòng.
--     Tổng tiền, tổng số lượt và số lượt đã dùng phải khớp với bảng chi tiết.
SELECT t.id, t.quantity, i.so_luot, t.total_vnd, i.tien, t.consumed_units, v.da_dung
FROM tickets t
LEFT JOIN (SELECT ticket_id, sum(quantity) AS so_luot, sum(quantity * unit_price_vnd) AS tien
           FROM ticket_items GROUP BY ticket_id) i ON i.ticket_id = t.id
LEFT JOIN (SELECT ticket_id, count(*) AS da_dung
           FROM visits GROUP BY ticket_id) v ON v.ticket_id = t.id
WHERE t.quantity IS DISTINCT FROM i.so_luot
   OR t.total_vnd IS DISTINCT FROM i.tien
   OR t.consumed_units <> coalesce(v.da_dung, 0);

-- 12. Trừ lượt an toàn khi nhiều yêu cầu đến cùng lúc.
--     UPDATE có điều kiện: đơn còn 1 lượt nên lần đầu trả về 1 dòng, lần sau 0 dòng.
BEGIN;
UPDATE tickets SET consumed_units = consumed_units + 1
WHERE id = md5('don-08') AND status IN ('paid', 'used') AND consumed_units < quantity
RETURNING consumed_units, quantity;

UPDATE tickets SET consumed_units = consumed_units + 1
WHERE id = md5('don-08') AND status IN ('paid', 'used') AND consumed_units < quantity
RETURNING consumed_units, quantity;
ROLLBACK;
