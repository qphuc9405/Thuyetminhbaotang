# Bàn giao phiên làm việc

Nhánh làm việc là `feature/offline-ai-rag`. Backend đang triển khai nằm ở `museum-guide/backend/`, frontend đang dùng nằm ở `frontend/`.

## Trạng thái đã lưu

- RAG offline dùng Ollama cục bộ, BM25, E5/Chroma và tùy chọn BGE reranker. Lệnh vận hành nằm trong `README.md`.
- Trang tham quan Vĩ tuyến 17 dùng bố cục một viewport. Thuyết minh, tư liệu, câu chuyện và hỏi đáp mở bảng nổi. Tuyến tham quan chi tiết giữ đường dẫn hiện có.
- CLI Import Knowledge Base hỗ trợ PDF, DOCX, TXT, Markdown và JSON. Tài liệu mới chờ duyệt trước khi được truy xuất. Mọi thao tác ghi của CLI có sao lưu trước giao dịch.
- Chạy rebuild kho gốc sẽ xuất một bộ SQLite và JSON vào thư mục riêng. `./run.sh --build` chỉ đồng bộ chỉ mục rồi khởi động ứng dụng.

## Tiếp tục

- Đọc `docs/huong-dan/KNOWLEDGE_IMPORT_GUIDE.md` trước khi nạp tài liệu thật. Dùng bản SQLite làm việc dưới `museum-guide/data/imports/`, duyệt nguồn, đồng bộ chỉ mục rồi khởi động lại FastAPI.
- Kho SQLite gốc và các JSON biên soạn trong repository vẫn là bản đã phát hành. Các phép thử import, OCR, rút nguồn và rollback được thực hiện trên bản sao. Model, Chroma, backup, `.env` và dữ liệu thử cục bộ được quản lý riêng theo hướng dẫn.
- Nếu cần kiểm tra lại toàn bộ, chạy `./run.sh run-tests` từ thư mục gốc. Kết quả của mốc này là 137 bài kiểm thử backend, 15 bài kiểm thử frontend và build frontend đạt.
