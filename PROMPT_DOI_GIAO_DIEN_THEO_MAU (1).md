# Prompt cho Claude Code: đổi giao diện theo mẫu "Vĩ tuyến 17 · Di sản số" (nền xám giấy)

> Cách dùng: mở Claude Code tại thư mục gốc repo `thuyetminhbaotang`, đặt ảnh mẫu vào `docs/ui-mau/anh-mau-cau-hien-luong.png` rồi dán toàn bộ phần dưới đường kẻ.

---

Bạn là kỹ sư frontend cho dự án thuyết minh bảo tàng Khu di tích Đôi bờ Hiền Lương – Bến Hải (React 18 + TypeScript + Vite trong `frontend/`, backend FastAPI trong `museum-guide/`). Hãy đổi giao diện frontend theo ảnh mẫu `docs/ui-mau/anh-mau-cau-hien-luong.png` (trang Cầu Hiền Lương, chụp ở khung 1344×756). Mục tiêu: trang Cầu Hiền Lương sau khi sửa đặt cạnh ảnh mẫu thì **khớp bố cục, tỉ lệ, màu và kiểu chi tiết**; các trang khác (trừ bản đồ, xem mục 0) dùng chung hệ thiết kế đó. Không đổi chức năng, API hay dữ liệu.

**Đọc mục 2 (đặc tả ảnh mẫu) trước khi viết bất kỳ dòng CSS nào.** Khi phân vân, mở ảnh mẫu và đo lại bằng Pillow (xem mục 2.0), đừng đoán.

## 0. Phạm vi và cách làm
1. **Làm trực tiếp trên workspace hiện tại.** Không tạo nhánh, không `git checkout`, không mở PR, không merge, không push. Chạy `git status` trước khi sửa; không xoá hay ghi đè thay đổi chưa commit của người dùng. Không tự commit trừ khi người dùng yêu cầu.
2. **Chỉ một giao diện, không có chế độ sáng/tối.** Nếu code có cơ chế đổi theme (`src/theme.ts`, `src/ThemeToggle.tsx`, `src/theme.css`, `data-theme` trên `<html>`, key `tm-theme`, script đặt theme trong `index.html`) thì gỡ khỏi giao diện: bỏ nút chuyển, bỏ các khối `[data-theme="dark"]`, giữ một bộ token duy nhất. Chỉ xoá file khi đã chắc không còn nơi nào import.
3. **Bản đồ tổng quan 5 khu vực CHƯA SỬA ở đợt này.** Giữ nguyên `App.tsx` phần bản đồ, `MapCamera.tsx` và CSS của trang bản đồ: ảnh bản đồ, các điểm, thanh nút dưới, popup, thanh trên hiện tại, zoom/pan, định tuyến. Nếu thay đổi chung (font toàn cục, xoá CSS cũ) buộc phải chạm vào các file đó thì chỉ sửa tối thiểu để không vỡ giao diện và ghi lại trong báo cáo cuối.
4. Đọc `frontend/src/main.tsx` (thứ tự nạp CSS), rồi các file: `SiteEntry.tsx`, `App.tsx` (chỉ đọc phần bản đồ), `Zones.tsx` (StoryZoneView, PlaceView), `Narration.tsx`, `Museum.tsx`, `ChatDock.tsx`, `Assistant.tsx`, `Guide.tsx`, `VisitToolbar.tsx`, `MuseumIntro.tsx`, `AuthView.tsx`, `ClientDashboard.tsx`, `ProfilePanel.tsx`, `PaymentPage.tsx`, `AdminWorkspace.tsx`, `AdminPanel.tsx`, `AdminTicketOrders.tsx`, `common.tsx`, `i18n.tsx`.
5. Chạy `npm ci && npx vitest run` trong `frontend/`, ghi lại số test đang qua.

## 1. Chính tả: không chép lỗi của ảnh mẫu
Ảnh mẫu là bản dựng nên chữ bị lỗi. **Chỉ lấy bố cục và kiểu, không lấy chữ.** Các lỗi đã thấy và cách viết đúng:

| Trong ảnh | Viết đúng / lấy từ đâu |
|---|---|
| "Guay lại bản đồ" | "Quay lại bản đồ" |
| "(Ảnh tư hệu)" | "(Ảnh tư liệu)" |
| "Ouối năm 1958…" | "Cuối năm 1958…" (nội dung bài lấy từ dữ liệu repo) |
| "Dôi bờ giới tuyến" (2 chỗ) | "Đôi bờ giới tuyến" |
| "Đỏi bờ ngày chẩn, ngày lẻ" | "Đôi bờ ngày chẵn, ngày lẻ" (đối chiếu dữ liệu) |
| "Hàm dòng chữ gửi người thân" | lấy đúng tiêu đề trong dữ liệu |
| "Nguồn tư tiệu" | "Nguồn tư liệu" |
| Năm "1726-1221", "1064 - tay", "1594-1585", "1752-1P55" | lấy năm thật từ dữ liệu; nếu dữ liệu không có năm thì bỏ dòng năm, không bịa |
| Nội dung thân bài, tên đài, số liệu | lấy nguyên văn từ dữ liệu repo, không chép từ ảnh |

