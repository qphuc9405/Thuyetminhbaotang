# Báo cáo: đa ngôn ngữ vi/en/zh cho trang tài khoản, vé và thanh toán

Ngày 10/12/2026. Xử lý mục P8 trong `docs/bao-cao/kiem-thu/QA_TONG_THE_10-12-2026.md`. Không sửa backend.

## 1. Phạm vi đã dịch

| Trang / thành phần | File |
|---|---|
| Khung `/tickets`, `/profile`, `/pay`, `/admin`: header, footer, màn chờ, lỗi kết nối, màn "Đang xác nhận lượt tiếp theo…" | `SiteEntry.tsx` |
| `/login`, `/register`, đăng nhập quản trị | `AuthView.tsx` (bảng chữ chuyển sang `AUTH_COPY`) |
| Bảng vé của khách, hộp thoại thanh toán QR | `ClientDashboard.tsx` |
| Hồ sơ cá nhân | `ProfilePanel.tsx` |
| Trang thanh toán demo `/pay` | `PaymentPage.tsx` |
| Camera quét QR thanh toán | `QrCamera.tsx` |
| Nút tài khoản nổi trong Nhà trưng bày | `MuseumAccount.tsx` |
| Thiết lập admin đầu tiên `/admin/setup` | `AdminSetup.tsx` |
| Khu quản trị: thanh bên, tổng quan, khách hàng, lượt đang chạy, cấu hình, nhật ký | `AdminWorkspace.tsx` |
| Sổ đơn vé, soát vé tại cửa, vào cửa theo ngày, khung biên tập, phiếu QR điểm tham quan, danh sách câu bị 👎 | `AdminTicketOrders.tsx`, `AdminPanel.tsx` |
| Cổng vé cũ dạng modal (còn dùng trong test) | `VisitPortal.tsx` (bổ sung chuỗi còn sót) |
| Lời chào + video: thương hiệu ở header, `alt` ảnh hướng dẫn viên | `MuseumIntro.tsx` |
| Thông báo "Không lưu được tiến độ tham quan" trong bảo tàng | `App.tsx`, `i18n.tsx` |

`VisitMeter.tsx` đã dùng `useT()` từ trước. Nó hiện được dịch đúng trên trang vé/hồ sơ vì khung tài khoản nay truyền ngôn ngữ thật vào `LangContext` (trước đây cố định `"vi"`).

## 2. Cơ chế

- File mới `frontend/src/accountI18n.tsx`:
  - `ACCOUNT_COPY`: 164 khoá mới cho trang khách và lỗi máy chủ.
  - `AUTH_COPY`: 47 khoá. Gồm 46 khoá chuyển nguyên từ `AuthView.tsx` và 1 khoá mới `emailPh`.
  - Hàm `ta()`, `useAT()`, `problemOf()`, `problemText()`, `knownServerError()`.
  - Định dạng: `formatMoney()`, `formatVisitDate()`, `formatDateTime()`, `formatTime()`.
  - Ngôn ngữ dùng chung: `useStoredLang()`, `saveStoredLang()`, `readStoredLang()`.
  - Bộ chọn ngôn ngữ dùng chung `LanguageSwitch`.
- File mới `frontend/src/adminI18n.ts` có `ADMIN_COPY` với 158 khoá, cùng `tAdmin()` và `useAdminT()`.
- `i18n.tsx` thêm khoá `progressSaveFail` và xuất `DICT` để test kiểm tra.
- `portalLabels` (VisitPortal) thêm 4 khoá cho mỗi ngôn ngữ. `INTRO_COPY` (MuseumIntro) thêm 3 khoá cho mỗi ngôn ngữ.
- Cấu trúc giống `i18n.tsx`: mỗi khoá là `{ vi, en, zh }`, biến dạng `{x}`, thiếu thì lùi về `vi`. Không thêm thư viện.
- Câu chữ tiếng Việt giữ nguyên. Ngoại lệ duy nhất là ô nhập email ở trang đăng nhập: placeholder `ban@example.com` vẫn giữ cho tiếng Việt, en/zh dùng `you@example.com`.

### Đổi ngôn ngữ

- Trang đăng nhập/đăng ký vẫn dùng bộ chọn `VI · EN · 中` ở góc trên.
- Khung `/tickets`, `/profile`, `/pay`, `/admin` có thêm bộ chọn `VI · EN · 中` trong header, nằm cạnh tài khoản. Trên điện thoại, bộ chọn nằm cùng hàng với thanh điều hướng.
- Lựa chọn lưu vào `localStorage` khoá `tm-lang`, đúng khoá mà bản đồ bảo tàng và `MuseumIntro` đang dùng.
  - Chọn ở trang vé thì vào bảo tàng giữ nguyên ngôn ngữ, và ngược lại.
  - Khi `App.tsx` và `MuseumIntro.tsx` đổi ngôn ngữ, chúng phát sự kiện để khung tài khoản trong cùng tab cập nhật.
  - Tab khác cập nhật qua sự kiện `storage`.
- Chưa có lựa chọn nào thì mặc định tiếng Việt, như AuthView trước đây.
- `<html lang>` được đặt theo ngôn ngữ: `vi`, `en` hoặc `zh-CN`.

### Lỗi máy chủ

