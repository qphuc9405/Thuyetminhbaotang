# Prompt cho Claude Code: giao diện mới cho Nhà trưng bày và 4 chủ đề

**Cách dùng:** giải nén file zip vào thư mục gốc của repo `thuyetminhbaotang`, để có thư mục `ui-mockup/nha-trung-bay/`. Sau đó dán toàn bộ phần bên dưới đường kẻ vào Claude Code, chạy trong repo.

---

## Mục tiêu

Đưa trang **Nhà trưng bày (`museum`)** sang cùng kiểu "trợ lý ảo toàn màn hình" mà 4 khu Cầu, Kỳ đài, Tượng đài, Nhà Liên hợp đang dùng (`ImmersiveShell`, `immersive.css`, các class `.zone-immersive` / `.zi-*` trong `Zones.tsx`). Trang gồm hai màn:

1. **Gian chính** (`#museum`): ảnh mặt ngoài nhà trưng bày, đoạn tổng quan, 4 thẻ chủ đề, câu hỏi gợi ý, ô hỏi đáp.
2. **Bên trong một chủ đề** (`#museum/topic-N` và `#museum/topic-N/<item>`): tập trung vào **câu chuyện và hiện vật trưng bày**. Bên trái là danh sách hiện vật, bên phải là thẻ câu chuyện của hiện vật đang chọn.

Giao diện đã được chốt bằng ảnh mẫu. Xem ảnh trước khi làm và làm cho giống:

- `ui-mockup/nha-trung-bay/anh-mau/desk-museum-hall.png`, `mob-museum-hall.png`: gian chính (desktop 1440×900, điện thoại 390×844).
- `ui-mockup/nha-trung-bay/anh-mau/desk-hien-vat-chu-de-1.png` … `-4.png` và `mob-hien-vat-chu-de-1.png` … `-4.png`: bên trong 4 chủ đề.
- `ui-mockup/nha-trung-bay/anh-mau/tong-hop-*.png`: ảnh gộp để xem nhanh.
- `ui-mockup/nha-trung-bay/mockup/museum.html?view=hall&bg=ngoai` và `mockup/hien-vat.html?t=1..4` (thêm `&m=1` để xem bản điện thoại): HTML tĩnh để tham khảo CSS (màu, kích thước, độ mờ). Đây không phải code để chép nguyên vào app. Nội dung chữ trong mockup có chỗ rút gọn hoặc viết tay; **trong app phải lấy từ dữ liệu**, không lấy từ mockup.

Đọc `CLAUDE.md` trước. Code đang chạy là `frontend/` (React + Vite + TS) và `museum-guide/backend/`. Không sửa `backend/` cũ hay `museum-guide/frontend/`.

## Hiện trạng cần biết (trên `main` mới nhất)

- `App.tsx`: `immersiveZone = !!active && active.id !== 'museum'`. Bốn khu kia nhận prop `immersive: ImmersiveProps` (hàng nút tròn `VisitToolbar variant="round"` có nút tài khoản `account?.('toolbar')`, và `chat: dockProps`). Nhà trưng bày vẫn dùng `MuseumTopics` kiểu cũ, `AssistantLauncher` + `chatDrawer`, và tài khoản nổi `account?.('floating')`.
- `Museum.tsx`: `MuseumTopics` (đọc `/api/zones/museum`, định tuyến `#museum`, `#museum/gioi-thieu`, `#museum/topic-N[/item]`), `RoomView` (ảnh phòng `museum-room.webp` có camera phóng to và các ghim), `TopicStrip`, `TopicView` (đọc hiện vật: đoạn văn, ảnh, nguồn, ghi chú thiếu nguồn, liên kết, `NarrationBar`, hộp "tổng quan chủ đề" từ `topic.overview`).
- Dữ liệu: kiểu `MuseumZone`, `TopicsHall`, `Topic`, `TopicItem`, `TopicOverview` trong `mg.ts`. Mỗi `TopicItem` có `label`, `paragraphs`, `citations`, `images`, `needs_source`, `needs_note`, `links`.

