# Nhiệm vụ cho Claude Code: Nâng cấp frontend thành "trợ lý ảo và thuyết minh thông minh đa ngôn ngữ"

> Cách dùng: đặt file này và `docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md` vào thư mục `docs/` của repo, rồi bảo Claude Code: **"Đọc docs/prompt/PROMPT_CLAUDE_CODE_FRONTEND.md và thực hiện toàn bộ."**

---

## 0. Bối cảnh và mục tiêu

Repo này là ứng dụng thuyết minh offline cho Khu di tích Đôi bờ Hiền Lương – Bến Hải. Đọc `CLAUDE.md` trước tiên và tuân thủ toàn bộ quy định trong đó. Ứng dụng đang chạy gồm `frontend/` (React + Vite + TS) và `museum-guide/backend/` (FastAPI). **Không sửa** `backend/` và `museum-guide/frontend/` ở cấp gốc, vì đó là mã cũ.

Đề bài của giảng viên: **"Phần mềm trợ lý ảo và thuyết minh thông minh đa ngôn ngữ cho bảo tàng"**. Đánh giá giao diện ngày 28/11/2026 (commit `160837c`) phát hiện các vấn đề sau:

1. Ở 5 trang khu vực, ô chat nằm cuối trang. Trên điện thoại phải cuộn khoảng 2,6 màn hình, trên desktop 1440×900 cũng nằm dưới mép màn hình.
2. `suggestedQuestions.ts` đã có câu hỏi cho 5 khu vực nhưng không nơi nào dùng. Trang chủ chỉ hiện gợi ý khi `lang === 'vi'`.
3. Khách nhìn thấy mã nội bộ: `SRC004 · dòng 18`, `Chưa xác định`, `[S1] … – dòng 20–25`, `image_id` trong lightbox.
4. Khi chọn en/zh, popup địa điểm chỉ hiện câu ngắn. `data.ts` còn sót ghi chú nội bộ ("Dữ liệu hiện tại chỉ dùng cho bản demo…"), và Nhà liên hợp gần như trống.
5. Nút micro chỉ chạy khi trình duyệt hỗ trợ `processLocally`. Trên Safari và Firefox, bấm vào là báo lỗi.
6. Ghim bản đồ không có tên. Chưa có màn chọn ngôn ngữ. Header trang khu vực chiếm khoảng 1/3 màn hình điện thoại.
7. Lịch sử chat bị xoá mỗi khi chuyển khu vực hoặc hiện vật.

**Mục tiêu:** làm xong các mục P0 và P1 dưới đây, mỗi mục kiểm tra xong mới sang mục sau, và giữ toàn bộ test xanh.

## 1. Quy tắc bắt buộc

- **Không commit, không push, không pull** (theo `CLAUDE.md`). Người dùng tự commit. Làm việc trên nhánh hiện tại, không tạo nhánh mới trừ khi được yêu cầu.
- **Không làm yếu kiểm chứng RAG** trong `museum-guide/backend/app/services/rag_service.py`. Phần hiển thị nguồn chỉ đổi cách *trình bày* ở frontend, không đổi dữ liệu hay nhãn mà backend kiểm tra.
- Mọi chuỗi giao diện mới phải có đủ **vi / en / zh** trong `frontend/src/i18n.tsx` (dùng `tr()` / `useT()`). Không được hardcode tiếng Việt trong component, trừ `AdminPanel.tsx`.
- Nội dung lịch sử chỉ lấy từ `docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md` hoặc kho tư liệu sẵn có. **Không tự bịa năm, số liệu hay tên người.** Khi dịch sang en/zh, giữ nguyên số liệu và tên riêng.
- Cột mới trong runtime DB (nếu có) phải `nullable`.
- Mọi request thay đổi dữ liệu phải gửi header `X-Museum-Action: 1`. Ở frontend, dùng helper sẵn có.
- Giữ khả năng tiếp cận: nút tối thiểu 44px, có `aria-label` 3 ngôn ngữ, focus trap trong dialog (dùng lại `VisitDialog` / `Modal` trong `common.tsx`), giữ hỗ trợ `prefers-reduced-motion`.
- Không thêm thư viện npm, trừ khi thật cần thiết. Nếu thêm thì ghi lý do vào báo cáo cuối.

