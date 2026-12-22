# Checklist Nghiệm thu Người dùng (UAT — Tầng 4 V-Model)

Tài liệu theo dõi kết quả kiểm thử nghiệm thu (`Acceptance Testing`) cho 2 đợt:
1. **Đợt 1 (Môi trường Local / Docker Compose):** Đã hoàn tất nghiệm thu ngày 20/12/2026 (`13/13 Đạt`, xem chi tiết mục 11.3 trong [DAC_TA_YEU_CAU.md](../../DAC_TA_YEU_CAU.md)).
2. **Đợt 2 (Go-Live trên VPS Production HTTPS):** Thực hiện ngay sau khi kết nối GitHub Actions với VPS theo [KE_HOACH_TRIEN_KHAI_CICD_VPS.md](../KE_HOACH_TRIEN_KHAI_CICD_VPS.md).

---

## 1. Bảng kịch bản nghiệm thu chức năng & phi chức năng

| Mã | Vai trò | Kịch bản nghiệm thu | Tiêu chí đạt | Đợt 1 (Local/Docker) | Đợt 2 (VPS HTTPS) |
|---|---|---|---|---|---|
| **AC-01** | Hệ thống | Triển khai bằng Docker Compose và gọi `/mg/api/health` | Trả `200`, đủ 1.007 đoạn tư liệu, chỉ mục hybrid & TTS sẵn sàng | [x] Đạt | [ ] Chờ Go-Live |
| **AC-02** | Khách | Đăng ký → đặt vé → thanh toán QR thử → vào bảo tàng | Đơn chuyển `pending → paid`, đồng hồ chỉ chạy khi vào | [x] Đạt | [ ] Chờ Go-Live |
| **AC-03** | Khách | Vào bảo tàng khi chưa có lượt hợp lệ | Chuyển về `/tickets?reason=no-pass`; API nội dung trả `403` | [x] Đạt | [ ] Chờ Go-Live |
| **AC-04** | Khách | Hết giờ phiên tham quan (bật/tắt tự dùng lượt kế tiếp) | Tự nối lượt khi bật & còn lượt; hết lượt về `/tickets?reason=expired` | [x] Đạt | [ ] Chờ Go-Live |
| **AC-05** | Khách | Mở đủ 6 khu, 4 gian Nhà trưng bày, dùng phím mũi tên & Back/Forward | Hiển thị đúng nội dung, ảnh, nguồn và đường dẫn hash | [x] Đạt | [ ] Chờ Go-Live |
| **AC-06** | Khách | Nghe thuyết minh 3 ngôn ngữ (VI / EN / ZH) | Phát audio hợp lệ, tối đa 1 giọng cùng lúc, dừng khi rời khu | [x] Đạt | [ ] Chờ Go-Live |
| **AC-07** | Khách | Hỏi trợ lý AI câu trong kho, câu ngoài kho và câu nối tiếp | Có nguồn/ảnh đúng; từ chối câu ngoài kho; hiểu ngữ cảnh nối tiếp | [x] Đạt | [ ] Chờ Go-Live |
| **AC-08** | Khách | Ngắt kết nối/mô phỏng lỗi LLM rồi đặt câu hỏi | Hiển thị các đoạn tư liệu trích xuất kèm nguồn và nút *Thử lại* | [x] Đạt | [ ] Chờ Go-Live |
| **AC-09** | Quản trị | Soát cùng một mã vé 2 lần | Lần 1 thành công (`checked_in`); lần 2 từ chối (`409`) | [x] Đạt | [ ] Chờ Go-Live |
| **AC-10** | Bảo mật | Khách thường truy cập `/admin` và gọi API quản trị | UI chặn quyền; toàn bộ API quản trị trả `403` | [x] Đạt | [ ] Chờ Go-Live |
| **AC-11** | Quản trị | Đổi giá vé khi đã có đơn cũ | Đơn cũ giữ giá cũ; đơn mới áp dụng giá mới | [x] Đạt | [ ] Chờ Go-Live |
| **AC-12** | Quản trị | Xuất bản nội dung lịch sử không gắn tư liệu đã xác minh | Bị từ chối (`422` + cảnh báo UI) | [x] Đạt | [ ] Chờ Go-Live |
| **AC-13** | Tương thích | Mở trên điện thoại (390×844) & desktop, thao tác bằng bàn phím | 0 lỗi cuộn ngang, điều hướng `Tab`/`Esc` hoạt động đầy đủ | [x] Đạt | [ ] Chờ Go-Live |

---

## 2. Hạng mục nghiệm thu bổ sung bắt buộc trên VPS Production (HTTPS)

- [ ] **Chứng chỉ SSL tự động (Caddy):** Truy cập `https://<ten-mien>` hợp lệ, tự động chuyển hướng từ HTTP sang HTTPS.
- [ ] **Camera quét mã QR trên điện thoại (`QrCamera.tsx`):** Trình duyệt cấp quyền camera bình thường qua HTTPS.
- [ ] **Micro đặt câu hỏi bằng giọng nói:** Trình duyệt cấp quyền micro và nhận diện giọng nói hoạt động.
- [ ] **SSE Chat Streaming qua Caddy:** Câu trả lời trợ lý AI hiển thị mượt theo từng đoạn (không bị đệm/treo).
- [ ] **Bảo toàn dữ liệu sau deploy lại:** Chạy lại `cd.yml`, dữ liệu tài khoản, đơn vé và lịch sử trong volume PostgreSQL (`postgres_data`) vẫn giữ nguyên.