Quy tắc chung:
- Mọi chuỗi trong `i18n.tsx` và dữ liệu tĩnh ở dạng **Unicode NFC**. Thêm test báo lỗi nếu `s !== s.normalize("NFC")`; chuỗi NFD thì chuẩn hoá lại, không đổi nội dung.
- Nhãn chuẩn (vi): "VĨ TUYẾN 17 · DI SẢN SỐ", "Quay lại bản đồ", "Bản đồ tổng quan", "Cầu Hiền Lương", "KHÔNG GIAN DI SẢN · QUAN SÁT · LẮNG NGHE · TÌM HIỂU", "Tư liệu tham quan", "Câu chuyện", "Dòng thời gian", "Ảnh (n)", "Đọc tiếp", "Nguồn tư liệu", "Hỏi chú bộ đội...", "Ý nghĩa 2 màu sơn", "Sự kiện 1964", "Khám phá lịch sử", "Kỳ đài", "Tượng đài Khát vọng thống nhất", "Nhà liên hợp".
- Rà toàn bộ nhãn nút, tab, tooltip, `aria-label`, `title` ở vi/en/zh; sửa lỗi chính tả, sai dấu (hỏi/ngã, s/x, d/gi/r) nhưng **không đổi nghĩa, không sửa nội dung lịch sử**. Chữ mới thêm vào `i18n.tsx` đủ ba ngôn ngữ.
- Dấu chấm giữa dùng "·" (U+00B7); khoảng năm dùng "–"; dấu ba chấm thống nhất một kiểu.

## 2. Đặc tả ảnh mẫu (đo trên ảnh 1344×756)

### 2.0 Cách đo
Nếu cần kiểm tra lại số liệu, dùng Pillow lấy màu trung bình vùng, ví dụ `ImageStat.Stat(im.crop((x0,y0,x1,y1))).mean`. Các màu dưới đây đã đo theo cách đó; được làm tròn nhẹ khi cần đạt tương phản.

### 2.1 Nền trang
- Xám trung tính hơi lạnh, **tối hơn thẻ rõ rệt**: giữa trang `#cfd0ce`, mép trái/phải `#c4c4c2` (có vignette rất nhẹ tối dần ra mép). Màu nền chung: `#c9c9c7`.
- Có **vân giấy/đá mịn** thấy rõ (độ lệch màu ~±5): làm bằng SVG `feTurbulence` nhúng data URI trong CSS, không thêm file ảnh. Vignette bằng `radial-gradient` trong suốt ở giữa, `#00000010` ở mép. Không ngả vàng/be.
- Trên mobile bỏ `background-attachment: fixed`.

### 2.2 Khung tổng
- Lề trái/phải 38px (≈2.8vw; `clamp(16px, 2.8vw, 40px)`), thanh trên cách mép trên 17px.
- Khoảng cách thanh trên → nội dung: 39px. Khoảng cách giữa hai cột: 17px. Khoảng cách giữa hai panel cột phải: 17px.
- Cột trái 800px, cột phải 440px → `grid-template-columns: minmax(0, 1.82fr) minmax(0, 1fr)` (≈64.5% / 35.5%). Tổng rộng tối đa ~1360px, căn giữa.
- Cột phải và cột trái cùng bắt đầu một đường ngang trên; panel 1 cao ~327px, panel 2 cao ~281px; trang được phép cuộn dọc.

### 2.3 Thanh trên
- Khối nổi rộng hết khung, cao ~47px, bo 10px, nền **phẳng** `#0c282c` (không gradient rõ), không bóng nặng.
- Trái: logo "VĨ TUYẾN 17 · DI SẢN SỐ" serif 500, ~18px, chữ hoa, `letter-spacing: .06em`, màu `--brass`, cách mép 14px. Cách 16px là nút "← Quay lại bản đồ": viền 1px `#f3ead655`, bo 6px, cao ~24px, chữ 12px `--on-panel`, icon mũi tên trái.
- Phải: icon âm thanh, toàn màn hình, "VI ⌄", chia sẻ, avatar tròn ~26px có chấm báo vàng nhỏ ở góc trên phải. Icon nét mảnh 18px màu `--on-panel`, cách nhau ~30px. Chỉ icon, nhãn chữ đặt trong `aria-label`/`title`. Gom vào `VisitToolbar.tsx`; avatar mở popover tài khoản + `VisitMeter` (thay thẻ "Khách demo" nổi hiện nay). Không có nút sáng/tối.