## 2. Cách làm để nhanh mà vẫn chắc

1. Đọc trước: `CLAUDE.md`, `frontend/src/{App,ChatDock,Zones,Museum,MapCamera,VisitToolbar,common,mg,i18n,data,suggestedQuestions}.ts(x)` và `frontend/src/__tests__/app.test.tsx`.
2. Cài đặt nếu chưa có: `cd frontend && npm install`.
3. Làm lần lượt từng mục ở phần 3, **theo đúng thứ tự**. Sau mỗi mục:
   - chạy `npx vitest run src/__tests__/app.test.tsx` (chỉ file test liên quan);
   - nếu test hỏng **vì cố ý đổi hành vi** (ví dụ test khẳng định *không có* nút trợ lý hay gợi ý), thì sửa test cho khớp hành vi mới và ghi chú lại. Nếu hỏng vì lỗi thật thì sửa code;
   - nếu có test fail, chỉ chạy lại test đã fail trong lúc sửa.
4. Chỉ chạy toàn bộ `npm run build` (đồng thời là typecheck) và `npx vitest run` **ở cuối**, hoặc khi đã sửa nhiều file dùng chung.
5. Nếu có sửa backend, chạy riêng test liên quan: `cd museum-guide/backend && ../../.venv/bin/python -m pytest tests/<file> -q`.
6. Viết test mới cho mỗi tính năng (mock `fetch` như các test hiện có), ngắn gọn, mỗi tính năng 1–2 test.

## 3. Danh sách công việc

### P0.1. Trợ lý nổi trên mọi trang
**File:** `App.tsx`, `ChatDock.tsx`, `Zones.tsx`, `Museum.tsx`, `common.tsx`, CSS (`zones.css`, `hall.css`, `style.css`, `responsive.css`).
- Tạo component `AssistantLauncher`: một nút tròn nổi ở góc phải dưới (có `safe-area-inset`), icon chat kèm nhãn ngắn `t('askAssistant')` (vi "Hỏi trợ lý", en "Ask the guide", zh "问讲解员"). Có trên **trang chủ và mọi trang khu vực**. Trang chủ giữ nút "Trợ lý AI" ở thanh dưới, nhưng cả hai phải mở **cùng một** khung chat.
- Bấm nút sẽ mở khung chat: bottom sheet trên mobile (≤ 900px, cao khoảng 85vh), ngăn kéo bên phải trên desktop (rộng khoảng 420px). Dùng lại `ChatDock` và các lớp CSS của `.home-chat`. Đóng được bằng Esc hoặc nút X, đóng xong focus quay về nút mở.
- **Bỏ ô chat nằm cuối trang** ở `StoryZoneView`, `PlaceView`, `RoomView` và `TopicView`. Thay vào đó, mỗi trang truyền `context` và placeholder lên launcher. Gợi ý cách làm: `renderChat` đổi thành một hàm đăng ký ngữ cảnh chat hiện tại (`setChatContext({ placeholder, context, suggestions })`), còn App render một launcher duy nhất.
- Phần đầu khung chat có **chip ngữ cảnh**: "Đang hỏi về: {tên khu vực} › {tên hiện vật/câu chuyện}" (3 ngôn ngữ). Tên lấy từ `ZONE_TEXT` và tiêu đề hiện vật đang xem.
- **Nhân vật hướng dẫn** (`NarratorGuide` trong `Guide.tsx`): bấm vào nhân vật cũng mở chat. Thêm `aria-label` "Hỏi {tên nhân vật}".
- **Giữ lịch sử chat** khi đổi khu vực hoặc hiện vật: không gọi `resetChat()` trong `changeChatScope`, mà chèn một tin hệ thống dạng phân cách ("— Bạn đã chuyển sang: X —"). `session_id` vẫn đổi theo scope để backend không trộn ngữ cảnh. Audio đang phát vẫn phải dừng khi rời khu vực, như hiện nay. Nút xoá chat vẫn xoá hết.
- Có badge chấm nhỏ trên launcher khi có câu trả lời mới mà khung chat đang đóng.

