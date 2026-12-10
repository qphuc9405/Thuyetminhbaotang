# Đề xuất nâng cấp trang quản trị (Admin Studio)

Ngày 06/12/2026. Trạng thái: **chờ người dùng duyệt**. Chưa có dòng code nào được viết theo đề xuất này.

## 1. Bối cảnh

### 1.1 Yêu cầu gốc
Nguồn: `tai_lieu_bo_sung/02_thiet_ke_va_bao_cao/baocao_tien_do_beamer.tex`.

- **User story E07:** "Với vai trò Người quản lý, tôi muốn cập nhật nội dung, hiện vật và tư liệu để thông tin luôn được bổ sung." Gồm 4 task:
  - T01: Đăng nhập quản trị.
  - T02: Thêm, sửa, xoá hiện vật.
  - T03: Cập nhật tư liệu, nguồn.
  - T04: Dựng lại kho tri thức.
- **Use case Người quản lý:** đăng nhập quản trị; quản lý nội dung, tư liệu, vé, người dùng; xem thống kê.
- **Sơ đồ lớp:** ban đầu có `Account`, `Visitor`, `Admin`, `TicketChecker`. Đã sửa ngày 06/12 theo quyết định của người dùng: chỉ còn hai loại người dùng `Visitor` và `Admin` (tối đa 2), kế thừa lớp trừu tượng `Account`; việc soát vé thuộc `Admin` (`scripts_drawio/uml_v3.py`).

### 1.2 Hiện trạng

| Đã có trong `/admin` | Chưa có, hoặc chỉ làm được bằng dòng lệnh |
|---|---|
| Tổng quan số liệu, sổ đơn vé có lọc, huỷ đơn đang chờ thanh toán | Thêm, sửa, xoá hiện vật (T02). Hiện phải sửa tay `knowledge_base/zones.json` |
| Danh sách tài khoản, khoá/mở khoá khách, tạo tài khoản | Duyệt nguồn và nhập tư liệu (T03). Hiện chỉ có CLI `app.knowledge_import` |
| Lượt tham quan đang chạy; kết thúc lượt | Dựng lại chỉ mục (T04). Hiện phải dừng backend và chạy `kb reindex` |
| Soát vé QR, vào cửa theo ngày | Giới hạn số admin (hiện tạo được không giới hạn); màn soát vé gọn cho điện thoại |
| Cấu hình giá và thời lượng mô phỏng | Nâng/hạ admin, đặt lại mật khẩu, thu hồi phiên, đổi mật khẩu |
| Mục biên tập theo khu; xem câu bị đánh giá 👎 | Huỷ hoặc hoàn tiền mô phỏng cho đơn đã trả, hoàn tác soát vé, cộng giờ cho lượt |
| Nhật ký 100 thao tác gần nhất | Thống kê theo ngày, thống kê chatbot, cảnh báo quota Groq; nhật ký đầy đủ có người thực hiện |

Chi tiết từng hạn chế, kèm vị trí file và dòng, nằm ở bản rà soát ngày 06/12.

## 2. Mục tiêu và nguyên tắc

**Mục tiêu.** Người quản lý làm được trọn vòng đời nội dung trên web, không cần dòng lệnh: nhập tư liệu, đối chiếu, duyệt, cập nhật kho, sửa hiện vật, rồi kiểm tra lại chatbot. Song song, bổ sung phần vận hành vé và tài khoản còn thiếu.

**Nguyên tắc bắt buộc.** Đây là các quy tắc sẵn có của dự án, đề xuất này không nới quy tắc nào.

1. **Bằng chứng trước.**
   - Duyệt nguồn là việc của **người**: chỉ người có quyền bấm nút mới duyệt được. Hệ thống không bao giờ tự đặt `reviewed_verified`.
   - Mỗi lần duyệt ghi lại người duyệt, thời điểm và ghi chú, giống `--reviewer` của CLI.
   - Không đổi `rag_service.py` (cổng bằng chứng, nút từ chối, anchor của câu "hiện vật này").
2. **Không ghi đè lịch sử.**
   - Mọi thao tác ghi đều có sao lưu hoặc phiên bản và hoàn tác được.
   - Kho tư liệu dùng lại cơ chế backup, batch và rollback sẵn có của `database/import_store.py`.