### 2.4 Cột trái: thẻ nội dung
- Thẻ nền `#eaeaea`, bo 12px, viền rất nhạt `#d6d6d4` hoặc bóng `0 1px 3px #0000001a`, padding 20px.
- **Breadcrumb** (y≈131): "Bản đồ tổng quan / Cầu Hiền Lương / Cây cầu hai màu sơn", 12px, hai mục đầu màu `--ink-muted` (là link), mục cuối `--ink` 500. Dấu "/" có khoảng trắng hai bên.
- **Hàng tiêu đề** (một hàng, căn giữa dọc): tên khu "Cầu Hiền Lương" serif 400–500 ~30px → `--fs-display`; ngay sau, cách 16px, là **chip nhãn phẳng** "KHÔNG GIAN DI SẢN · QUAN SÁT · LẮNG NGHE · TÌM HIỂU": nền xám lạnh `#c2c4c7`, **bo nhỏ 4px** (không phải pill), không viền, chữ hoa 12px 600 màu `#3a4742`, `letter-spacing: .04em`, padding 3px 8px. Chip này chỉ là nhãn, không có hover. Bộ đếm "01 / 05" căn phải, 12px `--ink-muted`. Khi hẹp, chip xuống dòng dưới tiêu đề.
- **Khung ảnh** (cách tiêu đề ~18px): nền `#d4d7d9` (xám lạnh), viền 1px `#b2b3b5`, bo 8px, padding 9px. Ảnh bên trong bo 4px, tỉ lệ ~2.85:1 (740×260), `object-fit: cover`. **Chú thích nằm trong khung**, dưới ảnh, 12px `--ink-muted`: "Cây cầu Hiền Lương lịch sử chia hai màu sơn (Ảnh tư liệu)".
- **Thanh nghe thuyết minh** (`NarrationBar`, cách khung ảnh 18px): rộng bằng khung ảnh, cao 50px, bo 8px, nền **phẳng** `#cd9849`.
  - Nút play/pause tròn 34px, nền kem `#f5e6bd`, icon màu nâu đồng `#8a6420`, cách mép trái 10px.
  - **Sóng âm dạng khối chữ nhật** (không phải vạch mảnh): ~45 khối rộng 4–10px không đều, cao 10–20px, cách nhau 3px, màu kem `#f6d588`; phần chưa nghe cùng màu nhưng opacity .55. Sóng chiếm từ sau nút play đến trước thời gian.
  - Thời gian "01:03 / 01:03" 12px. Ảnh dùng chữ kem nhưng kem trên đồng chỉ đạt 2.1:1, nên **dùng nâu đậm `#3d2b0c`** (5.3:1).
  - Nút loa tròn 30px bên phải, viền 1px kem `#f5e6bd`, icon nâu đậm.
- **Bài viết** (cách thanh thuyết minh 22px): tiêu đề "Cây cầu hai màu sơn" serif 400 ~28px → `--fs-h1`; phụ đề "Cây cầu chứng kiến hơn hai mươi năm chia cắt" 13px `--ink-muted`, cách 2px; thân bài 15–16px, line-height 1.7, `--ink`, cách phụ đề 12px.
- Nút **"⌄ Đọc tiếp"**: pill nền `#dcdedf`, viền 1px `#c4c6c7`, chữ 12px 500 `--ink`, padding 4px 10px, icon chevron-down.
- Dòng **"Nguồn tư liệu: Sách “Đôi bờ giới tuyến”, Tập 18"**: 12px `--ink-muted`, lấy từ trường nguồn của dữ liệu. Bên dưới là một đường kẻ ngang 1px `#d0d0ce` ngăn với phần tiếp theo.

### 2.5 Cột phải, panel 1: "Tư liệu tham quan"
- Panel bo 12px, nền gradient **rất nhẹ** `#0e3537 → #0a3033` (trên → dưới), padding 10px 10px 8px, không bóng nặng.
- Tiêu đề "Tư liệu tham quan" serif 400 ~18px, màu `--on-panel`, cách trên 10px.
- **Thanh tab** (cách tiêu đề 12px): **một khung chung duy nhất** cao 32px, nền `#13393c`, viền 1px `#234b4d`, bo 8px, padding 3px. Ba tab chia đều, mỗi tab có icon 14px + chữ 12–13px 500: "Câu chuyện" (sách), "Dòng thời gian" (lịch), "Ảnh (10)" (ảnh). Tab đang chọn: nền `#d8a352`, chữ `--ink`, bo 6px. Tab khác: trong suốt, chữ `--on-panel`. Đây là kiểu tab dùng chung cho **mọi thanh tab** trong dự án (trang chủ đề, Vé của tôi, Hồ sơ, Quản trị): cùng một khung nền, cùng cách đánh dấu tab đang chọn. Dùng `role="tablist"`, `role="tab"`, `aria-selected`.
- **Danh sách** (cách thanh tab 10px): các dòng cao ~58px, **ngăn bằng đường kẻ 1px `#1a4242`** (không phải thẻ rời). Mỗi dòng: số "01" serif 16px `--brass` (cột rộng 26px) · khối chữ gồm **dòng năm** 12px `#c9b98f` ở trên và **tiêu đề** 13px 600 `--on-panel` ở dưới · chevron-right 16px `--on-panel` căn phải. Dòng đang chọn: nền `#1e4345`, bo 6px, không đường kẻ dưới. Nền dòng thường trùng nền panel `#0d3435`.

