# Tư liệu tham khảo – Di tích Đôi bờ Hiền Lương – Bến Hải

Ngày tra cứu: 24/11/2026. Mục đích: bổ sung nguồn kiểm chứng cho chatbot RAG, nội dung thuyết minh và bản đồ tương tác.

## Cấu trúc

| Thư mục | Phạm vi |
|---|---|
| 01_cau_hien_luong_song_ben_hai | Lịch sử cầu, màu sơn, giới tuyến, phục dựng |
| 02_ky_dai_hien_luong | Cột cờ, lá cờ, ý nghĩa biểu tượng |
| 03_nha_trung_bay | Không gian, hiện vật, sách và hồ sơ Hiệp định Genève |
| 04_ben_do | Các bến đò A, B, C, Thượng Đông, Dục Đức |
| 05_tuong_dai_khat_vong_thong_nhat | Kiến trúc, hình tượng, ý nghĩa đoàn tụ |
| 00_tu_lieu_chung | Văn bản pháp lý, hồ sơ tổng quan |

Đây là cấu trúc đề xuất do chưa thấy các thư mục dự án hiện hữu trong workspace. Các tệp Markdown là danh mục nguồn và ghi chú nghiên cứu được diễn giải, không phải bản sao nguyên văn tài liệu gốc. Liên kết PDF giúp tải bản gốc khi cần; không coi tài liệu chưa tải được là đã nhập.

## Cách bổ sung vào RAG

1. Tải các bản gốc theo liên kết ở từng thư mục; với trang web, lưu phiên bản có ngày truy cập nếu quyền sử dụng cho phép.
2. Kiểm tra OCR, trang, tên tác giả, cơ quan công bố và thời điểm xuất bản.
3. Gắn mỗi đoạn với `source_url`, `source_title`, `publisher`, `area_id`, `page_or_section`, `accessed_at`, `verification_status`.
4. Chỉ nhập đoạn đã xác minh vào chỉ mục chính; giữ riêng nội dung mâu thuẫn để rà soát.
5. Không suy đoán mã hiện vật, vị trí GPS, kích thước hay tình trạng trưng bày hiện thời.

## Điểm cần đối chiếu tại thực địa

- Vị trí nhà trưng bày: hồ sơ Cục Di sản văn hóa mô tả bờ Nam, bài ảnh của VOV5 năm 2025 mô tả bờ Bắc. Cần xác nhận hiện trạng và phân biệt các giai đoạn.
- Chiều cao cột cờ: cần phân biệt cột cờ lịch sử năm 1962, thân cột trong hồ sơ di tích và công trình phục dựng hiện nay; không gộp số liệu.
- Kích thước cầu: phân biệt cầu năm 1952 với công trình phục dựng. 
- Bến đò: không đồng nhất một điểm tham quan trên bản đồ với toàn bộ các bến A, B, C, Thượng Đông và Dục Đức.
- Kiểm kê hiện vật: con số 53 phản ánh mô tả của nguồn, không phải kiểm kê cập nhật tại thời điểm tra cứu.

## Thứ tự ưu tiên lấy tài liệu gốc

1. Quyết định 756/QĐ-TTg ngày 14/04/2025 (PDF).
2. Hai hồ sơ Hiệp định đình chỉ chiến sự ở Việt Nam tại CSDL Điều ước quốc tế, mã HB4524 và NB837 (bản gốc và bản dịch không chính thức theo danh mục).
3. Bài nghiên cứu của Phan Tuấn Dũng năm 2020 (PDF).
4. Hồ sơ di tích của Cục Di sản văn hóa.
5. Cổng du lịch quốc gia và Quảng Trị; bài ảnh hiện vật VOV5.

Chỉ sử dụng ảnh trong sản phẩm theo điều kiện cấp phép tương ứng. Cần xin bản kiểm kê, thuyết minh chính thức và ảnh được phép sử dụng từ đơn vị quản lý di tích để tăng độ chính xác.
