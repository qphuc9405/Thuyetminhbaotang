# Prompt cho Claude Code: làm lại màn hình đăng nhập / đăng ký

> Cách dùng: mở Claude Code trong repo `thuyetminhbaotang` (nhánh main mới nhất), dán toàn bộ phần dưới đường kẻ. Nếu được, kéo thả kèm 5 ảnh mockup trong thư mục này (`desk-dang-nhap.png`, `desk-dang-ky.png`, `tablet-dang-nhap.png`, `mob-dang-nhap.png`, `mob-dang-ky.png`) và file `mockup-dang-nhap.html` để Claude nhìn đúng thiết kế.

---

## Bối cảnh

Màn `/login`, `/register` và đăng nhập quản trị (`/admin` khi chưa đăng nhập) đều render bởi `frontend/src/AuthView.tsx` (props `register`, `admin`), style nằm trong `frontend/src/workspace.css` (các class `.auth-scene`, `.auth-story`, `.auth-form-side`, `.auth-card`, `.auth-facts`, `.auth-coordinate`, `.auth-admin-link`, `.auth-switch`, `.demo-footnote`, và phần `@media(max-width:760px)`).

Hiện tại: panel xanh đậm bên trái chỉ có chữ, form bên phải trên nền trắng ngà, quá nhiều khoảng trống, trên mobile chỉ là xếp chồng đơn giản.

Mục tiêu: làm lại **giao diện** theo mockup đính kèm. **Không đổi logic**: giữ nguyên `submit`, kiểm tra mật khẩu ≥ 10 ký tự, kiểm tra nhập lại, gọi `portal('/account/login' | '/account/register')`, `go(admin ? '/admin' : next)`, `safeNext`. Không thêm chức năng backend mới (không có "Quên mật khẩu", không đăng nhập mạng xã hội).

## 1. Ảnh nền toàn cảnh

Tạo `frontend/public/login-overview.jpg` từ `frontend/public/home-map-clean-toolbar.png` (bản đồ phối cảnh toàn khu di tích ở trang chủ). Ảnh gốc có chữ tiêu đề ở góc trên trái và thanh công cụ ở dưới, nên cần cắt và che:

```python
# chạy từ gốc repo: .venv/bin/python - <<'EOF'
from PIL import Image, ImageFilter, ImageDraw
im = Image.open('frontend/public/home-map-clean-toolbar.png').convert('RGB').crop((0, 0, 1672, 832))  # bỏ thanh công cụ dưới
reg = im.crop((0, 120, 480, 240)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(14))
mask = Image.new('L', (480, 120), 255); d = ImageDraw.Draw(mask)
for i in range(20): d.rectangle((460 + i, 0, 480, 120), fill=255 - i * 12)
im.paste(reg, (0, 0), mask)  # che chữ "VĨ TUYẾN 17" có sẵn trong ảnh
im.save('frontend/public/login-overview.jpg', quality=86)
EOF
```

Kiểm tra ảnh kết quả không còn chữ ở góc trên trái và không còn thanh công cụ ở đáy. Ảnh này khoảng 1672×832, dung lượng nên dưới 400 KB.

## 2. Bố cục theo 3 kích thước

Màu giữ đúng nhận diện hiện có: xanh đậm `#0f2e24` / `#1a4b37`, vàng `#d4b46e`, giấy ngà `#fbf8f0`, chữ `#17382f`. Tiêu đề dùng Georgia (serif), còn lại Inter / Segoe UI.

**Desktop (≥ 1024px), xem `desk-dang-nhap.png`, `desk-dang-ky.png`**
- Ảnh nền phủ kín màn (`background: url(/login-overview.jpg) 62% 45% / cover`), lớp phủ: `linear-gradient(90deg, #0c2a20f0 0%, #0f3226c7 28%, #0f322640 50%, #0f322626 70%, #0f322659 100%)` cộng thêm một lớp tối nhẹ ở trên và dưới.
- Thanh trên cùng: logo (ô vuông bo góc viền vàng có icon `Landmark` + "Vĩ tuyến 17" / "DI SẢN SỐ"), bên phải là chip "Cổng quản trị" dạng pill mờ (thay link chữ nhỏ hiện tại; ở chế độ admin chip đổi thành "Dành cho khách tham quan" trỏ về `/login`). Mockup có chip "VI" nhưng màn này chưa có i18n nên **bỏ chip ngôn ngữ**.
- Cột trái (khoảng 55%), canh đáy: eyebrow "— HIỀN LƯƠNG – BẾN HẢI", tiêu đề 3 dòng "Một hành trình. / Những câu chuyện / *còn mãi.*" (dòng cuối nghiêng màu vàng, `white-space: nowrap`, cỡ `clamp(40px, 4.3vw, 70px)`), đoạn mô tả, 3 thẻ kính mờ (`backdrop-filter: blur`): "5 khu di tích", "Thuyết minh: Tiếng Việt · English · 中文", "Vé điện tử: Mỗi lượt 5 phút", và dòng chú thích ảnh nhỏ.
- Cột phải: thẻ form nền ngà, bo 28px, rộng tối đa 440px, đổ bóng sâu, có vạch vàng mảnh ở mép trên.