### 2.6 Cột phải, panel 2: chú bộ đội
- Panel cùng kiểu panel 1, nền `#0e3335`, padding 0, `overflow: hidden`.
- **Vùng nhân vật** cao ~190px: ảnh nhân vật (`Guide.tsx`) đứng sát đáy vùng, lệch trái (bắt đầu cách mép ~15px), cao ~170px, tư thế giơ tay hướng sang phải. Góc dưới phải có **ngôi sao bốn cánh trang trí** ~50px màu `#3b6b6e` opacity .7 (SVG nội tuyến, `aria-hidden`). Không thêm bong bóng lời thoại.
- Một **đường kẻ ngang** 1px `#173d40` ngăn vùng nhân vật với phần dưới.
- **Chip gợi ý** (cách đường kẻ 12px, lề 12px): pill nền `#173438`, viền 1px `#3f7073`, chữ 12px `--on-panel`, padding 4px 10px, cách nhau 6px. Bấm chip thì gửi câu hỏi vào `ChatDock` hiện có.
- **Ô hỏi** (cách chip 12px, cách đáy 12px): pill cao 32px, nền `#d8a14f`, padding trái 12px. Bên trái icon kính lúp nâu đậm; placeholder "Hỏi chú bộ đội..." 13px màu `#3d2b0c` opacity .75; bên phải icon micro nâu đậm và **nút gửi tròn 26px** nền `#0c282c`, icon mũi tên `--brass`. Ô này mở/gắn với `ChatDock` hiện có; không viết lại logic chat.

## 3. Token thiết kế
Tạo `frontend/src/design-tokens.css`, nạp ngay sau `fonts.css` trong `main.tsx`. Mọi màu, bo góc, bóng, font mới đều dùng biến; không viết mã màu cứng mới trong CSS component.

| Token | Giá trị | Dùng cho |
|---|---|---|
| `--bg-page` | `#c9c9c7` + vân giấy + vignette (2.1) | nền trang |
| `--surface` | `#eaeaea` | thẻ nội dung cột trái |
| `--surface-sunken` | `#d4d7d9`, viền `#b2b3b5` | khung ảnh, ô nhập trên nền sáng |
| `--surface-raised` | `#f3f3f2` | popover, modal |
| `--label-chip` | `#c2c4c7`, chữ `#3a4742` | chip nhãn phẳng cạnh tiêu đề |
| `--pill` | `#dcdedf`, viền `#c4c6c7` | nút "Đọc tiếp", nút phụ trên thẻ sáng |
| `--topbar` | `#0c282c` | thanh trên |
| `--panel` | `#0e3537 → #0a3033` | panel cột phải |
| `--panel-row` | `#0d3435` | dòng danh sách thường |
| `--panel-row-hover` | `#16403f` | dòng khi rê chuột |
| `--panel-row-active` | `#1e4345` | dòng đang chọn |
| `--panel-line` | `#1a4242` | đường kẻ trong panel |
| `--tabs-bg` | `#13393c`, viền `#234b4d` | khung chung của thanh tab |
| `--panel-chip` | `#173438`, viền `#3f7073` | chip gợi ý câu hỏi |
| `--ink` | `#14302b` | chữ chính, tiêu đề serif |
| `--ink-muted` | `#4d5a53` | breadcrumb, phụ đề, chú thích, nguồn (chỉ đặt trên `--surface`/`--surface-sunken`, không đặt thẳng trên `--bg-page`) |
| `--on-panel` | `#f3ead6` | chữ trên panel |
| `--year` | `#c9b98f` | dòng năm trong danh sách |
| `--brass` | `#d6a955` | logo, số thứ tự, icon nhấn trên panel |
| `--brass-bar` | `#cd9849` | thanh thuyết minh |
| `--brass-tab` | `#d8a352` | tab đang chọn |
| `--brass-input` | `#d8a14f` | ô hỏi chú bộ đội |
| `--brass-hover` | `#e2b462` | nền đồng khi rê chuột |
| `--brass-active` | `#c08b3e` | nền đồng khi nhấn |
| `--cream` | `#f5e6bd` | nút play, viền nút loa |
| `--wave` | `#f6d588` | khối sóng âm |
| `--on-brass` | `#3d2b0c` | chữ/icon trên nền đồng |
| `--line` | `#d0d0ce` | đường kẻ, viền thẻ sáng |
| `--focus-ring` | `#14302b` trên nền sáng; `--brass` trên panel | viền focus |
| `--radius-xl` / `--radius-lg` / `--radius-md` / `--radius-sm` / `--radius-pill` | 12px / 10px / 8px / 4px / 999px | thẻ & panel / thanh trên / khung ảnh, tab, thanh thuyết minh / chip nhãn / pill |
| `--shadow-card` | `0 1px 3px #0000001a` | thẻ, panel (phẳng) |
| `--shadow-hover` | `0 3px 8px #0000001f` | phần tử bấm được khi rê chuột |