3. **Bảo mật giữ nguyên.**
   - Cookie `museum_session` HttpOnly, SameSite=strict.
   - Mọi request ghi phải qua `check_write`.
   - Lỗi theo hai dạng `{"error":{code,message}}` và `{"detail"}`.
   - Không trả token QR trong bất kỳ danh sách nào.
   - Cột runtime mới phải cho phép rỗng (nullable).
4. **Tính năng mới đặt sau cờ cấu hình khi chạm tới chatbot.** Mặc định giữ hành vi cũ.
5. **Mỗi API mới có test; mỗi màn hình mới có test vitest.**
   - Backend dùng `httpx.MockTransport` và Mongo test như hiện nay.
   - Frontend mock `fetch`.
6. **Phân công theo CLAUDE.md:**
   - `backend-api`: API tài khoản, vé, lượt, thống kê, nhật ký.
   - `rag-chatbot`: API kho tư liệu, duyệt nguồn, dựng lại chỉ mục, hiện vật.
   - `frontend-react`: giao diện, làm theo hợp đồng API do backend trả về.

## 3. Vai trò và phân quyền

**Quyết định của người dùng (06/12/2026):** chỉ có **hai vai trò**, `admin` và `visitor`. Hệ thống có **tối đa 2 tài khoản admin**; mọi tài khoản khác là `visitor`. Không thêm vai trò soát vé hay biên tập viên. Mọi việc quản trị, kể cả soát vé, duyệt nguồn và sửa hiện vật, đều do 2 admin này làm.

| Quyền | `admin` (tối đa 2) | `visitor` (mặc định) |
|---|---|---|
| Soát vé, vào cửa theo ngày, sổ đơn, huỷ/hoàn đơn, cấp lại QR | ✓ | |
| Quản lý tài khoản, mật khẩu, khoá/mở khoá visitor | ✓ | |
| Cấu hình giá, thời lượng, sức chứa | ✓ | |
| Nhập tư liệu, **duyệt/từ chối/rút nguồn**, dựng lại chỉ mục | ✓ | |
| Sửa, thêm, ẩn hiện vật; mục biên tập; thống kê; nhật ký | ✓ | |
| Vào bảo tàng `/` không cần lượt 300 giây | ✓ | |
| Mua vé, dùng lượt, xem hồ sơ và vé của mình, đổi mật khẩu của mình | ✓ | ✓ |

**Cách giữ đúng "tối đa 2 admin":**
- **Đăng ký công khai** (`/api/account/register`) luôn tạo `visitor`. Hành vi này đã có từ trước và giữ nguyên.
- **Mọi đường tạo hoặc nâng admin đều kiểm giới hạn:**
  - `POST /api/admin/users` với `role=admin`.
  - `PATCH /api/admin/users/{id}` đổi `role` sang `admin`.
  - CLI `python -m app.account_admin`.
  - Link `admin-setup`. Đường này vốn chỉ dùng được khi chưa có admin nào.
  - Đường nào cũng từ chối khi đã có 2 admin: API trả **409** "Đã đủ 2 tài khoản quản trị", CLI báo lỗi tương tự.
- **Bảo đảm cả khi hai request chạy đồng thời:**
  - Giới hạn được kiểm bằng một bộ đếm trong Mongo: `settings._id='admin_slots'`, cập nhật có điều kiện `count < 2`.
  - Không chỉ đếm rồi mới chèn, vì hai request cùng lúc có thể cùng thấy 1 admin và cùng tạo thêm, thành 3.
- **Hạ quyền và khoá:**
  - Một admin hạ được admin còn lại xuống `visitor` để nhường chỗ cho người khác.
  - Không hạ được chính mình khi mình là admin cuối cùng.
  - Không khoá tài khoản admin, giữ như hiện nay (`admin_operations.py:55`). Muốn khoá thì hạ xuống `visitor` trước.
  - Đổi vai trò thì xoá mọi phiên của tài khoản đó. Người dùng đăng nhập lại sẽ nhận quyền mới.