**Đạt khi:** ở mọi khu vực, trên viewport 390×664 và 1440×900, nút trợ lý nằm trong màn hình đầu tiên mà không cần cuộn. Hỏi một câu ở Cầu, chuyển sang Kỳ đài vẫn thấy câu cũ kèm dòng phân cách. Test cũ `expect(screen.queryByRole('button', { name: 'Trợ lý bảo tàng' })).toBeNull()` phải được cập nhật theo hành vi mới.

### P0.2. Gợi ý câu hỏi theo ngữ cảnh, đủ 3 ngôn ngữ, có câu hỏi tiếp theo
**File:** `suggestedQuestions.ts`, `ChatDock.tsx`, `App.tsx`, `Museum.tsx`.
- Đổi kiểu dữ liệu thành `Record<ZoneId | 'home', Record<Lang, string[]>>`. Lấy nguyên văn mục `questions` (đã có đủ vi/en/zh) của từng khu vực trong `docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md`. Gộp hoặc thay `ZONE_TEXT[...].questions` trong `i18n.tsx` để không bị trùng lặp.
- Nhà trưng bày: thêm gợi ý theo `topic_id` bằng mục `questions_by_topic` trong cùng file (4 chủ đề × 3 câu × 3 ngôn ngữ), và tuân thủ `constraints` của mục đó.
- Bỏ điều kiện `lang === 'vi'` ở trang chủ.
- **Câu hỏi tiếp theo:** sau mỗi câu trả lời thành công (không lỗi, không `insufficient`), hiện 2 câu gợi ý tiếp theo, chọn từ danh sách của ngữ cảnh hiện tại và **loại những câu đã hỏi**.
- Xử lý **câu xã giao** ở frontend, không gọi backend: "xin chào / hello / 你好 / bạn là ai / who are you / cảm ơn…" sẽ được trả lời bằng một câu giới thiệu trợ lý (3 ngôn ngữ) kèm 3 gợi ý. Dùng regex đơn giản và giữ danh sách ngắn.

**Đạt khi:** ở mỗi khu vực và cả 3 ngôn ngữ đều có gợi ý. Có test: chọn zh ở `#bridge` thì thấy nhóm gợi ý bằng tiếng Trung.

### P0.3. Ẩn mã nội bộ, hiện nguồn dễ đọc
**File:** `mg.ts` (`citeLabel`, `chatSourceLabel`), `common.tsx` (`Sources`, `toLb`), `ChatDock.tsx`, `Zones.tsx`.
- `citeLabel`: không bao giờ hiện `source_id`. Thứ tự ưu tiên: sách có trang thì hiện "Sách 'Đôi bờ giới tuyến' tr.185"; bài báo thì hiện tên ngắn của cơ quan đăng (lấy phần trong ngoặc cuối của `source_title`, ví dụ "Báo Nhân Dân"), kèm năm nếu có; còn lại hiện `source_title` rút gọn khoảng 60 ký tự. **Bỏ** "dòng N". Thay "Chưa xác định" bằng chuỗi rỗng.
- Gộp các trích dẫn trùng nguồn: "Sách 'Đôi bờ giới tuyến' tr.185, 186".
- `chatSourceLabel`: hiện dạng `¹ Tên nguồn – tr.X`, không có `[S1]` và không có "dòng". **Vẫn giữ** `source.label` trong dữ liệu (dùng làm key và cho tooltip ở chế độ debug).
- Đoạn trích ở chế độ `extractive_fallback`: bỏ tiền tố `[S1] ` và các cụm `[Chú thích ảnh trong bài: …]` ở đầu đoạn.
- Lightbox (`toLb` và `openImages` trong `ChatDock`): `meta` chỉ hiện `time_period`, không hiện `image_id`.
- Chế độ debug: nếu URL có `?debug=1` thì hiện thêm mã gốc (`source_id`, nhãn S, `image_id`) để nhóm phát triển kiểm tra.

