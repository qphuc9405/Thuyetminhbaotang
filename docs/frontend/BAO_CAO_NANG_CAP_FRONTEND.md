# Báo cáo nâng cấp frontend: trợ lý ảo và thuyết minh thông minh đa ngôn ngữ

Ngày 28/11/2026. Làm theo `docs/prompt/PROMPT_CLAUDE_CODE_FRONTEND.md`, nội dung lấy từ `docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md`.
Không thêm thư viện npm nào. Không sửa phần kiểm chứng RAG trong `rag_service.py`. Chưa commit.

## 1. Trạng thái từng mục

| Mục | Trạng thái | File đã sửa |
|---|---|---|
| P0.1 Trợ lý nổi trên mọi trang | Xong | `Assistant.tsx` (mới), `App.tsx`, `ChatDock.tsx`, `Zones.tsx`, `Museum.tsx`, `Guide.tsx`, `common.tsx`, `hall.css` |
| P0.2 Gợi ý theo ngữ cảnh, câu hỏi tiếp theo, câu xã giao | Xong. `questions_by_topic` chỉ giữ 3/12 câu (xem mục 6) | `suggestedQuestions.ts`, `ChatDock.tsx`, `App.tsx`, `Museum.tsx`, `Zones.tsx`, `i18n.tsx` |
| P0.3 Ẩn mã nội bộ, nguồn dễ đọc | Xong | `mg.ts`, `common.tsx`, `ChatDock.tsx`, `App.tsx`, `Zones.tsx` |
| P0.4 Nội dung tổng quan 5 khu vực | Xong. Văn bản được sinh tự động từ file nội dung, không dịch lại | `i18n.tsx`, `data.ts`, `guides.ts`, `App.tsx`, `style.css` |
| P0.5 Header gọn trên mobile | Xong. Header cao 44px ở 390×664 (trước: 231px) | `common.tsx`, `VisitToolbar.tsx`, `toolbar.css` |
| P1.1 Chọn ngôn ngữ lần đầu, nhãn ghim | Xong | `App.tsx`, `MapCamera.tsx`, `i18n.tsx`, `style.css` |
| P1.2 Micro dùng được hoặc ẩn, tự đọc câu trả lời | Xong | `App.tsx`, `ChatDock.tsx`, `hall.css`, `i18n.tsx` |
| P1.3 Lộ trình và "Điểm tiếp theo" | Xong | `data.ts`, `common.tsx`, `Zones.tsx`, `Museum.tsx`, `App.tsx`, `MapCamera.tsx`, `style.css` |
| P1.4 Mã QR từng điểm và hiện vật | Xong | Backend: `api/place_qr.py` (mới), `main.py`. Frontend: `AdminPanel.tsx`, `App.tsx`, `Narration.tsx`, `visit-portal.css` |
| P2.1 Câu cảnh báo khi mở chat lần đầu | Xong (`tm-chat-note`) | `ChatDock.tsx`, `i18n.tsx`, `hall.css` |
| P2.2 Thông báo lỗi thân thiện + "Thử lại" | Xong. Chỉ đổi cách hiển thị, dữ liệu nguồn giữ nguyên | `App.tsx`, `ChatDock.tsx`, `i18n.tsx` |
| P2.3 Nút 👍/👎 | Xong. Bảng `chat_feedback` (mọi cột nullable trừ khoá chính), `check_write`, AdminPanel hiện 20 câu 👎 gần nhất | Backend: `api/feedback.py` (mới), `visitor_models.py`, `main.py`. Frontend: `ChatDock.tsx`, `App.tsx`, `AdminPanel.tsx` |
| P2.4 Cỡ chữ A−/A+ trong menu ⋯ | Xong (`--font-scale`, `tm-font-scale`, 4 bậc 90–130%) | `fontScale.ts` (mới), `VisitToolbar.tsx`, `main.tsx`, `style.css`, `toolbar.css` |
| P2.5 PWA | Xong. Service worker chỉ đăng ký ở bản build, không cache `/mg/api/*` | `public/manifest.webmanifest`, `public/sw.js`, `public/icons/*` (từ ảnh hướng dẫn viên có sẵn), `index.html`, `main.tsx`, `vite-env.d.ts` |

### Thêm ngoài danh sách (phát hiện khi kiểm tra)