- **Kiểm quyền vẫn ở backend theo từng request** (`active_account` → `admin_account`, `api/accounts.py:95-114`). Giao diện chỉ dùng vai trò để ẩn hoặc hiện menu.
- **Dữ liệu cũ:** hiện có 1 admin (đếm ngày 06/12). Nếu một máy nào đó đã có nhiều hơn 2 admin, backend không tự hạ ai mà chỉ chặn tạo thêm. Trang admin hiện cảnh báo để người dùng tự xử lý.
- **Gom các chỗ đang so `role == 'admin'`** về một hàm `is_admin(account)` ở backend và một hàm dùng chung ở frontend. Các chỗ hiện có:
  - backend: `api/accounts.py:215`; `api/visitor_workspace.py:70, 92, 99, 131`;
  - frontend: `SiteEntry.tsx:131, 137`, `MuseumAccount.tsx:23, 53, 65`, `VisitPortal.tsx:145, 154`, `VisitMeter.tsx:36`, `AdminWorkspace.tsx:54-55`.

## 4. Các hạng mục

Mỗi hạng mục được mô tả theo thứ tự: user story → chức năng → hợp đồng API (dự kiến) → dữ liệu → tiêu chí nghiệm thu.

### Giai đoạn 1: Nền tảng (vai trò, tài khoản, nhật ký)

**US-1.1.** Với vai trò quản trị viên, tôi muốn nâng một visitor thành admin hoặc hạ admin còn lại về visitor, để giao quyền quản trị cho đúng người. Hệ thống không bao giờ vượt quá 2 admin.

**US-1.2.** Với vai trò quản trị viên, tôi muốn đặt lại mật khẩu và thu hồi phiên của một tài khoản, để xử lý khi tài khoản bị lộ.

**US-1.3.** Với vai trò người dùng đã đăng nhập, tôi muốn tự đổi mật khẩu.

**US-1.4.** Với vai trò quản trị viên, tôi muốn xem nhật ký đầy đủ (ai, làm gì, lúc nào, trước và sau) và lọc được.

**US-1.5.** Với vai trò quản trị viên, tôi muốn xem hồ sơ một khách: các đơn vé, lịch sử lượt, các lần vào bảo tàng.

| Method | Đường dẫn | Request | Response | Lỗi |
|---|---|---|---|---|
| PATCH | `/api/admin/users/{id}` | `{disabled?, role?: admin\|visitor}` | tài khoản công khai | 404; **409 khi đã đủ 2 admin**; 409 khi tự hạ quyền admin cuối cùng; 409 khi khoá admin; 422 khi vai trò không hợp lệ |
| POST | `/api/admin/users/{id}/reset-password` | `{}` | `{temporary_password}` (chỉ hiện một lần) | 404 |
| POST | `/api/admin/users/{id}/revoke-sessions` | `{}` | `{revoked: n}` | 404 |
| GET | `/api/admin/users/{id}` | — | `{account, orders[], visits[], journeys[]}`, không có token QR | 404 |
| POST | `/api/account/password` | `{current, new}` | 204 | 401 khi sai mật khẩu cũ; 422 khi mật khẩu mới yếu |
| GET | `/api/admin/audit` | `?actor=&action=&from=&to=&page=` | `{items[{at, actor_email, action, target, before?, after?}], total}` | — |

**Dữ liệu:**
- Thêm `admin_audit.before` và `admin_audit.after`, là các trường nhỏ đã lược bớt dữ liệu nhạy cảm.
- Đặt lại mật khẩu thì xoá mọi phiên `sessions` của tài khoản đó.
- Tài khoản bị khoá cũng bị xoá phiên ngay.

**Ghi vào nhật ký các thao tác:** biên tập; soát vé; duyệt nguồn; dựng lại chỉ mục; sửa hiện vật.

**Nghiệm thu:**
- Visitor gọi bất kỳ API `/api/admin/*` nào thì nhận 403.
- Tạo hoặc nâng admin thứ 3, bằng API hay CLI, đều bị từ chối, kể cả khi hai request chạy đồng thời (có test).
- Hệ thống luôn còn ít nhất một admin.
- Tài khoản bị khoá đã bị chặn ngay từ request kế tiếp (403, `mongo_operations.session_account`); giữ nguyên hành vi này. Thu hồi phiên thì request kế tiếp nhận 401.
- Nhật ký hiển thị email người thực hiện.

### Giai đoạn 2: Kho tư liệu trên web (T03, T04)