**Đạt khi:** `grep` trên DOM của trang Cầu và các câu trả lời chat không còn `SRC0`, `dòng `, `Chưa xác định`. Có unit test cho `citeLabel` và `chatSourceLabel`.

### P0.4. Nội dung tổng quan 5 khu vực
**File:** `data.ts`, `i18n.tsx`, `App.tsx`.
- Làm theo bảng "Ánh xạ sang code" ở đầu `docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md`. File đã có sẵn đủ vi/en/zh cho `short` và `description`, **không tự dịch lại**. `home.description` dùng để thay `homeIntroText`.
- Thêm `description: Record<Lang, string>` vào `ZONE_TEXT`, rồi sửa `App.tsx:261` để hiện `description` theo ngôn ngữ đang chọn, không còn chỉ hiện cho tiếng Việt. `highlights` là tuỳ chọn: hiện dạng danh sách gạch đầu dòng dưới `description` trong popup.
- Đọc mục `constraints` của từng khu vực và kiểm tra để không chuỗi nào trong code vi phạm.
- **Xoá mảng `exhibits`** trong `data.ts` (không nơi nào dùng và đang chứa ghi chú nội bộ). Xoá luôn kiểu `Exhibit` nếu không còn dùng.
- Thống nhất thuật ngữ trong `i18n.tsx`, `data.ts` và `guides.ts` theo bảng "Thuật ngữ thống nhất" ở đầu file nội dung.

**Đạt khi:** ở cả 3 ngôn ngữ, popup của mỗi địa điểm có một đoạn tổng quan đầy đủ, và không còn câu nào kiểu "cần đối chiếu", "bản demo".

### P0.5. Header gọn trên mobile
**File:** `common.tsx` (`VisitHeader`, `Breadcrumb`), `VisitToolbar.tsx`, `responsive.css`, `toolbar.css`.
- ≤ 600px: thanh trên một dòng gồm `←` (về bản đồ), tên khu vực (cắt bằng dấu …), nút **ngôn ngữ** (hiện mã VI/EN/中) và nút `⋯`. Bấm `⋯` mở menu chứa âm thanh, toàn màn hình, chia sẻ, sao chép liên kết. Menu dùng lại kiểu bàn phím và ARIA của menu ngôn ngữ hiện có.
- Bỏ trùng lặp giữa "Bản đồ tổng quan" (breadcrumb) và "Quay lại bản đồ" trên mobile, chỉ giữ một nút.
- Desktop giữ giao diện như cũ.

**Đạt khi:** ở 390×664, header của trang khu vực cao không quá 72px.

### P1.1. Chọn ngôn ngữ lần đầu và tên ghim bản đồ
**File:** `App.tsx`, `i18n.tsx`, `MapCamera.tsx`, `style.css`.
- Lần đầu vào app (chưa có `tm-lang` trong localStorage): hiện dialog chọn ngôn ngữ gồm 3 nút lớn "Tiếng Việt / English / 中文". Ngôn ngữ được chọn sẵn là ngôn ngữ đoán từ `navigator.language` (vi → vi, zh* → zh, còn lại → en). Chọn xong thì lưu lại, lần sau không hỏi nữa. Dialog phải có focus trap. **Trong test**, `setup.ts` đang xoá localStorage sau mỗi test, nên phải thêm `beforeEach(() => localStorage.setItem('tm-lang', 'vi'))` để các test cũ không bị dialog chặn, và viết 1 test riêng cho dialog.
- Ghim bản đồ (`.home-map-pin`): hiện nhãn tên ngắn theo ngôn ngữ cạnh ghim, hoặc đánh số ①–⑤ khớp với danh sách "Địa điểm". Nhãn không được che nhau trên 390px. Nếu chật quá thì chỉ hiện số, và hiện tên khi chạm vào.