- **Giao diện phẳng, không 3D**: không gradient bóng, không bevel, không `inset shadow`, không `perspective`. Gradient duy nhất là nền panel rất nhẹ ở trên.
- Tương phản WCAG AA (4.5:1 chữ thường, 3:1 chữ ≥18px) ở trạng thái thường và hover. Thêm test tính contrast cho các cặp chính: `--ink-muted`/`--surface` (6.0), `--on-brass`/`--brass-bar` (5.3), `--ink`/`--brass-tab` (6.2), `--on-panel`/`--panel-row-active` (9.0), `--year`/`--panel-row-active` (5.6), `--on-brass`/`--brass-input` (5.9). Cặp nào trượt thì chỉnh màu, không hạ yêu cầu.

## 4. Font chữ và hiển thị dấu tiếng Việt
Hiện CSS viết cứng `Georgia`/`Inter` hơn 40 chỗ trong 10 file (`style.css`, `workspace.css`, `museum-intro.css`, `zones.css`, `hall.css`, `museum-topics.css`, `curated-galleries.css`, `entry.css`, `visit-portal.css`, `toolbar.css`), cả `font-family` lẫn shorthand `font:`. Georgia thiếu dấu tiếng Việt chuẩn và dễ bị thay font trên Android.

1. **Font** (ảnh mẫu: tiêu đề serif thanh, thân bài sans gọn):
   - Serif (logo, tên khu, tiêu đề bài, tiêu đề panel, số thứ tự): **Noto Serif** 400, 500 (thêm italic 400 nếu có dùng nghiêng).
   - Sans (thân bài, nút, tab, nhãn, form, bảng): **Be Vietnam Pro** 400, 500, 600.
   - Tiếng Trung: fallback hệ thống `"Noto Serif SC", "Songti SC", serif` và `"Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif`; không tải font CJK.
2. **Tự host, chạy offline**: cài `@fontsource/noto-serif` và `@fontsource/be-vietnam-pro`; trong `src/fonts.css` chỉ import weight cần dùng với subset **`vietnamese` + `latin` + `latin-ext`**. Không dùng Google Fonts CDN. `font-display: swap`. Preload woff2 serif 400 và sans 400 trong `index.html` nếu Vite cho phép. Tổng woff2 dưới 400 KB.
3. **Token font**:
   - `--font-serif: "Noto Serif", Georgia, "Times New Roman", serif;`
   - `--font-sans: "Be Vietnam Pro", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;`
   - `:lang(zh)` ghi đè bằng fallback CJK.

   | Token | Cỡ | Kiểu | Line-height | Dùng cho |
   |---|---|---|---|---|
   | `--fs-display` | clamp(26px, 2.25vw, 32px) | serif 400 | 1.25 | tên khu |
   | `--fs-h1` | clamp(24px, 2.1vw, 30px) | serif 400 | 1.25 | tiêu đề bài |
   | `--fs-h2` | 18px | serif 400 | 1.35 | "Tư liệu tham quan", tiêu đề panel |
   | `--fs-logo` | 18px | serif 500, chữ hoa, `.06em` | 1.3 | logo |
   | `--fs-body` | 16px (mobile 15px) | sans 400 | 1.7 | thân bài |
   | `--fs-ui` | 13px | sans 500 | 1.45 | tab, nút, tiêu đề dòng danh sách (600) |
   | `--fs-small` | 12px | sans 400 | 1.5 | breadcrumb, phụ đề, chú thích, nguồn, chip, dòng năm |

   Ảnh mẫu có chữ nhỏ 8–10px (chip nhãn, dòng năm, chú thích); **nâng hết lên tối thiểu 12px**, giữ tỉ lệ bằng cách giảm padding, không giảm cỡ chữ. Ghi đây là điểm chủ ý khác mẫu. Các chỗ hiện có 8–10px trong code (`.home-brand small`, `.intro-route strong`, `.metric span`, footer…) cũng nâng lên 12px.