**US-2.1.** Với vai trò quản trị viên, tôi muốn xem danh sách nguồn kèm trạng thái, số đoạn, nơi đăng, ngày, link, và lọc theo trạng thái hoặc khu.

**US-2.2.** Với vai trò quản trị viên, tôi muốn mở một nguồn để đọc từng đoạn: nội dung, trang in, khu/chủ đề/hiện vật, cờ cảnh báo OCR.

**US-2.3.** Với vai trò quản trị viên, tôi muốn **duyệt, từ chối hoặc rút** một nguồn kèm ghi chú bắt buộc. Tên người duyệt lấy từ tài khoản của tôi.

**US-2.4.** Với vai trò quản trị viên, tôi muốn tải lên tài liệu mới (`.md`/`.txt` kèm `.meta.json`, hoặc điền form metadata). Hệ thống chạy "kiểm tra" trước, cho tôi xem báo cáo, rồi mới nhập. Tài liệu mới luôn ở trạng thái **chờ duyệt**.

**US-2.5.** Với vai trò quản trị viên, tôi muốn sửa metadata của nguồn (tác giả, nơi đăng, ngày, URL) và phạm vi khu/chủ đề/hiện vật **của từng đoạn**.

**US-2.6.** Với vai trò quản trị viên, tôi muốn bấm "Cập nhật chỉ mục" để chatbot dùng ngay nội dung vừa duyệt mà **không phải khởi động lại** backend, và xem được tiến độ.

**US-2.7.** Với vai trò quản trị viên, tôi muốn hoàn tác một lô nhập hoặc một lần duyệt.

| Method | Đường dẫn | Ghi chú |
|---|---|---|
| GET | `/api/admin/kb/sources?status=&zone=&q=&page=` | Lấy từ `kb_import_documents` và `sources` |
| GET | `/api/admin/kb/sources/{source_id}` | Nguồn, các đoạn, lịch sử duyệt, bằng chứng đang trỏ tới (hiện vật nào trích dẫn nguồn này) |
| POST | `/api/admin/kb/sources/{source_id}/review` | `{status: approved\|rejected\|pending, note}` (note bắt buộc). Gọi `import_store.set_review(..., reviewer=<email>)` |
| POST | `/api/admin/kb/sources/{source_id}/withdraw` | `{note}` |
| PATCH | `/api/admin/kb/sources/{source_id}` | Sửa metadata nguồn; ghi vào lô mới nên hoàn tác được |
| PATCH | `/api/admin/kb/chunks/{chunk_id}/scope` | `{zone_id, topic_id?, item_id?}`, kiểm hợp lệ với `zones.json` |
| POST | `/api/admin/kb/check` | multipart, tối đa 2 MB/tệp; trả báo cáo `plan()` và không ghi gì |
| POST | `/api/admin/kb/import` | Cùng tệp đã kiểm (khớp hash); trả `batch_id`; trạng thái chờ duyệt |
| POST | `/api/admin/kb/batches/{batch_id}/rollback` | Dùng `rollback_batch` |
| POST | `/api/admin/kb/reindex` | 202 kèm `{job_id}`; chỉ chạy một job tại một thời điểm |
| GET | `/api/admin/kb/jobs/{job_id}` | `{state: queued\|running\|done\|failed, progress, result}` |
| GET | `/api/admin/kb/status` | Số nguồn và đoạn theo trạng thái, số bản ghi Chroma, lần cập nhật chỉ mục cuối, có khớp SQLite không |

**Thiết kế "cập nhật nóng" (US-2.6).** Đây là phần kỹ thuật khó nhất của đề xuất.

1. Job chạy trong luồng nền của chính backend, giữ `maintenance_lock`. Bước 1: đọc các đoạn đủ điều kiện từ SQLite, rồi `update_chroma(...)` như lệnh `kb reindex`.
2. Bước 2: dựng mới `index`, `ContextManager` và `RagService` trong bộ nhớ, rồi **đổi con trỏ một lần** trên `app.state`. Request đang chạy vẫn dùng bản cũ cho tới khi xong.
3. Trong lúc job chạy, chat vẫn trả lời bằng chỉ mục cũ. Mọi thao tác ghi kho khác bị khoá và trả 409 "Đang cập nhật chỉ mục".
4. Nếu job lỗi thì giữ chỉ mục cũ, báo lỗi và ghi nhật ký.
5. Đặt sau cờ `ADMIN_KB_HOT_RELOAD=true`. Khi tắt, nút chỉ báo "cần khởi động lại backend", và hướng dẫn chạy lệnh `kb reindex`.
6. Chỉ áp cho kho làm việc theo `DATABASE_URL`. **Không ghi vào `data/published/museum-guide.db`.** Muốn phát hành bản tải về vẫn làm bằng lệnh riêng, theo yêu cầu.