Code có thể đã khác mô tả trên. Đọc code hiện tại trước khi sửa.

## 1. Gian chính (`#museum`)

Dùng chung khung với 4 khu (`ImmersiveShell` hoặc tách phần dùng chung ra để Museum dùng được), giống `desk-museum-hall.png`:

- **Nền**: `/museum-3d.png` (ảnh mặt ngoài, rõ nét). Không dùng `museum-room.webp` làm nền gian chính, vì ảnh này phóng to bị mờ.
- **Biển tên** góc trái trên: dòng nhỏ "BỜ BẮC · GIAN TRƯNG BÀY" (thêm khoá i18n, ví dụ `bankNorth` + chữ "Gian trưng bày") và tên `ZONE_TEXT.museum.title`. Thêm `museum` vào `BANK` trong `Zones.tsx` (bỏ `Exclude<ZoneId, 'museum'>`).
- **Hàng nút góc phải** và **nút tài khoản**: giống 4 khu (`immersive.tools`). Bỏ `account?.('floating')` cho museum để chỉ còn một nút tài khoản.
- **Thanh bên trái**: **Câu chuyện · Ảnh tư liệu · Điểm tiếp theo**.
  - "Câu chuyện" mở panel gian khánh tiết: nội dung `hall.intro` (đoạn văn, ảnh, nguồn, `NarrationBar`), tức là thứ mà `#museum/gioi-thieu` đang hiện. Giữ route `#museum/gioi-thieu` mở panel này.
  - "Ảnh tư liệu" mở `PhotoGrid` các ảnh của nhà trưng bày đang có (ảnh `hall.intro.images` và ảnh bìa các chủ đề `topic.cover`). Không thêm ảnh mới.
  - "Điểm tiếp theo" dùng `nextZoneId('museum')` / `NextStop` (lộ trình museum → flag → bridge → union → monument).
- **Nhân vật**: `narrators.museum.present`, cao khoảng 41vh trên desktop, đứng bên trái, nằm dưới lớp nội dung, `pointer-events: none`.
- **Cột nội dung bên phải**:
  - Khung tổng quan: 2–3 câu đầu của `ZONE_TEXT.museum.description[lang]` (dùng `overviewOf`), nút "▶ Nghe thuyết minh khu này" phát bài thuyết minh hiện có.
  - Nhãn nhỏ "BỐN CHỦ ĐỀ TRƯNG BÀY" và **lưới 2×2 thẻ chủ đề**: số tròn, tên ngắn (`topic.short`, in hoa, màu vàng) và `topic.title`. Bấm thẻ thì vào `#museum/topic-N`.
  - Câu hỏi gợi ý: `suggestedQuestions.museum[lang]` (tối đa 3), xếp dọc.
  - Ô hỏi rộng ở đáy, placeholder `tr(lang, 'askAbout', { x: title })`.
  - Khi đã hỏi: hiện lịch sử hỏi đáp trong cột này giống 4 khu (dùng lại `ChatDock` qua `immersive.chat`).
- **Điện thoại** (`mob-museum-hall.png`): giống 4 khu. Thanh bên thành hàng nút viên thuốc trên ô hỏi (Câu chuyện · Ảnh tư liệu · Bản đồ). Thẻ chủ đề 2×2 chỉ hiện số và tên ngắn. Tối đa 2 câu gợi ý. Nhân vật cao khoảng 21vh ở góc trái dưới, ẩn khi đã có hỏi đáp.
- **Bỏ** ảnh phòng có camera phóng to và ghim (`RoomView`, `camera`, `crop`, `TopicStrip`) khỏi giao diện. Xoá code chỉ khi chắc chắn không còn dùng, và sửa test tương ứng.

## 2. Bên trong chủ đề (`#museum/topic-N[/item]`)

