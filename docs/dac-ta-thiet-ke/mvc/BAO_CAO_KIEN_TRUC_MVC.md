# Kiến trúc MVC của hệ thống thuyết minh bảo tàng Hiền Lương – Bến Hải

Sơ đồ: ![Sơ đồ MVC](so-do-mvc.png) (bản vector: `so-do-mvc.svg`).

## 1. Mô hình áp dụng

Hệ thống được tổ chức theo mẫu kiến trúc Model–View–Controller (Sommerville, *Software Engineering*, 10th ed., mục 6.3). Vì đây là ứng dụng web có giao diện React tách rời máy chủ FastAPI, ba thành phần được phân bố như sau:

| Thành phần | Vai trò theo Sommerville | Hiện thực trong dự án |
|---|---|---|
| **View** | Hiển thị Model, gửi sự kiện người dùng tới Controller | Các component React trong `frontend/src`: bản đồ và trang khu vực (`SiteEntry`, `Zones`, `Museum`, `Guide`), hỏi đáp (`ChatDock`, `Assistant`), thuyết minh (`Narration`, `audio.ts`), mua vé (`VisitPortal`, `PaymentPage`, `ClientDashboard`), quản trị và check-in (`AdminPanel`, `AdminTicketOrders`, `QrCamera`). Mọi lời gọi máy chủ đi qua lớp API tập trung `mg.ts` và `visitPortalApi.ts`. |
| **Controller** | Ánh xạ hành động người dùng thành cập nhật Model, chọn View | Các router FastAPI trong `museum-guide/backend/app/api/` (`chat.py`, `tickets.py`, `accounts.py`, `topics.py`, `narration.py`…). Router kiểm tra dữ liệu vào bằng schema Pydantic, kiểm tra quyền bằng `Depends`, gọi tầng Model và trả JSON, ảnh QR hoặc luồng SSE. `main.py` đăng ký router, middleware và xử lý lỗi chung. |
| **Model** | Đóng gói trạng thái ứng dụng, báo View khi trạng thái đổi | `app/database/` (lược đồ SQLAlchemy cho kho tư liệu, tài khoản, vé, hội thoại; `repository.py`, `mongo_operations.py` để truy vấn) và `app/services/` (RAG: `rag_service`, `retrieval_service`, `llm_service`; giọng nói: `tts_service`, `narration_service`; vé: `ticket_service`, `visit_wallet`; thông báo: `live_events`). Dữ liệu lưu ở SQLite, chỉ mục Chroma, MongoDB tuỳ chọn. |

## 2. Các luồng tương tác

- **User events (View → Controller):** người dùng hỏi chatbot, đặt vé, quét QR, đăng nhập; View gửi HTTP request qua `mg.ts`/`visitPortalApi.ts` tới router tương ứng.
- **State change (Controller → Model):** router gọi service để thay đổi trạng thái, ví dụ `ticket_service.create_order`, `pay_demo`, `inspect_ticket(consume=True)` khi check-in, hoặc lưu lượt hội thoại.
- **View selection (Controller → View):** mã trạng thái HTTP và nội dung JSON quyết định View hiển thị gì (ví dụ 401/403 đưa khách về trang đăng nhập/mua vé; vé `paid` hiện mã QR).
- **State query (View → Model):** View đọc trạng thái qua các endpoint GET (chủ đề, hiện vật, dòng thời gian, danh sách vé). Trong ứng dụng web, truy vấn này đi qua router đọc chứ không truy cập CSDL trực tiếp.
- **Change notification (Model → View):** máy chủ đẩy thay đổi bằng Server-Sent Events: `/api/chat/stream` gửi từng phần câu trả lời RAG, `/api/account/events` báo khi vé hoặc tài khoản thay đổi (dựa trên `services/live_events.py`, có khi chạy chế độ vận hành MongoDB), View cập nhật ngay mà không cần tải lại.

## 3. Ví dụ: đặt vé và check-in bằng QR

1. Khách chọn ngày và số khách trên `VisitPortal` (View) → `POST /api/tickets`.
2. `api/tickets.py` (Controller) kiểm tra dữ liệu (`Order`) và đăng nhập, gọi `ticket_service.create_order` (Model) để áp quy tắc ngày và giá, lưu bảng `visitor_tickets`.
3. Khách bấm thanh toán demo → `pay_demo` sinh mã QR một lần; View hiển thị ảnh QR.
4. Nhân viên quét QR trên `QrCamera` → `POST /api/tickets/check` → `inspect_ticket(consume=True)` chuyển vé sang `used`. Ở chế độ MongoDB, `live_events` còn báo cho trang của khách tự cập nhật trạng thái.

## 4. Điều chỉnh để bám MVC

- Trước đây `api/tickets.py` vừa định tuyến vừa chứa quy tắc giá, trạng thái và câu truy vấn CSDL. Phần nghiệp vụ đã được tách sang `services/ticket_service.py`; router chỉ còn vai trò Controller. `services/visit_wallet.py` cũng không còn phụ thuộc ngược vào tầng `api`.
- Phía giao diện, component không tự gọi `fetch`; lời gọi máy chủ gom ở `mg.ts`, `visitPortalApi.ts` và `audio.ts`.
- Còn lại: một số router khác (`accounts.py`, `editorial.py`, `documents.py`, `images.py`) vẫn truy vấn CSDL trực tiếp, và tầng service vẫn báo lỗi bằng `HTTPException` của FastAPI. Có thể tách tiếp theo cùng cách làm với vé.

## 5. Lợi ích

Tách Model khỏi Controller giúp kiểm thử nghiệp vụ (giá vé, QR một lần, RAG có trích nguồn) độc lập với HTTP; có thể đổi giao diện React hoặc đổi nơi lưu trữ (SQLite ↔ MongoDB) mà không sửa phần còn lại; nhiều View (khách, nhân viên, quản trị) dùng chung một Model.