**Bảo vệ khi duyệt:**
- Màn duyệt hiển thị cảnh báo khi nguồn có đoạn trùng nội dung với nguồn đã duyệt, ví dụ WEB007 trùng WEB006.
- Màn duyệt hiển thị cảnh báo khi đoạn chưa có khu.
- Màn duyệt hiển thị cảnh báo khi đoạn có dấu hiệu OCR hỏng.
- Không chặn duyệt; người duyệt tự quyết.

**Nghiệm thu:**
- Duyệt một nguồn rồi cập nhật chỉ mục. Không khởi động lại, câu hỏi về nội dung nguồn đó được trả lời và trích đúng nguồn.
- Rollback đưa kho về như trước.
- Test hiện có của `knowledge_import` vẫn đạt.
- Thời gian dựng lại với 850 đoạn được đo và ghi vào báo cáo.

### Giai đoạn 3: Hiện vật và nội dung trưng bày (T02)

**US-3.1.** Với vai trò quản trị viên, tôi muốn sửa một hiện vật: tên, lời thuyết minh vi/en/zh, ghi chú "cần bổ sung nguồn", ảnh từ kho ảnh, và trích dẫn chọn từ nguồn **đã duyệt**.

**US-3.2.** Với vai trò quản trị viên, tôi muốn lưu nháp, xem trước đúng như khách thấy, rồi mới xuất bản.

**US-3.3.** Với vai trò quản trị viên, tôi muốn thêm hiện vật mới vào một chủ đề, hoặc ẩn một hiện vật. Không xoá hẳn, để giữ liên kết của hành trình và bằng chứng.

**US-3.4.** Với vai trò quản trị viên, tôi muốn xem lịch sử phiên bản của hiện vật và khôi phục một phiên bản cũ.

**US-3.5.** Với vai trò quản trị viên, sau khi sửa trích dẫn, tôi muốn thấy hiện vật có **bao nhiêu đoạn bằng chứng** (anchor) để biết chatbot có trả lời được câu "hiện vật này" hay không.

**Chọn cách lưu.** Đây là **điểm cần quyết D2**.

- **Phương án A (đề xuất): lớp chỉnh sửa trong Mongo.**
  - Bản gốc `zones.json` giữ nguyên trong Git. Mongo `content_revisions` lưu các phiên bản: nháp, xuất bản, ẩn.
  - Lúc nạp, backend trộn bản xuất bản mới nhất đè lên `zones.json`. Việc trộn diễn ra ở `api/story.py` và `ContextManager`.
  - Có nút "Xuất ra zones.json" để người dùng tự commit khi muốn.
  - Ưu điểm: `git pull` không ghi đè nội dung admin sửa, và hoàn tác dễ.
  - Nhược điểm: người tải repo về không có các sửa đổi nếu chưa xuất.
- **Phương án B: ghi thẳng `zones.json`.**
  - Mỗi lần xuất bản sao lưu bản cũ vào `knowledge_base/.revisions/`.
  - Đơn giản, nhưng thay đổi lẫn vào Git, và nhiều người sửa cùng lúc thì dễ xung đột.

**Ràng buộc chung:**
- Văn bản hiển thị không phải bằng chứng cho chatbot. Bằng chứng là các trích dẫn. Trích dẫn chỉ chọn được từ nguồn đã duyệt, kèm URL hoặc trang in.
- Sau khi xuất bản: `ContextManager` nạp lại phạm vi, xoá bộ nhớ đệm câu trả lời của chatbot, và đánh dấu âm thanh thuyết minh cũ cần tạo lại. Có nút "Tạo lại âm thanh" cho hiện vật đó.
- Mã khu cố định (`bridge`, `flag`, `museum`, `monument`, `union`). Không cho thêm hoặc xoá khu.