- **Nhãn `[S2][S3]` trong thân câu trả lời** nay hiện thành số mũ ¹˒², khớp số thứ tự trong danh sách nguồn (`inlineCites` trong `mg.ts`). Ở chế độ `?debug=1` vẫn hiện nhãn gốc.
- **`?debug=1`** hiện lại `source_id`, nhãn S và `image_id` cho nhóm phát triển.
- **Nội dung QR có thêm `?from=qr`** (ví dụ `https://…/?from=qr#museum/topic-2/choi-loa`) để app biết khách vào từ mã QR, tự mở trợ lý và hiện nút "Nghe thuyết minh". Trong trường hợp này app không tự phát thuyết minh cho tới khi khách bấm nút.
- **Hai lỗi đã sửa trong mục "In mã QR" (P1.4):**
  - Danh sách hiện vật bị huỷ tải do một vòng lặp effect.
  - Bản in bị cắt trong khung hộp thoại. Nay in đủ 24 mã trên 3 trang A4.

## 2. Test cũ đã sửa vì cố ý đổi hành vi

| Test (`frontend/src/__tests__/app.test.tsx`) | Lý do |
|---|---|
| "gửi ID hiện vật và bỏ phản hồi cũ…" | P0.1: ô chat không còn ở cuối trang, phải mở nút trợ lý trước khi hỏi |
| "phòng chính có 4 chủ đề…" | P0.1: đổi từ kiểm tra ô nhập sang kiểm tra nút "Hỏi trợ lý" |
| "đổi sang tiếng Trung…" | P0.1: mở trợ lý trước khi kiểm tra placeholder; thêm kiểm tra chip ngữ cảnh |
| "chat trả lời có ảnh…" | P0.1: bỏ khẳng định "không có nút trợ lý / không có gợi ý" (đề bài yêu cầu bỏ) |
| "khu Cầu có người hướng dẫn…" | P0.1: giống trên, bằng tiếng Anh |
| Test i18n | P0.2: `ZONE_TEXT[].questions` chuyển sang `suggestedQuestions.ts`, nay kiểm tra đủ 3 ngôn ngữ ở đó |
| Toàn file: thêm `beforeEach` đặt `tm-lang` | P1.1: dialog chọn ngôn ngữ lần đầu sẽ chặn các test cũ (đúng như đề bài hướng dẫn) |
| "Ẩn mã nội bộ (P0.3)" | P2.2: chế độ `extractive_fallback` hiện câu thân thiện thay cho thông báo của backend |
| "Header gọn trên điện thoại (P0.5)" | P2.4: menu ⋯ có thêm A−/A+ ở đầu |
| "Lộ trình… (P1.3)" | P2.4: huy hiệu "Đã tham quan" tách thành chữ đầy đủ và dạng rút gọn cho mobile |
| "AdminPanel liệt kê QR…" | Không đổi hành vi. Fetch giả lập giờ xử lý việc huỷ request giống trình duyệt, để bắt lỗi đã sửa ở trên |

Test mới:
- Frontend: từ 18 lên 56 test, gồm thêm `mg.test.ts` và `pwa.test.ts`.
- Backend: `test_place_qr.py` (2 test) và `test_chat_feedback.py` (3 test).

## 3. Kết quả 4 lệnh kiểm tra (mục 4)

| Lệnh | Dòng tổng kết |
|---|---|
| `cd frontend && npm run build` | `✓ built in 1.42s` (không có lỗi TypeScript) |
| `cd frontend && npx vitest run` | `Test Files  4 passed (4)` · `Tests  56 passed (56)` |
| `cd museum-guide/backend && ../../.venv/bin/python -m pytest -q` | `170 passed, 1 warning` (các test `integration` vẫn skip) |
| `grep -rn "SRC0\|dòng \|Chưa xác định" frontend/src --include=*.tsx` | Chỉ còn chú thích code, hằng số nhận dạng loại nguồn (không hiển thị) và từ thường trong nội dung ("dòng lịch sử", "năm dòng chữ", "dòng sông"). Không còn mã hiển thị cho khách |

**Kiểm tra trực quan (4.4).** Máy không có Playwright, nên tôi dùng Chrome headless sẵn có qua DevTools Protocol, không cài thêm gì. Ảnh lưu trong `docs/frontend/screenshots-ui/`, kích thước 390×664 và 1440×900:
- trang chủ
- popup địa điểm (en)
- `#bridge` với chat đang mở (có câu trả lời thật từ Ollama)
- `#museum/topic-3`
- dialog chọn ngôn ngữ
- trang QR trong admin

Đối chiếu tiêu chí "Đạt khi":
- Nút trợ lý nằm trong màn hình đầu ở cả 5 khu, ở cả hai kích thước.
- Header trang khu vực cao 44px ở 390px.
- Popup có đoạn tổng quan ở cả 3 ngôn ngữ.