4. **Thay toàn bộ** `Georgia`, `Inter`, `"Segoe UI"` và shorthand `font:` có tên font trong mọi file CSS và style inline `.tsx` bằng token. Đặt `body { font-family: var(--font-sans); }` và `button, input, select, textarea { font: inherit; }`. Sau khi xong, `grep -rn "Georgia\|Inter\|Segoe" frontend/src --include=*.css --include=*.tsx` chỉ còn kết quả trong `design-tokens.css`.
5. **Dấu tiếng Việt**: `text-rendering: optimizeLegibility; -webkit-font-smoothing: antialiased; font-optical-sizing: auto;`. Chữ hoa có dấu ("VĨ TUYẾN", "KHÔNG GIAN DI SẢN") gõ sẵn chữ hoa trong `i18n.tsx`, không dùng `font-variant: small-caps`; line-height chữ hoa ≥ 1.3, không `overflow: hidden` sát dòng chữ, chip và nút có chữ hoa thêm `padding-block` ≥ 2px. Không dùng `letter-spacing` âm. Bỏ `font-synthesis: none` ở `:root` nếu làm mất in nghiêng.
6. **Kiểm tra font**: tạo trang thử chỉ dùng khi dev (không vào build) hiện câu "Ăn quả nhớ kẻ trồng cây. Đôi bờ giới tuyến, Hiền Lương – Bến Hải, ghi dấu ngày thống nhất." ở mọi cỡ, serif và sans. Chụp và phóng to "Hiền Lương", "Vĩ tuyến", "Đôi bờ giới tuyến", "Tượng đài Khát vọng thống nhất" ở vi/en/zh, desktop và mobile: dấu đúng vị trí, không ô vuông, không trộn hai font.

## 5. Hover, nhấn và focus
Quy tắc chung:
- Hover khai báo trong `@media (hover: hover) and (pointer: fine)`; `:active` và `:focus-visible` áp dụng mọi thiết bị.
- `transition: background-color .15s, border-color .15s, color .15s, box-shadow .15s, transform .15s`; trong `prefers-reduced-motion: reduce` bỏ `transform`, rút transition còn .01s.
- `cursor: pointer` cho phần tử bấm được; `:disabled`/`[aria-disabled="true"]` dùng `opacity: .5; cursor: not-allowed` và không đổi khi hover.
- `:focus-visible { outline: 2px solid var(--focus-ring); outline-offset: 2px; }`, trên panel dùng `--brass`. Không `outline: none` khi chưa có thay thế.
- Hover **không đổi kích thước hay đẩy bố cục**: không đổi padding/border-width; nâng tối đa 1px.

| Phần tử | Thường | Hover | Active |
|---|---|---|---|
| "← Quay lại bản đồ" | viền `#f3ead655`, chữ `--on-panel` | nền `#f3ead61a`, viền `#f3ead6aa`, mũi tên dịch trái 2px | nền `#f3ead629` |
| Icon thanh trên, "VI ⌄" | trong suốt | nền tròn `#f3ead624`, icon `--brass` | nền `#f3ead638` |
| Menu ngôn ngữ (mục) | nền panel | `--panel-row-hover` | mục đang chọn `--panel-row-active` |
| Avatar | — | vòng 2px `--brass` | thu nhỏ .97 |
| Link breadcrumb, link thân bài | `--ink-muted` / `--ink` gạch chân mảnh | chữ `--ink`, gạch chân | — |
| Tab không chọn | trong suốt | nền `#f3ead614` | nền `#f3ead620` |
| Tab đang chọn | `--brass-tab` | `--brass-hover` | `--brass-active` |
| Dòng danh sách | `--panel-row` | `--panel-row-hover`, chevron dịch phải 3px | `--panel-row-active` |
| "Đọc tiếp", nút phụ trên thẻ sáng | `--pill` | nền `#d2d5d6`, viền `#aeb1b2` | nền `#c8cbcc` |
| Chip gợi ý | `--panel-chip` | nền `#1f474b`, viền `#5a8c8f` | nền `#24525a` |
| Nút play | `--cream` | nền `#fff1cc`, vòng 2px `#f5e6bd66` | thu nhỏ .96 |
| Nút loa | viền `--cream` | nền `#f5e6bd33` | nền `#f5e6bd4d` |
| Sóng âm | — | con trỏ pointer, tooltip thời điểm khi rê | bấm để tua |
| Ô hỏi | `--brass-input` | viền trong 1px `--on-brass` 30% | `:focus-within` vòng 2px `--focus-ring` |
| Micro, nút gửi | — | micro: nền tròn `#3d2b0c1a`; gửi: nền `#143a3f` | thu nhỏ .95; gửi `disabled` khi ô trống |
| Nút chính trên nền sáng | `--brass-tab`, chữ `--ink` | `--brass-hover` + `--shadow-hover` | `--brass-active` |
| Thẻ ảnh/hiện vật, thẻ vé | `--shadow-card` | `--shadow-hover`, `translateY(-1px)`, ảnh phóng 1.02 trong khung `overflow:hidden` | — |
| Hàng bảng quản trị | trong suốt | `--surface-raised` | — |
| Nút đóng modal/lightbox | icon `--ink-muted` | nền `--surface-sunken`, icon `--ink` | — |
| Điểm bấm trong nhà trưng bày | khối phẳng `--panel` + chip đồng | viền `--brass`, nền sáng một bậc, hiện nhãn đầy đủ | thu nhỏ .98 |