| Method | Đường dẫn | Ghi chú |
|---|---|---|
| GET | `/api/admin/content/items?zone=&topic=` | Kèm số anchor, trạng thái nháp/xuất bản |
| GET | `/api/admin/content/items/{zone}/{topic?}/{item}` | Bản xuất bản, bản nháp, danh sách phiên bản |
| PUT | `/api/admin/content/items/{…}/draft` | Kiểm: đủ 3 ngôn ngữ hoặc đánh dấu ngôn ngữ thiếu; trích dẫn tồn tại và đã duyệt; ảnh tồn tại |
| POST | `/api/admin/content/items/{…}/publish` | 409 nếu bản nháp đã cũ hơn bản đang xuất bản (hai người sửa cùng lúc) |
| POST | `/api/admin/content/items/{…}/restore` | `{revision_id}` |
| POST | `/api/admin/content/items` | Thêm hiện vật mới (`id` theo dạng `[a-z0-9-]`, không trùng) |
| POST | `/api/admin/content/items/{…}/hide` | Ẩn hoặc hiện lại |
| GET | `/api/admin/content/items/{…}/evidence-preview` | Số anchor và danh sách đoạn nếu xuất bản bản nháp hiện tại |

**Nghiệm thu:**
- Sửa lời thuyết minh xong, khách tải lại trang thấy nội dung mới.
- Sửa trích dẫn xong, số anchor đổi đúng như phần xem trước.
- Khôi phục phiên bản cũ thì mọi thứ trở lại như trước.
- Bộ đo cổng ngoại tuyến không xấu đi.

### Giai đoạn 4: Vé, đơn và lượt tham quan

**US-4.1.** Với vai trò quản trị viên, tôi muốn huỷ đơn **đã thanh toán**, kèm lý do và hoàn tiền mô phỏng. Lượt web chưa dùng của đơn đó bị thu hồi.

**US-4.2.** Với vai trò quản trị viên, tôi muốn đổi ngày tham quan của đơn chưa sử dụng, hoặc cấp lại QR (token cũ mất hiệu lực).

**US-4.3.** Với vai trò quản trị viên, tôi muốn hoàn tác một lần soát nhầm, đưa vé từ `used` về `paid`, kèm lý do. Chỉ làm được trong ngày.

**US-4.4.** Với vai trò quản trị viên, tôi muốn cộng thêm thời gian cho một lượt đang chạy, hoặc trả lại một lượt đã bị kết thúc nhầm.

**US-4.5.** Với vai trò quản trị viên, tôi muốn đặt sức chứa tối đa mỗi ngày. Khi hết chỗ, khách không đặt thêm được.

**US-4.6.** Với vai trò quản trị viên, tôi muốn xuất sổ đơn hoặc danh sách vào cửa theo ngày ra CSV. File không chứa token QR.

| Method | Đường dẫn | Ghi chú |
|---|---|---|
| POST | `/api/admin/orders/{id}/refund` | `{reason}`. Cập nhật nguyên tử `paid → cancelled` (thêm sự kiện `refunded_demo`), thu hồi credit chưa dùng trong `visit_wallets` |
| POST | `/api/admin/orders/{id}/reschedule` | `{visit_date}`; chỉ cho đơn `paid`, ngày không ở quá khứ, còn sức chứa |
| POST | `/api/admin/orders/{id}/reissue-qr` | Sinh token mới; token cũ không còn soát được |
| POST | `/api/admin/orders/{id}/undo-admission` | `{reason}`; `used → paid` có điều kiện; chỉ trong ngày theo Asia/Ho_Chi_Minh |
| POST | `/api/admin/visits/{account_id}/extend` | `{seconds ≤ 600}` |
| POST | `/api/admin/visits/{account_id}/restore` | Trả một credit nếu lượt bị admin kết thúc trong vòng 10 phút |
| PATCH | `/api/admin/settings` | Thêm `daily_capacity` (rỗng = không giới hạn) |
| GET | `/api/admin/orders.csv`, `/api/tickets/day.csv` | `text/csv; charset=utf-8` có BOM để Excel đọc đúng tiếng Việt |

Mọi chuyển trạng thái là UPDATE có điều kiện nguyên tử, giống check-in hiện nay, và đều được ghi vào nhật ký.

