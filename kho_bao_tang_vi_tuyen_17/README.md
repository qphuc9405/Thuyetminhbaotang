# Kho tư liệu Vĩ tuyến 17

Gói thay kho dữ liệu lịch sử của Thuyetminhbaotang, cập nhật 16/12/2026. Có 66 mục biên soạn với 198 đoạn Việt–Anh–Trung, danh mục 35 nguồn chữ, 20 mốc thời gian, 24 mục thuyết minh theo chủ đề trong Nhà trưng bày, 52 ảnh/bản đồ và 3 sơ đồ tự soạn. Năm khu có dữ liệu mới là Cầu Hiền Lương, Kỳ đài, Nhà trưng bày, Tượng đài và Nhà Liên hợp.

## Chạy trên Ubuntu

Gói dùng với repo đã cài phụ thuộc và chạy được trước đó. Dừng phiên web cũ bằng Ctrl+C, giữ MongoDB đang chạy, rồi thực hiện:

```bash
mkdir -p ~/Projects
unzip ~/Downloads/kho_bao_tang_vi_tuyen_17.zip -d ~/Projects
cd ~/Projects/Thuyetminhbaotang
bash ../kho_bao_tang_vi_tuyen_17/chay_kho_moi.sh
```

Mở lại http://localhost:5173 hoặc địa chỉ hiện trong terminal, tải lại trang rồi thử câu “Vì sao cầu Hiền Lương có hai màu?” trong đúng mục cây cầu hai màu. Có thể kiểm tra nhanh qua `curl -fsS http://127.0.0.1:8077/api/health`. Kỳ vọng 198 đoạn và 55 tài nguyên hình. Cổng có thể khác nếu bạn đã đặt `MG_PORT`.

Script lọc toàn bộ nguồn đang phục vụ bằng cách trỏ backend sang SQLite và thư mục JSON riêng. Lần đầu, nó dựng Chroma riêng từ E5 đã cài trên máy. Khi thiếu E5 hoặc muốn thử ngay bằng truy xuất từ khóa, chạy cùng lệnh với tham số `--sparse`. Qwen3 chạy trong Ollama cục bộ và Piper phát âm thanh. `CHAT_MODE=rag_reference` dùng bản vá đã có trong cuộc làm việc trước. Repo chưa có bản vá vẫn đọc được kho mới, còn chế độ hội thoại sẽ theo phiên bản backend hiện có.

Các phần tổng quan tĩnh và lời đọc trang chủ trong frontend cũng được cập nhật. Lời giới thiệu mới dùng Piper cho cả ba ngôn ngữ. Gói giữ nền trang trí, mô hình người hướng dẫn, ảnh dàn cảnh để định vị điểm chạm và video mở đầu. Các clip mở đầu là tài sản giao diện ngoài kho. Những QR cũ trỏ vào mục không được chuyển tiếp có thể cần in lại; danh sách đường dẫn mới có trong `content/build-report.json`.

## Quay lại kho cũ

Dừng web, rồi chạy từ thư mục repo:

```bash
bash ../kho_bao_tang_vi_tuyen_17/chay_kho_moi.sh --restore-ui
bash run.sh run-offline
```

Tham số đầu phục hồi bản sao chính xác của các tệp frontend trước khi nạp kho. Thư mục bản sao là `.bao_tang_kho_moi_v1/` ở gốc repo. Nếu đã sửa tiếp một trong các tệp đó, công cụ báo đường dẫn bản sao để hợp nhất thủ công. SQLite, Chroma, `.env`, tài khoản, vé và cache cũ không bị xóa. Nếu trước đó bạn bật Qwen3/RAG bằng biến môi trường trên dòng lệnh, dùng lại lệnh khởi động cũ ở bước cuối.

## Nguồn và sửa dữ liệu

- `NOI_DUNG_BIEN_SOAN.md` chứa toàn bộ bản đọc tiếng Việt, phân theo khu.
- `DANH_MUC_NGUON.md` liệt kê nguồn văn kiện, hồ sơ di tích, báo chí, ảnh và giấy phép. Chú thích ảnh trên web chứa tác giả và giấy phép; khi đưa web lên máy chủ, nên công bố kèm danh mục hoặc quy chiếu trang ảnh gốc.
- `content/cards.tsv` là nội dung biên soạn. `content/sources.tsv` là nguồn chữ, `content/images.json` là hồ sơ ảnh. Khi đã chỉnh sửa, dựng lại bằng `~/Projects/Thuyetminhbaotang/.venv/bin/python ./build_kho.py ~/Projects/Thuyetminhbaotang`, rồi chạy script khởi động để dựng lại Chroma khi hash SQLite đổi.
- Kho dùng bản tóm lược, không sao chép toàn văn bài báo. Ngày đo, ngày dựng, ngày công bố và ngày phục dựng được giữ riêng khi nguồn cho phép. Hồ sơ trực tuyến mô tả vị trí nhà trưng bày ở các thời điểm khác nhau; kho tránh dùng một mô tả đơn lẻ để khẳng định vị trí hiện tại.
- Ảnh Nhà Liên hợp trên các trang báo được dẫn bằng liên kết gốc. Gói đưa vào khu này hai sơ đồ tự soạn, không dùng ảnh báo chí chưa xác lập quyền tái sử dụng. Ảnh người mẹ vá cờ được gắn chú thích là hiện vật/cảnh tái hiện, không phải ảnh chụp một lần vá cờ trong chiến tranh.

## Phạm vi kiểm thử

Đã kiểm tra toàn vẹn SQLite, khóa tham chiếu, năm API khu, thư viện ảnh và các API câu chuyện, dòng thời gian, tài liệu, chủ đề. Kiểm tra mở được từng ảnh và sinh ảnh thu nhỏ. Đã chạy truy xuất từ khóa cho cả năm khu và xác nhận câu cầu hai màu đưa đúng ngữ cảnh vào request Ollama mô phỏng; chưa chạy E5 hoặc Qwen3 thật trong môi trường kiểm thử. Việc đặt kho lên website thật diễn ra khi bạn chạy script trên laptop.
