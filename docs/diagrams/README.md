# Sơ đồ Kiến trúc & Kiểm thử phục vụ Báo cáo

Thư mục này lưu trữ các sơ đồ kiến trúc, quy trình kiểm thử và triển khai ở định dạng ảnh chất lượng cao (`.png`) cùng mã nguồn tạo sơ đồ (`.mmd`, `.py`) để dễ dàng chèn vào báo cáo Word/LaTeX/Slide và cập nhật lại khi cần.

| Sơ đồ | Ảnh xuất bản | Nguồn chỉnh sửa | Mục đích sử dụng |
|---|---|---|---|
| **Kiến trúc kiểm thử V-Model & CI/CD** | [v_model_architecture.png](v_model_architecture.png) | [v_model_architecture.mmd](v_model_architecture.mmd) · [generate_v_model_diagram.py](generate_v_model_diagram.py) | Trình bày mô hình kiểm thử 4 tầng (Unit → Integration → System → Acceptance) gắn với CI/CD trong báo cáo CNPM |
| **Kiến trúc ứng dụng Web theo MVC** | [mvc_architecture.png](mvc_architecture.png) | [mvc_architecture.drawio](mvc_architecture.drawio) · [generate_mvc_diagram.py](generate_mvc_diagram.py) | Trình bày tổ chức Controller (FastAPI) – View (React SPA) – Model (RAG/Services + SQLite/MongoDB) theo chuẩn Web MVC của Ian Sommerville |

## Cách tái tạo ảnh PNG khi cập nhật nội dung

```bash
.venv/bin/python docs/diagrams/generate_v_model_diagram.py
.venv/bin/python docs/diagrams/generate_mvc_diagram.py
```