### Giai đoạn 5: Màn soát vé gọn cho điện thoại

**US-5.1.** Với vai trò quản trị viên đứng ở cổng, tôi muốn mở một màn quét QR gọn cho điện thoại: nút lớn, kết quả màu xanh/đỏ, kèm âm báo.

**US-5.2.** Với vai trò quản trị viên đứng ở cổng, tôi muốn thấy số khách đã vào và số khách còn đợi trong ngày, theo từng loại vé.

**Chức năng:**
- Route `/gate` dùng lại `QrCamera.tsx`, `/api/tickets/check` và `/api/tickets/day`. Quyền giữ là admin, không cần API mới.
- Không có chế độ ngoại tuyến. Lý do: soát vé ngoại tuyến cần đồng bộ lại và có nguy cơ một vé vào hai lần. Ghi rõ là ngoài phạm vi.

**Nghiệm thu:** dùng được ở chiều rộng 360 px. Visitor mở `/gate` thì thấy thông báo không có quyền.

### Giai đoạn 6: Thống kê, chatbot và cảnh báo vận hành

**US-6.1.** Với vai trò quản trị viên, tôi muốn xem biểu đồ đơn, khách và vào cửa theo ngày, trong khoảng ngày tự chọn.

**US-6.2.** Với vai trò quản trị viên, tôi muốn xem thống kê chatbot:
- số câu hỏi;
- tỉ lệ từ chối;
- tỉ lệ 👍/👎;
- phân bố theo ngôn ngữ và khu;
- các câu bị từ chối nhiều nhất, để biết cần bổ sung tư liệu gì.

**US-6.3.** Với vai trò quản trị viên, tôi muốn xử lý câu bị 👎:
- xem câu hỏi, câu trả lời và các nguồn đã dùng;
- đánh dấu "đã xử lý", ghi chú cách xử lý: thêm nguồn, sửa hiện vật, hoặc "đúng, khách hiểu nhầm".

**US-6.4.** Với vai trò quản trị viên, tôi muốn thấy cảnh báo vận hành:
- Groq còn bao nhiêu token hoặc đang bị khoá đến lúc nào;
- số câu đã chuyển sang Ollama dự phòng hôm nay;
- chỉ mục lệch với kho;
- MongoDB mất kết nối.

| Method | Đường dẫn | Ghi chú |
|---|---|---|
| GET | `/api/admin/stats/daily?from=&to=` | Tối đa 92 ngày; tổng hợp từ Mongo `tickets` |
| GET | `/api/admin/stats/chat?from=&to=` | Lấy từ runtime `chat_messages` và `chat_feedback`. Không trả nội dung câu hỏi theo từng khách, chỉ trả số đếm và các câu hỏi lặp lại ≥ 3 lần |
| PATCH | `/api/admin/feedback/{id}` | `{resolved: bool, note}`; cột mới nullable |
| GET | `/api/admin/health` | `{groq: {remaining_tokens, locked_until}, fallback_today, index: {sqlite, chroma, in_sync}, mongo}`; không lộ khoá API |

**Ghi chú:**
- Cần một bộ đếm nhỏ trong `LLMService`: số lần 429 và số lần dùng dự phòng. Bộ đếm này chỉ ghi nhận, không đổi hành vi trả lời.
- Biểu đồ dùng SVG tự vẽ hoặc thư viện nhỏ. **Điểm cần quyết D3:** thêm thư viện thì phải hỏi trước, theo quy tắc của `frontend-react`.

## 5. Kế hoạch triển khai và kiểm thử

| Giai đoạn | Agent | Ước lượng | Phụ thuộc |
|---|---|---|---|
| 1. Vai trò, tài khoản, nhật ký | backend-api → frontend-react | 1–1,5 buổi | — |
| 2. Kho tư liệu trên web | rag-chatbot → frontend-react | 2–3 buổi | 1 (nhật ký, người duyệt lấy từ tài khoản admin) |
| 3. Hiện vật | rag-chatbot → frontend-react | 2 buổi | 1, 2 (trích dẫn chọn từ nguồn đã duyệt) |
| 4. Vé, đơn, lượt | backend-api → frontend-react | 1,5 buổi | 1 |
| 5. Màn soát vé | frontend-react (+ backend-api đổi quyền) | 0,5 buổi | 1 |
| 6. Thống kê, cảnh báo | backend-api + rag-chatbot → frontend-react | 1,5 buổi | 1 |