**Tablet (640–1023px), xem `tablet-dang-nhap.png`**
- Ảnh chỉ chiếm phần đầu trang (cao `min(56vh, 560px)`), lớp phủ dọc tối dần xuống dưới; chữ tiêu đề và mô tả canh giữa, ẩn 3 thẻ kính và chú thích ảnh.
- Thẻ form rộng tối đa 520px, canh giữa, kéo lên đè mép ảnh khoảng 90px. Nền phần dưới là màu ngà.
- Dưới thẻ: 3 chip nhỏ "5 khu di tích", "Thuyết minh vi · en · zh", "Mỗi lượt 5 phút".

**Điện thoại (< 640px), xem `mob-dang-nhap.png`, `mob-dang-ky.png`**
- Ảnh cao 300px, tiêu đề 34px canh trái, ẩn đoạn mô tả. Chip "Cổng quản trị" chỉ còn icon (giữ `aria-label`).
- Thẻ form thành bottom sheet: rộng hết màn, bo 28px hai góc trên, có thanh kéo nhỏ màu xám ở giữa mép trên (thay vạch vàng), kéo lên đè ảnh khoảng 34px.
- Ô nhập cao 52px, `font-size: 16px` để iOS không tự phóng to. Tôn trọng `env(safe-area-inset-top)`.
- Không được có cuộn ngang ở 360px.

## 3. Thẻ form

- **Tab Đăng nhập / Tạo tài khoản** dạng segmented control (nền `#ece8db`, viên trắng trượt sang). Tab là **link** sang `/login?next=…` và `/register?next=…` (giữ `next`), không phải state cục bộ, vì route quyết định chế độ. Ở chế độ admin **ẩn tab** (không cho đăng ký admin công khai).
- Tiêu đề: đăng nhập "Chào mừng trở lại", đăng ký "Bắt đầu hành trình", admin giữ "Đăng nhập quản trị". Mô tả tương ứng như mockup.
- Ô nhập có icon bên trái (`Mail`, `LockKeyhole`, `Check` của lucide-react), nền `#f3f0e6`, khi focus nền trắng + viền `#2f6a4f` + vòng sáng nhẹ.
- Ô mật khẩu có nút con mắt (`Eye`/`EyeOff`) bật/tắt hiện mật khẩu, `type="button"`, `aria-label="Hiện mật khẩu"`/`"Ẩn mật khẩu"`.
- Khi đăng ký: thêm gợi ý "Ít nhất 10 ký tự" ở bên phải nhãn, thanh độ dài 4 vạch dưới ô (tính theo độ dài, ví dụ 3/6/10/14 ký tự), và ô "Nhập lại mật khẩu".
- Khi đăng nhập: dòng gợi ý "Không chia sẻ mật khẩu với người khác." có icon `Info`.
- Nút chính cao 52px, gradient xanh, có `ArrowRight`; khi `busy` hiện "Đang xử lý…".
- Dưới nút: "Lần đầu đến đây? Tạo tài khoản" / "Đã có tài khoản? Đăng nhập" (gạch chân vàng). Ẩn ở chế độ admin.
- Vạch ngăn, rồi dòng nhỏ có icon khiên: "Thanh toán và thời lượng vé đang ở chế độ mô phỏng".
- Lỗi vẫn hiển thị bằng `<p className="ws-error" role="alert">` phía trên form.

## 4. Ràng buộc với test hiện có (`frontend/src/__tests__/entry.test.tsx`)

- `getByLabelText('Email')` và `getByLabelText('Mật khẩu')` phải còn tìm được input. Nếu thêm chữ "Ít nhất 10 ký tự" hay nút con mắt, **đừng đặt chúng bên trong `<label>`** làm thay đổi tên nhãn; dùng `<label htmlFor>` + `id` riêng cho input, phần gợi ý để ngoài label (hoặc nối bằng `aria-describedby`).
- Tiêu đề admin phải còn đúng "Đăng nhập quản trị" (role heading).
- Ở chế độ admin không có link "Đăng ký ngay" hay bất kỳ link đăng ký nào.
- Nếu bạn đổi chữ link "Đăng ký ngay" thành "Tạo tài khoản", cập nhật test cho khớp và thêm 1 test: ở chế độ admin không có tab "Tạo tài khoản".

## 5. Phạm vi

- Chỉ sửa `frontend/src/AuthView.tsx`, phần `.auth-*` trong `frontend/src/workspace.css` (có thể tách ra `frontend/src/auth.css` rồi import trong AuthView), thêm `frontend/public/login-overview.jpg`, và test nếu cần.
- Không sửa backend, `SiteEntry.tsx`, `visitPortalApi.ts`, hay các trang vé/hồ sơ/quản trị khác.
- Không đụng code legacy (`backend/` ở gốc, `museum-guide/frontend/`).
- Tôn trọng `prefers-reduced-motion` (tắt transition của viên tab).

## 6. Kiểm tra

1. `cd frontend && npx vitest run src/__tests__/entry.test.tsx` rồi `npx vitest run`.
2. `npm run build` (đây cũng là bước kiểm tra TypeScript).
3. Chạy `./run.sh run-online`, mở `/login`, `/register`, `/admin` (khi chưa đăng nhập) ở 1440×900, 820×1180, 390×844, 360×740; so với ảnh mockup; xác nhận không cuộn ngang, chữ tiêu đề đọc rõ trên ảnh, và đăng nhập / đăng ký vẫn chạy.
4. Không tự commit/push; tôi sẽ tự commit.