Giống `desk-hien-vat-chu-de-*.png`. Vẫn trong khung toàn màn hình (biển tên, hàng nút, nút tài khoản như trên; biển tên ghi "NHÀ TRƯNG BÀY · BÊN TRONG" và tên nhà trưng bày).

- **Nền**: ảnh của chủ đề, làm mờ khoảng 4px, phủ gradient tối hơn ở bên trái.
  - Chủ đề 1: `topic.scene.src` (hiện là `/museum/topic-1-geneva.webp`).
  - Chủ đề 2–4 chưa có `scene`: dùng vùng tương ứng của `/museum-room.webp` (cắt theo `topic.focus` hoặc `topic.room`, giống hàm `crop` hiện có), hoặc `topic.cover` nếu có. Phải làm mờ, không phóng to ảnh nhỏ mà để nét.
- **Thanh 4 chủ đề** ngay dưới biển tên: 4 tab ngang, mỗi tab là số + `topic.short`. Tab đang chọn tô **màu riêng của chủ đề**:
  - Chủ đề 1 `#2f6f8f` (màu sáng `#8fc7e6`), chủ đề 2 `#8a4b2a` (`#f0b48a`), chủ đề 3 `#9b2c2c` (`#f3c46b`), chủ đề 4 `#2f7a52` (`#9fe0b9`).
  - Đặt hai màu này qua biến CSS (ví dụ `--acc`, `--acc-l`) trên phần tử gốc của màn chủ đề. Màu sáng dùng cho số chủ đề, nhãn nhỏ và viền trái khung câu chuyện.
  - Điện thoại: tab cuộn ngang.
- **Cột trái** (desktop, bắt đầu khoảng x = 500px để **không che tay nhân vật**):
  - Số chủ đề lớn ("01"), nhãn "CHỦ ĐỀ 1/4", `topic.title`.
  - Khung câu chuyện chủ đề: `topic.overview.intro` (giới hạn 4 dòng), nút "▶ Nghe câu chuyện chủ đề" phát `topic.overview.narration` (giữ id `overview-${topic.id}`). Có thể cho bấm để mở đầy đủ phần tổng quan (story_title, story, ảnh, nguồn, danh sách hiện vật) như hộp "tổng quan chủ đề" hiện có.
  - Nhãn "HIỆN VẬT TRƯNG BÀY (n)" và **danh sách hiện vật** (`topic.items`), mỗi dòng gồm ảnh nhỏ (ảnh đầu tiên `thumb_url`, nếu không có thì số thứ tự), tên `item.label`, và dòng phụ: "n ảnh tư liệu" nếu có ảnh, "Đang bổ sung nguồn" nếu `needs_source`, còn lại "Chưa có ảnh tư liệu". Dòng đang chọn tô màu chủ đề. Danh sách cuộn được nếu dài.
- **Thẻ câu chuyện hiện vật** (cột phải, nền giấy sáng `#f4efe4`, chữ tối):
  - Phần ảnh ở trên: ảnh chính `medium_url` (contain, có chú thích ở mép dưới), dải ảnh phụ dọc bên phải (tối đa 3 ô, ô thứ 3 là "+n ảnh" nếu còn). Bấm ảnh mở `Lightbox` có sẵn.
  - Không có ảnh: khung viền đứt "Chưa có ảnh tư liệu đã xác minh cho hiện vật này" (dùng chuỗi i18n có sẵn `noArchivePhoto` nếu phù hợp). Nếu có `links` thì hiện liên kết như hiện tại.
  - Nhãn nhỏ "HIỆN VẬT 3/6 · <tên ngắn chủ đề>", tiêu đề `item.label` (serif), các đoạn `item.paragraphs[lang]` (vùng chữ cuộn được bên trong thẻ).
  - Chân thẻ: nguồn (dùng lại `Sources`, hiển thị gọn: một nguồn đầu kèm số trang + "+n nguồn", bấm để mở đủ), nhãn cam "Một phần chưa đủ nguồn" khi `needs_source` (kèm `needs_note` khi mở rộng), nút **"▶ Nghe câu chuyện"** (giữ id `topic-${item.id}` và văn bản của `NarrationBar` hiện tại) và nút viền **"Hỏi về hiện vật"** (đặt focus vào ô hỏi).