- `PortalError` có thêm trường `code`, lấy từ `{"error": {"code"}}`. Lỗi `{"detail"}` không có code.
- Khi hiển thị lỗi:
  - Tiếng Việt: giữ nguyên thông điệp máy chủ.
  - en/zh: dịch theo thứ tự sau.
    1. Thông điệp tiếng Việt đã biết của backend. Có 43 thông điệp (41 khoá, thêm 2 biến thể cùng nghĩa) lấy từ `api/accounts.py`, `mongo_tickets.py`, `visitor_workspace.py`, `admin_operations.py`, `tickets.py`, `database/mongo_operations.py` và handler `validation_error`.
    2. `code` (`validation_error`, `database_unavailable`, `qr_failed`).
    3. Riêng trang đăng nhập: mã HTTP (401/403/409/422/429), như trước.
    4. Không khớp thì giữ thông điệp gốc.
- Lỗi được lưu ở dạng đối tượng, nên khi đổi ngôn ngữ thì thông báo đang hiện cũng được dịch lại.

### Định dạng

- Ngày tham quan `YYYY-MM-DD` được hiểu theo giờ Việt Nam và hiển thị theo `vi-VN`, `en-US` hoặc `zh-CN`. Ví dụ: `30 tháng 11, 2026` / `November 30, 2026` / `2026年11月30日`.
- Mốc giờ (giờ vào cửa, nhật ký quản trị, câu bị 👎) dùng `timeZone: 'Asia/Ho_Chi_Minh'`.
- Tiền: tiếng Việt giữ dạng cũ `30.000 ₫`; en/zh dùng `₫30,000`.

## 3. Kiểm thử

- Test mới `frontend/src/__tests__/i18n_account.test.tsx`, 19 ca:
  - Mọi khoá trong `DICT`, `ACCOUNT_COPY`, `AUTH_COPY` và `ADMIN_COPY` có đủ vi/en/zh và không rỗng. Ngoại lệ có chủ đích: `translationNote.vi`.
  - `portalLabels` và `INTRO_COPY` có cùng bộ khoá ở ba ngôn ngữ.
  - Định dạng ngày, giờ và tiền theo locale.
  - Dịch lỗi theo code và theo thông điệp. `PortalError` giữ `code`.
  - Trang đăng nhập hiển thị đúng en và zh, kể cả lỗi 409 bằng tiếng Trung.
  - Bảng vé hiển thị đúng en và zh: nhãn, trạng thái, ngày, tiền, hộp thoại QR, lỗi 422 được dịch.
  - Trang thanh toán: thành công (en), lỗi 409 (zh), thiếu mã (en).
  - Hồ sơ hiển thị đúng en.
  - Khung `/tickets`: bấm English rồi 中文 thì giao diện đổi ngay và `tm-lang` được lưu.
- Test cũ giữ nguyên, không sửa assertion.
- `npx vitest run`: 10 file, 118/118 ca đạt (trước đó 99 ca).
- `npm run build`: đạt.
  - Bundle JS tăng từ 508,40 kB lên 541,98 kB (gzip 170,2 lên 180,9 kB). Cảnh báo chunk lớn hơn 500 kB đã có từ trước.
- Kiểm tra tay bằng Chrome headless với backend giả lập, khổ 360 px, 390 px và 1366 px, cả ba ngôn ngữ, trang `/tickets` và `/profile`: không tràn ngang, bộ chọn ngôn ngữ hiển thị đủ.
  - Ở 360/390 px, khối tài khoản (tên + nút đăng xuất) vẫn xuống hàng riêng dưới thương hiệu. Hiện tượng này đã có trước đây.

## 4. Phần còn lại

- Dữ liệu người dùng hoặc kho nhập không dịch:
  - tiêu đề và đoạn tư liệu trong mục biên tập;
  - câu hỏi/câu trả lời bị 👎;
  - mã thao tác (`action`) trong nhật ký quản trị;
  - email và tên hiển thị.
- `title` hộp thoại thông báo của trình duyệt và lỗi mạng của `fetch` (ví dụ `Failed to fetch`) vẫn là chữ của trình duyệt.
- Lỗi máy chủ mới chưa có trong danh sách sẽ hiện nguyên văn tiếng Việt ở en/zh. Nên đề nghị agent backend-api trả `error.code` ổn định cho mọi lỗi tài khoản/vé (hiện đa số là `{"detail"}` không có code) để frontend ánh xạ theo code thay cho thông điệp.
- `MapCamera.tsx` còn một `alt` dự phòng tiếng Việt. Chuỗi này không dùng tới vì `App.tsx` luôn truyền `alt` theo ngôn ngữ.

## 5. Cách kiểm tra trên trình duyệt

1. `./run.sh run-online`, mở http://127.0.0.1:5173/login.
2. Bấm `EN` hoặc `中` ở góc trên, rồi đăng nhập. Trang `/tickets` mở đúng ngôn ngữ đã chọn.
3. Trên `/tickets`, đổi ngôn ngữ bằng bộ chọn trong header. Tạo đơn để xem hộp thoại QR, ngày và tiền theo locale.
4. Mở `/profile` và `/pay` (từ nút "Open demo payment"). Vào bảo tàng `/`: ngôn ngữ giữ nguyên.
5. Thử lỗi: tạo đơn cho một ngày quá 90 ngày, hoặc dùng lại một link `/pay` đã thanh toán. Thông báo hiện bằng en/zh.
