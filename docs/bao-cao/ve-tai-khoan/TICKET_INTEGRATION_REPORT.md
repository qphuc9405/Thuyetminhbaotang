# Báo cáo tích hợp vé tham quan

Rà soát ngày 27/11/2026 trên nhánh `main`, commit nền `b2a63e4` cùng các thay đổi chưa commit trong workspace. Phiên này không commit, pull hay push.

## 1. Kết luận

Workspace đã có gần đủ luồng vé trước phiên này, gồm tài khoản Visitor/Admin, đặt vé theo ngày, thanh toán demo, QR dùng một lần, quét QR và thống kê. Phiên này chỉ bổ sung ba phần còn thiếu so với yêu cầu và ba repository tham chiếu.

1. **Loại vé.** Có bốn loại là người lớn, học sinh–sinh viên, người cao tuổi và trẻ em dưới 6 tuổi. Mỗi đơn có tối đa 10 khách và giá được tính tại backend.
2. **Dashboard vào cửa theo ngày cho Admin.** Màn hình hiện số khách đã vào trên tổng số đã đặt, bảng theo loại vé và danh sách đơn gần nhất. Danh sách không có email hay mã tài khoản.
3. **Thông tin cho nhân viên soát vé.** Kết quả kiểm tra QR hiện cơ cấu loại vé để đối chiếu thẻ học sinh hoặc độ tuổi. Ô tải ảnh QR mở camera sau trên điện thoại.

Kiến trúc giữ nguyên React + FastAPI + SQLite runtime hiện có. Phiên này không thêm backend, database hay thư viện, và không sửa mã RAG, TTS hay giao diện tham quan.

## 2. Giấy phép ba repository

| Repository | Giấy phép | Cách dùng trong phiên |
| --- | --- | --- |
| `Bahaaio/Reservita` | MIT, có tệp `LICENSE` (© 2025 Bahaa Mohamed) | Chỉ tham khảo ý tưởng: QR theo vé, thống kê vé bán và doanh thu. Không sao chép mã. |
| `joelgammah/Attendance-Checkin` | Không có tệp LICENSE và không khai báo giấy phép | Mặc định giữ toàn quyền. Chỉ đọc để đối chiếu chức năng, không sao chép mã. |
| `TGSK07/TourPass` | README ghi MIT nhưng repo không có tệp `LICENSE` | Cách cấp phép chưa rõ ràng nên coi như không được tái sử dụng. Chỉ đối chiếu chức năng. |

Vì phiên này không sao chép mã từ repository nào, dự án không phát sinh nghĩa vụ ghi công theo giấy phép. Mã QR vẫn dùng OpenCV có sẵn trong dự án, không thêm thư viện `qrcode` như Reservita.

## 3. Đối chiếu chức năng

| Chức năng | Reservita | Attendance-Checkin | TourPass | Workspace trước | Sau phiên này |
| --- | --- | --- | --- | --- | --- |
| Đăng nhập, đăng ký | JWT | JWT, Auth0 | Django session | Cookie phiên `HttpOnly`/`SameSite=strict`, mật khẩu scrypt, giới hạn lượt thử | Giữ nguyên |
| Phân quyền Visitor/Admin | User/Agency | Attendee/Organizer/Admin | Không có | `active_account`, `admin_account`; đăng ký luôn tạo `visitor` | Thêm kiểm tra 403 cho các API mới |
| Chọn ngày | Theo sự kiện | Theo sự kiện | `visit_date` | Hôm nay đến 90 ngày tới | Giữ nguyên |
| Loại vé | Loại ghế (VIP/thường) | Không | Một giá | **Một giá 30.000 ₫** | **Bốn loại vé, mỗi đơn tối đa 10 khách** |
| Thanh toán | Mô phỏng | Không | Razorpay thật | `pay-demo`, chỉ áp dụng cho vé `pending` | Giữ nguyên |
| Lịch sử vé | Có | Lượt check-in của tôi | Trang hồ sơ | 100 đơn gần nhất | Thêm cơ cấu loại vé và giờ vào cửa |
| Nội dung QR | JWT chứa `user_id`, `event_id`, `ticket_id` | Token sự kiện | Không có | `museum-ticket:` + token ngẫu nhiên 32 ký tự | Giữ nguyên, thêm test giải mã PNG |
| Xác thực tại backend, chống quét trùng | Kiểm tra JWT | Ràng buộc unique `(event, user)` | Không | Chỉ Admin; `UPDATE … WHERE status='paid'` nguyên tử; vé chỉ dùng đúng ngày đã đặt | Giữ nguyên |
| Quét QR | Trang camera | Không | Không | Nhập mã hoặc tải ảnh QR | Thêm `capture="environment"` |
| Dashboard | Số vé bán, doanh thu | Số người dự, xuất CSV | Không | Tài khoản, đơn, lượt vào, tổng demo | **Thêm trang vào cửa theo ngày và theo loại vé** |

Phiên này không đưa vào email xác nhận, đánh giá, ghế ngồi, sự kiện định kỳ hay cổng thanh toán thật. Đây là các phần ngoài quy trình được yêu cầu.

## 4. Thay đổi mã