Thêm test (Vitest hoặc Playwright): mỗi `button`, `a[href]`, `[role="tab"]`, `[role="button"]` ở các trang chính có style hover khác style thường (so `getComputedStyle` sau `hover()`) và có outline khi `:focus-visible`.

## 6. Ảnh tư liệu lịch sử (ưu tiên ảnh thật, đúng thời kỳ)
Ảnh mẫu dùng ảnh đen trắng cầu Hiền Lương thời chia cắt; giữ tinh thần đó cho mọi khu.
1. **Kiểm kê trước**: liệt kê ảnh đang dùng (`frontend/public`, `museum-guide/`, `data/`): file, trang, chú thích, năm, nguồn. Ảnh đã là tư liệu thật thì giữ. Chỉ tìm ảnh mới cho chỗ thiếu hoặc đang dùng ảnh minh hoạ, ảnh hiện đại, ảnh sai thời kỳ (cầu, kỳ đài, đôi bờ: 1954–1967; thống nhất: từ 1975).
2. **Nguồn ưu tiên**: kho tư liệu của dự án/bảo tàng → Wikimedia Commons (phạm vi công cộng hoặc giấy phép mở, kiểm tra từng ảnh) → kho lưu trữ, bảo tàng, thư viện số, báo chí cho phép dùng giáo dục (Bảo tàng tỉnh Quảng Trị, Trung tâm Lưu trữ quốc gia, Thông tấn xã Việt Nam…). Không lấy từ mạng xã hội, diễn đàn, trang không rõ nguồn.
3. **Không dùng**: ảnh AI, ảnh tô màu lại, ảnh hiện nay gắn chú thích thời chiến, ảnh có watermark hoặc chưa rõ quyền. Không có ảnh phù hợp thì để khung `--surface-sunken` với chú thích "Đang bổ sung tư liệu" (qua `i18n.tsx`).
4. **Kiểm chứng**: đối chiếu địa điểm, năm, hoàn cảnh với nội dung bài; thiếu năm/tác giả thì ghi "chưa rõ", không đoán.
5. **Lưu thông tin** mỗi ảnh (thêm trường nếu chưa có, không phá schema): `src`, `alt`, `caption`, `year`, `author`, `source`, `license`, `verified`. Chú thích và dòng "Nguồn tư liệu" lấy từ các trường này.
6. **Xử lý**: ảnh đen trắng giữ đen trắng, không phủ màu, không làm nét quá tay; `object-fit: cover` + `object-position` theo từng ảnh; xuất thêm webp/avif ≤1600px cạnh dài; `loading="lazy"` trừ ảnh đầu trang; `alt` mô tả đúng nội dung và thời kỳ.
7. **Báo cáo**: tạo `docs/ui-mau/ANH_TU_LIEU.md` (ảnh, trang, năm, nguồn, giấy phép, trạng thái kiểm chứng), đánh dấu ảnh chưa xác minh để bảo tàng duyệt. Không tải hàng loạt hay chép ảnh không rõ giấy phép vào repo.

## 7. Áp dụng cho từng trang
1. **Cầu Hiền Lương và Kỳ đài (`StoryZoneView`)**: làm đúng mục 2.
2. **Tượng đài, Nhà liên hợp (`PlaceView`)**: cùng khung mục 2. Thẻ trái: breadcrumb, hàng tiêu đề, khung ảnh, thanh thuyết minh, "Lịch sử hình thành", "Đọc tiếp", nguồn. Panel 1 đổi tiêu đề thành "Điểm nổi bật" (hoặc nhãn đang có trong dữ liệu), cùng kiểu tab và danh sách. Panel 2 giống hệt.
3. **Khung chat mở (`ChatDock.tsx`)**: panel `--panel`, bong bóng trợ lý `--panel-row-active` chữ `--on-panel`, bong bóng khách `--brass-tab` chữ `--ink`, nguồn trích dạng `--panel-chip`. Ô nhập giống mục 2.6.
4. **Nhà trưng bày (`Museum.tsx`, `hall.css`, `museum-topics.css`)**: giữ ảnh phòng và điểm bấm. Dải chủ đề thành panel phẳng. Trang chủ đề/hiện vật dùng bố cục hai cột mục 2.
5. **Màn chào (`MuseumIntro.tsx`)**: thanh trên như 2.3, nền `--bg-page`, nhân vật bên trái, tiêu đề serif, nút chính `--brass-tab`.
6. **Đăng nhập, Vé của tôi, Hồ sơ, Thanh toán demo, Quản trị**: chuyển `workspace.css` sang token. Header như thanh trên, thẻ `--surface`, nút chính `--brass-tab`, bảng kẻ `--line`, tab theo kiểu mục 2.5. Ô nhập có hover (viền đậm hơn) và focus rõ; lỗi có tương phản đủ.
7. **Hộp thoại, lightbox, modal** (`VisitDialog`, `Lightbox`, `common.tsx`): nền `--surface-raised`, tiêu đề serif, backdrop `#0c282cb3`, nút đóng có hover; giữ bẫy focus và Esc.
8. **Bản đồ tổng quan**: không sửa (mục 0.3).