- **Câu hỏi gợi ý**: `questionsByTopic` hiện có cho chủ đề (2 câu), ngay trên ô hỏi.
- **Ô hỏi**: placeholder "Hỏi về <tên hiện vật>…". Ngữ cảnh chat giữ nguyên như `TopicView` hiện tại: `context: { zone_id: 'museum', topic_id, item_id }`.
- **Nhân vật**: `narrators.museum.present`, cao khoảng 40vh, `left` khoảng 40px, cách đáy khoảng 70px, phần dưới mờ dần (`mask-image: linear-gradient(#000 80%, transparent)`). Tay nhân vật phải nhìn thấy đầy đủ, không bị cột hiện vật hay câu gợi ý che.
- **Điện thoại** (`mob-hien-vat-chu-de-*.png`): ẩn nhân vật và khung câu chuyện chủ đề; danh sách hiện vật thành dải vuốt ngang ngay dưới tab; thẻ câu chuyện chiếm phần lớn màn hình (ảnh cao khoảng 190px, hai nút chia đôi chiều ngang); ô hỏi ở đáy.
- Khi người dùng đang hỏi đáp trong màn chủ đề, hiện lịch sử chat theo cách của `ChatDock` (ví dụ mở thành lớp phủ trên thẻ câu chuyện, hoặc thay chỗ thẻ câu chuyện, có nút quay lại hiện vật). Chọn cách gọn nhất và ghi rõ trong báo cáo.
- Route: chọn hiện vật thì `replace` hash `#museum/topic-N/<item>` như hiện tại. Đổi tab chủ đề thì `push`. Nút "Gian chính" trên hàng nút góc phải (hoặc nút quay lại) về `#museum`.

## 3. Đổi tên ngắn của 4 chủ đề

Trong `museum-guide/knowledge_base/zones.json`, chỉ đổi trường `short` của 4 chủ đề (giữ nguyên `id`, `title`, `subtitle`, `items`):

| Chủ đề | vi | en | zh |
|---|---|---|---|
| topic-1 | Dòng sông chia cắt | The dividing river | 分隔的河流 |
| topic-2 | Lũy thép tuyến đầu | Steel rampart at the front line | 前线钢铁堡垒 |
| topic-3 | Nam Bắc một nhà | North and South, one family | 南北一家 |
| topic-4 | Ngày đôi bờ sum họp | The two banks reunited | 两岸团聚 |

Backend không dùng trường `short` cho truy hồi (đã kiểm tra `museum-guide/backend/app`), nên RAG không đổi. Không cần chạy lại `build-index`. Nếu `frontend/src/i18n.tsx` (phần `highlights` của museum) hay `museum-guide/scripts/curation_topics.py` có liệt kê tên cũ, cập nhật cho khớp. Sửa dữ liệu giả trong `src/__tests__/app.test.tsx` nếu test so khớp tên cũ.

## 4. App.tsx

- Cho museum dùng chế độ toàn màn hình: `immersiveZone = !!active`, truyền `immersive` cho `MuseumTopics`, bỏ `account?.('floating')` khi đang ở museum. Trang chủ (bản đồ) giữ launcher và ngăn kéo như cũ.
- `useAssistant(...)` trong Museum vẫn đăng ký ngữ cảnh và câu gợi ý như hiện tại.

## Ràng buộc

