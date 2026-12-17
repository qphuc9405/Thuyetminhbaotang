# Công cụ lẻ

Các script chạy tay, không thuộc luồng `run.sh`. Chạy từ gốc repo bằng `.venv/bin/python`.

| Script | Việc làm | Cách chạy |
|---|---|---|
| `package_handover.py` | Đóng gói ZIP bàn giao: file Git đang theo dõi, kho RAG đang dùng, model E5/Piper và manifest SHA-256. Không kèm `.env`, dữ liệu khách hay MongoDB | `.venv/bin/python tools/package_handover.py --output <file.zip>` |
| `publish_knowledge.py` | Xuất bản sao kho chỉ gồm tư liệu (đã bỏ dữ liệu chat/tài khoản) vào `museum-guide/data/published/` cho người tải từ GitHub | `.venv/bin/python tools/publish_knowledge.py [--source <db>]` |
| `hall_background/clean.py` | Làm sạch ảnh mẫu nhà trưng bày: cắt thanh đáy, xoá nhãn, ghim, nhân vật vẽ sẵn | `python3 tools/hall_background/clean.py <ảnh-mẫu> <thư-mục-ra>` |
| `museum_room/clean_room.py` | Làm sạch ảnh phòng 4 chủ đề | `python3 tools/museum_room/clean_room.py <vào> <thư-mục-ra>` |
| `museum_room/clean_geneva.py` | Biến ảnh mockup trang Hiệp định thành ảnh cảnh nền | `python3 tools/museum_room/clean_geneva.py <vào> <ra>` |

Ba script ảnh cần `opencv-python` và `numpy`; `clean_room.py` cần thêm `Pillow`.