| File | Thay đổi |
| --- | --- |
| `museum-guide/backend/app/database/visitor_models.py` | Thêm cột `Ticket.items` kiểu JSON, cho phép NULL. Đơn cũ có `NULL` được hiểu là toàn bộ vé người lớn. |
| `museum-guide/backend/app/database/database.py` | Thêm `add_missing_columns` để `ALTER TABLE ADD COLUMN` các cột nullable còn thiếu. Hàm chỉ thêm cột, không xóa hay đổi dữ liệu. |
| `museum-guide/backend/app/api/tickets.py` | Thêm `TICKET_TYPES`. `Order` nhận `items` hoặc trường cũ `quantity` và từ chối khi gửi cả hai. `/offer` trả danh sách loại vé. Thêm `GET /api/tickets/day?visit_date=` chỉ cho Admin. |
| `frontend/src/visitPortalApi.ts` | Thêm kiểu `TicketType` và `DaySummary`. |
| `frontend/src/VisitPortal.tsx` | Chọn số lượng theo loại vé và tính tổng tiền. Báo lỗi khi vượt 10 khách. Lịch sử hiện cơ cấu vé và giờ vào cửa. Có nhãn Việt, Anh và Trung. |
| `frontend/src/AdminPanel.tsx`, `visit-portal.css` | Thêm mục Vào cửa theo ngày. Kết quả soát vé hiện cơ cấu loại vé. |
| `museum-guide/backend/tests/test_visitor_operations.py` | Thêm 2 ca test, xem mục 6. |
| `frontend/src/__tests__/portal.test.tsx` | Cập nhật ca đặt vé theo loại và thêm ca Admin. |

API cũ vẫn tương thích. `POST /api/tickets` với `{"visit_date", "quantity"}` tạo vé người lớn như trước.

## 5. QR và bảo mật

- QR chỉ chứa chuỗi `museum-ticket:<token>`. Token là `secrets.token_urlsafe(24)`, sinh khi thanh toán demo. Test giải mã ảnh PNG và xác nhận chuỗi không chứa email, mã tài khoản, mã đơn hay ngày tham quan.
- Chỉ Admin dùng được `/check`, `/scan` và `/day`. Visitor nhận 403, khách chưa đăng nhập nhận 401. Các API ghi dữ liệu yêu cầu header `X-Museum-Action` để chặn form gửi từ site khác.
- Lượt quét đầu đổi trạng thái `paid → used` bằng một câu `UPDATE` có điều kiện. Hai yêu cầu đồng thời cho kết quả 200 và 409. Mọi lượt kiểm tra, ghi nhận hoặc tải ảnh lại sau đó đều trả 409.
- Token bị sửa trả 404, sai định dạng trả 422 và vé của ngày khác trả 409.
- Giá do backend tính. Loại vé lạ, số lượng âm, số dạng chuỗi và tổng 0 hoặc trên 10 khách đều bị từ chối với mã 422.

## 6. Kiểm thử trước và sau

| Bộ kiểm thử | Trước | Sau |
| --- | --- | --- |
| Backend vé, tài khoản, biên tập (`test_visitor_operations.py`) | 3/3 | **5/5** |
| Backend đầy đủ (`pytest` trong `museum-guide/backend`) | Nhật ký cũ ghi 147 ca | **149/149** (147 ca cũ và 2 ca mới, gồm RAG, TTS, chat và API) |
| Frontend (`vitest`) | 17/17 | **18/18** |
| Build TypeScript + Vite | Đạt | **Đạt** |

Hai ca backend mới:

- `test_full_flow_with_ticket_types_qr_privacy_and_replay` chạy trọn luồng **đăng nhập → chọn ngày và loại vé → đặt vé → thanh toán demo → nhận QR → Admin quét → vé đã sử dụng**. Ca này còn kiểm tra 8 dữ liệu đầu vào sai, phân quyền 401/403, QR không chứa dữ liệu cá nhân, token bị sửa, quét lại bị từ chối, lịch sử của khách và dashboard theo ngày không lộ email.
- `test_future_ticket_rejected_at_gate_and_legacy_rows_migrate` tạo SQLite runtime theo schema cũ chưa có cột `items` và kiểm tra migration, API `quantity` cũ, việc vé ngày tương lai bị từ chối tại cổng và cách đọc dòng `items=NULL`.

Phiên này cũng chạy migration trên một **bản sao** của `museum-guide/data/runtime/state.db`. Cột `items` được thêm, `integrity_check=ok` và lần chạy lại không lỗi. Tệp gốc không bị sửa. Lần đầu khởi động backend với mã mới sẽ tự thêm cột này vào SQLite runtime thật.

Lệnh chạy lại:

```bash
(cd museum-guide/backend && ../../.venv/bin/python -m pytest tests/test_visitor_operations.py -q)
(cd frontend && npx vitest run && npm run build)
```

## 7. Hạn chế còn lại

- Giá vé là giá mô phỏng, chưa phải biểu giá chính thức của di tích. Có thể sửa tại `TICKET_TYPES` trong `tickets.py`.
- Trình duyệt chưa có chế độ quét camera liên tục. Trên điện thoại, ô tải ảnh mở camera để chụp rồi gửi về backend giải mã. Chế độ quét liên tục cần thêm thư viện hoặc `BarcodeDetector`, vốn không có trên mọi trình duyệt.
- Chưa có xuất CSV như Attendance-Checkin, chưa hoàn tiền sau khi thanh toán và chưa tự hủy đơn `pending` quá hạn.
- Hai test giao diện dùng `fetch` giả lập. Phiên này chưa chạy lại demo bằng Chrome trên backend thật.