**Kiểm tra thêm:**
- Vé và admin chạy đầu-cuối trên DB tạm: 66/66 mục API và 22/22 mục giao diện đạt, gồm vé dùng một lần, chỉ vào cửa đúng ngày đã đặt, và 8 lần quét đồng thời chỉ 1 lần thành công.
- Service worker thử trên `vite preview`:
  - Trang được SW kiểm soát.
  - Cache không chứa `/mg/api/*`.
  - Mất mạng, tải lại vẫn mở được app.

## 4. Ảnh trước và sau

"Trước" là commit `3068761`, "sau" là bản hiện tại. Cả hai chạy trên cùng một backend.

**1. Ô chat ở cuối trang** (trang dài 1795px, ô chat không có trong màn hình đầu) → **nút trợ lý nổi trong màn hình đầu**

| Trước | Sau |
|---|---|
| ![](screenshots-ui/truoc-sau/1-chat-cuoi-trang-TRUOC-390x664.png) | ![](screenshots-ui/truoc-sau/1-chat-cuoi-trang-SAU-390x664.png) |

Toàn trang trước khi sửa: `screenshots-ui/truoc-sau/1-chat-cuoi-trang-TRUOC-390-ca-trang.png`.

**2. Mã nguồn nội bộ** (`SRC004 · dòng 18`, `Chưa xác định`) → **tên nguồn dễ đọc** ("Sách “Đôi bờ giới tuyến” tr.185, 186")

| Trước | Sau |
|---|---|
| ![](screenshots-ui/truoc-sau/2-ma-noi-bo-TRUOC-1440x900.png) | ![](screenshots-ui/truoc-sau/2-ma-noi-bo-SAU-1440x900.png) |

**3. Header mobile** cao 231px, gần 1/3 màn hình → **một dòng cao 44px**

| Trước | Sau |
|---|---|
| ![](screenshots-ui/truoc-sau/3-header-mobile-TRUOC-390x664.png) | ![](screenshots-ui/truoc-sau/3-header-mobile-SAU-390x664.png) |

## 5. Lưu ý khi chạy

- **Khởi động lại backend.** `museum-guide/backend` có 2 router mới (`/api/qr/place`, `/api/chat/feedback`, `/api/admin/feedback`) và bảng `chat_feedback`. Bảng được tạo tự động bằng `create_all`; mọi cột nullable nên DB runtime cũ vẫn dùng được.
- **Audio giới thiệu tiếng Việt chưa khớp chữ.** File `/audio/home-introduction.mp3` vẫn đọc theo văn bản cũ, trong khi chữ trên màn hình đã là `home.description` mới. Cần thu lại.
- **Cỡ chữ** dùng thuộc tính CSS `zoom` trên các khối chữ. Firefox trước bản 126 bỏ qua thuộc tính này.

## 6. Đề xuất tiếp theo

- **Stream câu trả lời từ Ollama** (ngoài phạm vi lần này): hiện chữ dần, giảm cảm giác chờ 10–20 giây.
- **Nhận dạng giọng nói Whisper ở backend** (ngoài phạm vi): để micro chạy offline trên mọi trình duyệt, không phụ thuộc dịch vụ của trình duyệt.
- **Bổ sung tư liệu cho `questions_by_topic`.** Theo constraint, tôi đã gửi 36 câu (12 câu × 3 ngôn ngữ) tới `/api/chat` và chỉ giữ câu trả lời đúng trọng tâm ở cả 3 ngôn ngữ, tức 3/12 câu. Chủ đề 3 và 4 hiện dùng gợi ý chung của Nhà trưng bày; lý do bỏ từng câu ghi trong `suggestedQuestions.ts`. Cần bổ sung tư liệu hoặc cải thiện truy xuất, rồi kiểm lại.
- **Kiểm tra lại gợi ý theo khu vực bằng bộ eval.** Câu "Vì sao cầu Hiền Lương có hai màu?" có lần được trả lời đầy đủ, có lần báo "chưa đủ căn cứ". Nên đưa các câu gợi ý của 5 khu vực vào `eval_five_zones.py`.
- **Đưa kịch bản kiểm tra vé đầu-cuối thành test pytest chính thức.**
- **Thu lại audio giới thiệu tiếng Việt** theo văn bản mới.
- **Trên mobile, đưa thẻ "Điểm tiếp theo" xuống dưới danh sách câu chuyện** ở trang Cầu và Kỳ đài; hiện thẻ nằm ở cuối phần đọc chính.