## 8. Điện thoại (≤ 600px) và màn hẹp
- 601–1023px: cột phải xuống dưới cột trái, hai panel đặt cạnh nhau nếu đủ rộng ≥ 720px, không thì xếp dọc.
- ≤ 600px: thanh trên gồm ←, tên khu rút gọn, "VI", "⋯" (menu chứa các icon còn lại). Thứ tự: thẻ nội dung (thanh thuyết minh nằm trong thẻ) → "Tư liệu tham quan" → chú bộ đội. Nút nổi "Hỏi chú bộ đội" ở góc dưới mở `ChatDock` toàn màn hình.
- Vùng bấm ≥ 44×44px (tăng vùng bấm bằng padding/pseudo-element, giữ kích thước hiển thị). Không cuộn ngang ở 360px; thanh tab được cuộn ngang bên trong nếu chật.

## 9. Ràng buộc
- Không đổi API, route, dữ liệu backend, logic audio, chat RAG, vé. Giữ toàn bộ `aria-*`, role, điều hướng bàn phím. Test cũ phải qua; test chỉ kiểm tra class CSS cũ thì cập nhật selector, không xoá.
- Giữ vi/en/zh; chữ mới vào `i18n.tsx`, đúng chính tả, NFC.
- Tôn trọng `prefers-reduced-motion`. Không nháy trắng hay nhảy bố cục khi tải trang.
- Xoá CSS chết sau khi chuyển; không để hai hệ màu song song (trừ CSS trang bản đồ, giữ nguyên).

## 10. Kiểm tra trước khi xong
1. `npx tsc --noEmit`, `npx vitest run`, `npm run build` đều qua (kể cả test contrast, NFC, hover/focus).
2. Chạy `./run.sh`; dùng Playwright chụp **1344×756** (đúng khung ảnh mẫu), 1440×900 và 390×844 cho: màn chào, 4 khu, nhà trưng bày, một trang chủ đề, khung chat mở, đăng nhập, vé của tôi, quản trị. Lưu vào `docs/ui-mau/screenshots/`, ảnh trạng thái hover vào `docs/ui-mau/screenshots/hover/`.
3. **So với ảnh mẫu bằng số**: ghép ảnh Cầu Hiền Lương 1344×756 cạnh ảnh mẫu thành `docs/ui-mau/screenshots/so-sanh.png`. Dùng Pillow đo lại các vùng ở mục 2 (nền, thẻ, khung ảnh, thanh thuyết minh, panel, tab đang chọn, dòng đang chọn, ô hỏi): sai lệch màu mỗi kênh ≤ 8; vị trí và kích thước các khối chính lệch ≤ 8px. Ghi bảng đo vào báo cáo.
4. `grep` lần cuối: không còn `Georgia|Inter|Segoe` ngoài `design-tokens.css`; không mã màu cứng mới trong CSS component; không `font-size` dưới 12px; không còn `data-theme`/`ThemeToggle` trong giao diện.
5. Mọi ảnh tư liệu có `alt`, `caption`, `source`; đã có `docs/ui-mau/ANH_TU_LIEU.md`.
6. Báo cáo ngắn: chỗ chưa khớp mẫu hoặc chủ ý khác (ít nhất: chữ tối thiểu 12px, chữ thời gian trên thanh thuyết minh dùng nâu đậm thay kem, chính tả đã sửa so với ảnh), kích thước bundle font, số test trước/sau, file nào của trang bản đồ buộc phải chạm (nếu có).

## 11. Lưu thay đổi
- Chỉ sửa file trong workspace hiện tại. Không tự commit, không mở PR, không merge, không push.
- Nếu người dùng yêu cầu commit: chia nhỏ theo phần (token → font → hover → khung chung → 4 khu → chat → nhà trưng bày → workspace → mobile), message tiếng Việt, tên tác giả theo cấu hình sẵn của repo. **Không** thêm `Co-Authored-By`, `Claude-Session`, "Generated with Claude Code" hay chữ ký AI nào.