### P1.2. Micro dùng được hoặc ẩn đi, và tự đọc câu trả lời
**File:** `App.tsx` (`speechInput`), `ChatDock.tsx`, `audio.ts`.
- Nếu không có `SpeechRecognition` thì **ẩn nút micro**, không hiện nút rồi báo lỗi. Nếu có `SpeechRecognition` nhưng không có `processLocally`, vẫn cho dùng nhưng hiện một dòng nhỏ "Nhận dạng giọng nói dùng dịch vụ của trình duyệt" (3 ngôn ngữ) ở lần dùng đầu tiên. Không bắt buộc `processLocally` nữa.
- Khi đang nghe: nút chuyển sang màu đỏ, có hiệu ứng nhịp (tắt khi `prefers-reduced-motion`), bật `interimResults` để chữ hiện dần trong ô nhập, khách tự bấm gửi. Bấm lại nút micro thì dừng nghe.
- Thêm công tắc **"Tự đọc câu trả lời"** ở đầu khung chat, lưu vào localStorage `tm-autoread`. Khi bật, câu trả lời mới được đọc bằng `toggle(key, text, lang)` sẵn có.
- Khi khách gửi câu mới, dừng audio của câu trả lời trước đó.

### P1.3. Lộ trình tham quan và "Điểm tiếp theo"
**File:** `data.ts` (thứ tự lộ trình), `Zones.tsx`, `Museum.tsx`, `App.tsx`, CSS.
- Lộ trình gợi ý: `museum → flag → bridge → union → monument`. Ở cuối nội dung mỗi trang khu vực có thẻ "Điểm tiếp theo: {tên} →", bấm vào thì gọi `openZone`.
- Ghi lại các khu vực đã mở vào localStorage `tm-visited`. Trang chủ hiện "Đã tham quan 2/5". Các ghim và thẻ địa điểm đã xem có dấu ✓.

### P1.4. Mã QR cho từng điểm và hiện vật
Route sâu đã có sẵn: `#bridge`, `#flag`, `#monument`, `#union`, `#museum/topic-N/<item>` (xem `parseRoute` trong `Museum.tsx`).
- Backend: thêm `GET /api/qr/place?path=<hash>` trong một router mới (ví dụ `api/place_qr.py`), **chỉ cho admin** (`Depends(admin_account)`). Endpoint chỉ nhận `path` khớp whitelist regex `^#(bridge|flag|monument|union|museum(/topic-[1-4](/[a-z0-9-]+)?)?)$`. Nội dung QR là URL gốc của app (lấy từ `request.base_url` hoặc tham số `origin`, chỉ cho `http(s)`) cộng với `path`. Ảnh PNG tạo bằng `cv2.QRCodeEncoder`, giống `tickets.py`. Đăng ký router trong `main.py`. Viết 2 test pytest: path hợp lệ trả về PNG, path ngoài whitelist trả về 422.
- Frontend `AdminPanel.tsx`: thêm mục "In mã QR điểm tham quan". Mục này liệt kê 5 khu vực và mọi hiện vật của Nhà trưng bày (lấy từ `/api/zones/museum`), mỗi dòng có ảnh QR, tên và nút "Tải PNG", kèm một nút `window.print()` (thêm CSS `@media print` để chỉ in lưới QR).
- Khi khách mở app từ một link QR có hiện vật, app nhảy thẳng tới hiện vật đó (việc này đã có), và **tự mở khung chat** với gợi ý của hiện vật nếu URL có `?from=qr`. Không tự phát audio, vì trình duyệt chặn autoplay. Thay vào đó, hiện nút "Nghe thuyết minh" nổi bật.

