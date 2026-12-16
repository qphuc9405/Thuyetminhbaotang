# Bản cập nhật bảo tàng Vĩ tuyến 17

Bản này đóng gói hướng dẫn viên Qwen3 chạy trên Ollama, truy xuất tư liệu theo khu và theo câu hỏi nối tiếp, giọng đọc Piper và kho gồm 198 đoạn Việt, Anh, Trung cùng 55 ảnh và sơ đồ. Danh mục nguồn, tác giả và giấy phép ảnh nằm trong `kho_bao_tang_vi_tuyen_17/DANH_MUC_NGUON.md`.

## Chạy trên repo đã cài đặt

Dừng phiên web cũ trước khi chạy. Từ thư mục gốc của repo:

```bash
bash kho_bao_tang_vi_tuyen_17/chay_kho_moi.sh
```

Script dùng model Ollama `qwen3:4b-instruct-2507-q4_K_M`, MongoDB theo cấu hình hiện tại và kho mới trong thư mục kèm theo. Thêm `--sparse` để thử với tìm kiếm từ khóa khi chưa có E5. Các thư viện, model, dữ liệu vận hành, tài khoản và tệp cấu hình bí mật nằm ngoài bản cập nhật.

Repo gốc cung cấp phần tài nguyên giao diện và kho cũ. Với bản tải mới, clone repo GitHub rồi cài phụ thuộc theo README chính trước khi chạy kho mới.

## Kiểm thử

```bash
.venv/bin/python tools/kiem_thu_bao_tang_qwen_chroma.py \
  --archive kho_bao_tang_vi_tuyen_17/kho-moi \
  --report /tmp/ket_qua_bao_tang.json
```

Trên laptop với Chroma/E5 và Qwen thật, truy xuất đạt 9/9. Tám câu có tư liệu đều đạt kiểm tra dữ kiện và trích dẫn khi chạy RAG. Câu về cột cờ năm 1967 chưa có đoạn trả lời trực tiếp. Lượt đối chứng chỉ cấp một đoạn cho câu cầu năm 1928 thiếu trích dẫn, dù vẫn nêu đúng năm.