- CSS mới viết vào file riêng (ví dụ `frontend/src/museum-immersive.css`) với tiền tố class riêng (ví dụ `.mi-*`), dùng lại biến và class `.zone-immersive` / `.zi-*` khi có thể. Không làm đổi giao diện 4 khu đã chốt.
- **Không đổi logic đăng nhập, vé, quản trị**: `AuthView.tsx`, `SiteEntry.tsx`, `MuseumAccount.tsx` (ngoài biến thể đã có), `AdminWorkspace.tsx`, `AdminPanel.tsx`, `VisitPortal.tsx`, `visitPortalApi.ts`, `PaymentPage.tsx`, `workspace.ts`.
- **Không đổi backend và API**, không đổi `rag_service.py`. Thay đổi dữ liệu duy nhất là trường `short` ở mục 3.
- Không làm mất nội dung đang hiện ở trang cũ: đoạn văn, ảnh, nguồn, ghi chú thiếu nguồn, liên kết, `EditorialNotice`, bài thuyết minh. Câu trả lời chat vẫn bám nguồn như hiện nay.
- Mọi chữ hiển thị có đủ vi/en/zh qua `i18n.tsx`, không viết cứng tiếng Việt trong component.
- Trợ năng: tab chủ đề dùng `role="tablist"` / `role="tab"` / `aria-selected`; danh sách hiện vật là các `<button>` có `aria-pressed` hoặc `aria-current`; panel đóng được bằng Esc và trả focus; ảnh nhân vật `alt=""`.
- Không cuộn ngang toàn trang trên điện thoại; dùng `100dvh` và `env(safe-area-inset-*)`.

## Kiểm tra

1. `cd frontend && npm run build` (cũng là typecheck).
2. `npx vitest run`. Sửa các test trong `src/__tests__/app.test.tsx` bị hỏng do đổi bố cục Nhà trưng bày, sao cho vẫn kiểm đúng hành vi (không xoá test). Thêm test cho:
   - `#museum` không còn `AssistantLauncher` và chỉ có một nút tài khoản.
   - Gian chính hiện 4 thẻ chủ đề với tên ngắn mới; bấm thẻ 2 thì hash thành `#museum/topic-2`.
   - `#museum/gioi-thieu` mở panel Câu chuyện của gian khánh tiết.
   - Ở `#museum/topic-3`, bấm hiện vật "Mẹ Vĩnh Linh vá cờ" (`me-va-co`) rồi hỏi: `/api/chat` nhận `context` có `zone_id: 'museum'`, `topic_id: 'topic-3'`, `item_id: 'me-va-co'`.
   - Hiện vật có `needs_source` hiện nhãn "Một phần chưa đủ nguồn"; hiện vật không có ảnh hiện khung "chưa có ảnh".
   - Đổi tab chủ đề thì đổi màu nhấn (kiểm tra biến CSS hoặc class trên phần tử gốc).
3. Backend: `cd museum-guide/backend && ../../.venv/bin/python -m pytest -q` (chỉ để chắc việc sửa `zones.json` không làm hỏng gì).
4. Chạy app (`./run.sh run-offline`, hoặc chỉ Vite với API giả nếu không có Ollama). Dùng Playwright chụp `#museum`, `#museum/topic-1/ban-do`, `#museum/topic-2/choi-loa`, `#museum/topic-3/me-va-co`, `#museum/topic-4` ở 1440×900 và 390×844, cộng một ảnh sau khi hỏi một câu. So với ảnh mẫu. Chụp thêm `#bridge` để chắc 4 khu không đổi.
5. Lưu ảnh chụp vào `ui-mockup/nha-trung-bay/trien-khai/`.

## Bàn giao

- Không commit, không push. Người dùng tự làm (xem `CLAUDE.md`).
- Báo lại bằng tiếng Việt: các file đã đổi, kết quả build và test, đường dẫn ảnh chụp, những chỗ khác ảnh mẫu và lý do (ví dụ chủ đề 4 chưa có ảnh tư liệu, nền chủ đề 2–4 là ảnh cắt từ ảnh phòng nên phải làm mờ).