### P2. Làm nếu còn thời gian (theo thứ tự)
1. **Câu cảnh báo khi mở chat lần đầu:** "Trợ lý trả lời dựa trên tư liệu đã kiểm chứng; xem nguồn ở cuối mỗi câu trả lời" (3 ngôn ngữ), có thể đóng, lưu trạng thái đã đóng.
2. **Thông báo lỗi thân thiện:** khi `mode === 'extractive_fallback'`, hiện "Trợ lý đang bận, dưới đây là các đoạn tư liệu liên quan" kèm nút "Thử lại", thay vì câu kỹ thuật của backend (chuỗi i18n mới ở frontend).
3. **Nút 👍/👎** cho mỗi câu trả lời. Gửi `POST /api/chat/feedback` (backend: bảng mới trong runtime DB, mọi cột nullable trừ khoá chính; phải có `check_write`). AdminPanel hiện 20 câu bị 👎 gần nhất. Kèm test backend.
4. **Nút cỡ chữ A−/A+** trong menu `⋯`: đặt biến CSS `--font-scale` trên `:root`, lưu localStorage.
5. **PWA:** thêm `manifest.webmanifest` (tên 3 ngôn ngữ thì chỉ cần một bản tiếng Việt, icon lấy từ ảnh sẵn có) và một service worker đơn giản, cache shell, ảnh và `/audio/*` theo kiểu cache-first. **Không cache `/mg/api/*`**. Đăng ký service worker chỉ khi `import.meta.env.PROD`.

**Ngoài phạm vi lần này:** stream câu trả lời từ Ollama, nhận dạng giọng nói Whisper ở backend. Ghi hai mục này vào phần "Đề xuất tiếp theo" của báo cáo.

## 4. Kiểm tra cuối cùng (bắt buộc)

1. `cd frontend && npm run build`: không có lỗi TypeScript.
2. `cd frontend && npx vitest run`: tất cả xanh.
3. Nếu có sửa backend: `cd museum-guide/backend && ../../.venv/bin/python -m pytest -q`: tất cả xanh (các test `integration` vẫn skip như mặc định).
4. Kiểm tra trực quan bằng Playwright (Chromium có sẵn, không cài lại). Chạy `./run.sh run-offline` hoặc chạy Vite và FastAPI riêng, sau đó chụp ảnh ở 390×664 và 1440×900 cho: trang chủ, popup một địa điểm (en), `#bridge` với chat đang mở, `#museum/topic-3`, dialog chọn ngôn ngữ, trang QR trong admin. Lưu ảnh vào `docs/frontend/screenshots-ui/` và tự xem lại từng ảnh, đối chiếu với các tiêu chí "Đạt khi" ở trên.
5. `grep -rn "SRC0\|dòng \|Chưa xác định" frontend/src --include=*.tsx`: không còn chuỗi nào hiển thị cho khách (trong test và chế độ debug thì được).
6. Kiểm tra `i18n.tsx`: mọi key mới đều có đủ 3 ngôn ngữ. Viết một test nhỏ duyệt mọi key trong `KEYS` (object `D`) và khẳng định không có giá trị rỗng, trừ `translationNote.vi` vốn rỗng có chủ đích.

## 5. Báo cáo khi xong

Viết `docs/frontend/BAO_CAO_NANG_CAP_FRONTEND.md` (tiếng Việt, ngắn gọn) gồm:
- Bảng **mục → trạng thái (xong / một phần / bỏ qua kèm lý do) → file đã sửa**.
- Các test đã sửa vì cố ý đổi hành vi, và lý do cho từng test.
- Kết quả của 4 lệnh kiểm tra (dán dòng tổng kết cuối của mỗi lệnh).
- Ảnh chụp trước và sau cho 3 lỗi chính: chat cuối trang, mã nguồn nội bộ, header mobile.
- Đề xuất tiếp theo (streaming, Whisper, những việc chưa làm).

Không commit. Báo cho người dùng danh sách file đã thay đổi để họ tự xem lại và commit.