"Buổi" ở đây là một phiên làm việc như các phiên vừa rồi. Tổng khoảng 9–10 buổi. Thứ tự đề xuất là 1 → 2 → 3 → 5 → 4 → 6. Lý do: giai đoạn 2 và 3 trả lời thẳng user story E07 còn thiếu, và bỏ được phần việc làm tay nhiều nhất.

**Mỗi giai đoạn kết thúc bằng:**
1. Toàn bộ test backend `pytest -q` và frontend `npx vitest run` đạt.
2. `npm run build` đạt (đây cũng là bước kiểm kiểu TypeScript).
3. Kiểm tay trên `./run.sh run-online` ở 360 px, 390 px và desktop.
4. Riêng giai đoạn 2 và 3: chạy bộ đo cổng ngoại tuyến và bộ Q200 (chế độ `gate`, không tốn quota Groq). Kết quả không được xấu hơn mốc 06/12 (37/43; 168/185).
5. Ghi vào `docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md` (phần chatbot) và báo cáo ngắn cho phần admin.
6. Không commit hay push. Người dùng tự commit.

## 6. Rủi ro và cách giảm

| Rủi ro | Cách giảm |
|---|---|
| Cập nhật nóng làm hỏng chỉ mục khi đang có khách hỏi | Dựng bản mới bên cạnh rồi đổi con trỏ một lần; lỗi thì giữ bản cũ; đặt sau cờ; có backup SQLite trước mỗi thao tác ghi |
| Duyệt nhầm nguồn kém chất lượng | Ghi chú bắt buộc; cảnh báo trùng, OCR, thiếu khu; hoàn tác bằng rollback; nhật ký ghi người duyệt |
| Hai người sửa cùng một hiện vật | Kiểm phiên bản khi xuất bản (409), có lịch sử phiên bản |
| Sửa trích dẫn làm hiện vật mất bằng chứng | Xem trước số anchor; cảnh báo khi về 0 |
| Tải tệp độc hại | Chỉ nhận `.md`, `.txt`, `.json` ≤ 2 MB; không chạy nội dung tệp; parse bằng `plan()` sẵn có |
| Lộ dữ liệu khách trong thống kê | Chỉ trả số đếm và câu hỏi lặp lại; không trả email trong thống kê chatbot |
| Phân quyền sai, hoặc vượt 2 admin | Test visitor/admin trên từng API mới (403/200); test giới hạn 2 admin, gồm cả hai request đồng thời |

## 7. Ngoài phạm vi

- Cổng thanh toán thật, hoá đơn điện tử.
- Xác thực hai lớp.
- Soát vé ngoại tuyến.
- Thêm hoặc xoá khu trên bản đồ.
- Sửa ảnh hay video gốc.
- Tự động tìm và duyệt nguồn: tìm nguồn vẫn do agent `tai-lieu-kiem-chung` làm và người dùng duyệt.
- Cập nhật bản phát hành `data/published/museum-guide.db`: chỉ làm khi người dùng yêu cầu.

## 8. Điểm cần người dùng quyết

| Mã | Câu hỏi | Đề xuất |
|---|---|---|
| D1 | ~~Thêm vai trò mới~~. **Đã quyết:** chỉ `admin` (tối đa 2) và `visitor` | — |
| D2 | Lưu chỉnh sửa hiện vật trong Mongo, có nút xuất ra `zones.json` (A), hay ghi thẳng `zones.json` (B)? | A |
| D3 | Biểu đồ thống kê tự vẽ SVG, hay thêm một thư viện biểu đồ? | Tự vẽ SVG, không thêm thư viện |
| D4 | Bật cập nhật chỉ mục nóng (`ADMIN_KB_HOT_RELOAD=true`) mặc định trên máy này? | Bật sau khi giai đoạn 2 qua nghiệm thu |
| D5 | Thực hiện tất cả 6 giai đoạn hay chỉ một phần? Theo thứ tự nào? | Cả 6, theo thứ tự 1 → 2 → 3 → 5 → 4 → 6, dừng sau mỗi giai đoạn để người dùng kiểm |
