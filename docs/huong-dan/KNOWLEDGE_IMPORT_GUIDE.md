# Import Knowledge Base trên Ubuntu

CLI chạy trong `museum-guide/backend/` và dùng cùng `DATABASE_URL`, `EMBEDDING_BACKEND`, `EMBEDDING_PATH` và `VECTOR_DB_PATH` với FastAPI. Tài liệu mới vào SQLite ở trạng thái **chờ kiểm duyệt**. Sau khi duyệt, đồng bộ Chroma và khởi động lại FastAPI để nạp BM25, dense retrieval, ngữ cảnh tham quan và cache trả lời theo dữ liệu mới.

## 1. Chuẩn bị Python, OCR và bản làm việc

Từ thư mục gốc repository, cài môi trường nếu chưa có. OCR và SQLite CLI là các gói hệ thống. Tải gói và model trước khi đưa máy vào môi trường ngoại tuyến.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r museum-guide/backend/requirements.txt
sudo apt install sqlite3 tesseract-ocr tesseract-ocr-vie
tesseract --list-langs
```

Tiếng Việt dùng `vie`. Nếu tài liệu scan có metadata `language` là `en` hoặc `zh`, Tesseract dùng `eng` hoặc `chi_sim`. Cài thêm `tesseract-ocr-eng` hoặc `tesseract-ocr-chi-sim` tương ứng. PDF có text layer đạt yêu cầu, DOCX, TXT, Markdown và JSON không cần Tesseract.

Dừng FastAPI trước khi sửa kho hoặc đồng bộ Chroma. Git hiện theo dõi bản SQLite gốc `museum-guide/data/museum.db`. Hãy đặt tài liệu nội bộ, bản làm việc và Chroma mới trong thư mục đã được Git bỏ qua. Ví dụ chạy một lần từ thư mục gốc:

```bash
install -d -m 700 museum-guide/data/imports
test ! -e museum-guide/data/imports/museum.db &&
  sqlite3 -readonly museum-guide/data/museum.db ".backup museum-guide/data/imports/museum.db"
export DATABASE_URL="sqlite:///$PWD/museum-guide/data/imports/museum.db"
export VECTOR_DB_PATH="$PWD/museum-guide/data/imports/chroma"
export OFFLINE_MODE=true
cd museum-guide/backend
```

Lần đầu trên một thư mục Chroma mới, `reindex` phải nhúng tất cả chunk đủ điều kiện. Các lần sau chỉ đồng bộ chênh lệch. Trong terminal chạy backend, dùng cùng hai biến đường dẫn trên. Có thể cấu hình các đường dẫn tuyệt đối tại `museum-guide/backend/.env` để dùng ổn định qua nhiều phiên.

Nếu chỉ kiểm thử một bản sao, có thể dùng `--db /tmp/sandbox.db` trước tên lệnh. Khi chỉ định `--db`, mặc định CLI dùng Chroma tại `/tmp/sandbox.db.chroma`. Có thể chỉ định riêng bằng `--vector-db /tmp/sandbox-chroma`. Không trỏ một thư mục Chroma vào nhiều kho SQLite. Dữ liệu gốc có các JSON phục vụ tuyến tham quan trong `museum-guide/knowledge_base/`. Bản làm việc tiếp tục dùng các JSON đó thông qua cấu hình `IMAGES_ROOT` hiện có.

## 2. Chuẩn bị hồ sơ tài liệu

Chấp nhận `.pdf`, `.docx`, `.txt`, `.md`, `.markdown`, `.json`. Tệp văn bản và JSON dùng UTF-8. Mỗi tệp chứa một nguồn. CLI giới hạn tệp nguồn ở 64 MiB.

Có thể đặt tệp metadata cạnh tài liệu. Ví dụ `mau.pdf.meta.json` đi cùng `mau.pdf`:

```json
{
  "key": "ban-kiem-ke-mau-2026",
  "title": "Biên bản kiểm kê mẫu",
  "author": "Tổ kiểm kê",
  "publisher": "Kho lưu trữ mẫu",
  "origin": "Hồ sơ nội bộ, bản đã cho phép lưu",
  "url": "https://example.org/ho-so-mau",
  "language": "vi",
  "source_type": "MUSEUM_DESCRIPTION",
  "classification": "primary",
  "document_date": "2026-11-23",
  "zone_id": "museum",
  "topic_id": "topic-1",
  "item_id": "hiep-dinh",
  "first_printed_page": 5
}
```

Các trường là tùy chọn. Tiêu đề, tác giả được lấy từ thuộc tính PDF hoặc DOCX khi có. Nếu tài liệu thiếu tiêu đề, CLI dùng tên tệp hoặc tiêu đề Markdown. Ngôn ngữ được đoán từ nội dung nếu chưa khai báo. `key` là định danh do người quản lý chọn tại lần import đầu tiên, giúp cập nhật đúng nguồn sau khi đổi đường dẫn. Nếu bỏ qua `key`, CLI dùng đường dẫn tệp để nhận biết bản sửa. Bản sao cùng nội dung hoặc URL chính xác được phát hiện và bỏ qua. ID hiển thị dạng `IMP-…`. `url` được lưu để tra cứu xuất xứ và CLI không truy cập URL.

Đặt tài liệu mới theo [mục lục tư liệu](../../museum-guide/research_sources/README.md). `check` và `import` đối chiếu tổ hợp ID với `museum-guide/knowledge_base/zones.json`. Chủ đề và hiện vật cần đi kèm `zone_id`. Hiện vật thuộc một trong bốn chủ đề Nhà trưng bày cần cả `topic_id`. Với hiện vật ở gian khánh tiết hoặc câu chuyện, sự kiện ở cấp khu vực, chỉ dùng `zone_id` và `item_id`. Ví dụ trên chỉ minh họa cấu trúc, dữ liệu thử không phù hợp để đưa vào kho phục vụ khách.

Mẫu tệp JSON độc lập:

```json
{
  "metadata": {
    "key": "vi-du-kiem-thu",
    "title": "Sổ kiểm kê thử nghiệm Aureolin",
    "origin": "Tài liệu mô phỏng",
    "language": "vi"
  },
  "sections": [
    {
      "title": "Vị trí lưu trữ",
      "printed_page": 12,
      "text": "Hiện vật mô phỏng Aureolin có mã BHT-9405 và nằm tại tủ số 47."
    }
  ]
}
```

Có thể dùng `"text": "..."` thay cho `sections`. Nếu có cả metadata nhúng và tệp `.meta.json`, tệp kèm theo được ưu tiên.

- PDF giữ số trang vật lý và bookmark hoặc đề mục nhận diện được. `first_printed_page` ánh xạ số trang in khi toàn bộ tệp đánh số liên tục. Dùng JSON theo từng mục nếu trang in có quy luật phức tạp.
- PDF có text layer đủ chữ, ít ký tự lỗi sẽ dùng text layer. Trang trống không OCR. Trang có nội dung ảnh hoặc text layer không đủ dùng được xử lý bằng Tesseract. Xem `method` và `has_content` của từng trang trong báo cáo.
- DOCX giữ heading, đoạn và bảng. Số trang DOCX phụ thuộc phần mềm dàn trang, vì vậy cần PDF hoặc JSON nếu bắt buộc có số trang. Với Markdown/TXT, CLI giữ heading và đoạn. Ký tự form-feed trong tệp văn bản là mốc ngắt trang do người tạo tệp cung cấp.
- Mặc định chunk tối đa 900 ký tự và nằm trong cùng mục, cùng trang nếu có trang. `--max-chars` nhận 200–2000; dùng cùng giá trị khi kiểm tra và import. Đối chiếu bản gốc trước khi duyệt, nhất là số trang và kết quả OCR.

## 3. Kiểm tra, import, duyệt và đồng bộ

Các lệnh dưới đây chạy từ `museum-guide/backend/`. Thay đường dẫn, ID và từ khóa bằng dữ liệu thật.

```bash
kb() { ../../.venv/bin/python -m app.knowledge_import "$@"; }
kb check /đường/dẫn/mau.pdf /đường/dẫn/ho-so.docx
kb import /đường/dẫn/mau.pdf /đường/dẫn/ho-so.docx --apply
kb status
KB_SOURCE='IMP-thay-bang-id-tu-bao-cao'
KB_BATCH='thay-bang-batch-id'
kb status --source "$KB_SOURCE"
kb status --batch "$KB_BATCH"
```

Dùng ID thật từ báo cáo, ví dụ đặt `KB_SOURCE` rồi chạy:

```bash
kb review "$KB_SOURCE" --status approved --reviewer "Nguyễn Văn A" --note "Đã đối chiếu bản gốc và các trang" --apply
kb reindex --apply
kb indexed "$KB_SOURCE" --query "Từ khóa riêng có trong tài liệu"
```

`check` chỉ đọc. Các lệnh ghi vào SQLite cần `--apply` và tạo backup nhất quán qua SQLite Backup API, trước khi ghi bất kỳ bảng nào. Mặc định backup nằm cạnh CSDL trong thư mục `<tên-db>.kb-backups`. Có thể đặt `--backup-dir /đường/dẫn/backup` trước tên lệnh. Báo cáo có `batch_id`, đường dẫn backup, số nguồn mới/cập nhật, số chunk thêm/tái sử dụng/ngừng dùng. Lô chỉ gồm bản trùng không tạo backup hoặc journal.

`review --status pending` đưa về chờ duyệt. `review --status rejected` từ chối. Tài liệu thay đổi nội dung hoặc metadata quay về trạng thái chờ duyệt. Tài liệu chờ duyệt, bị từ chối, bị rút và chunk cũ bị thay thế được loại khỏi bằng chứng RAG. Tài liệu đã duyệt xuất hiện trong BM25 khi khởi động lại và được đưa vào Chroma khi reindex. Reranker BGE dùng các ứng viên từ index hiện tại khi `RAG_RERANK_ENABLED=true` và model đã có sẵn tại `RERANK_PATH`.

`indexed` trả mã 0 khi nguồn đủ điều kiện, chỉ mục yêu cầu khớp và truy vấn tùy chọn tìm thấy nguồn trong 10 kết quả. Mã 2 báo nguồn còn chờ duyệt, chỉ mục lệch hoặc không có hit phù hợp. Mã 1 báo lỗi xử lý. Với `EMBEDDING_BACKEND=tfidf`, trạng thái chỉ kiểm tra SQLite và lexical, không yêu cầu Chroma.

Nếu đồng bộ Chroma lỗi, dữ liệu SQLite đã commit vẫn còn. Khắc phục lỗi model hoặc thư mục Chroma rồi chạy lại `reindex`. FastAPI chỉ nạp dense index khi manifest khớp SQLite và có thể dùng lexical trong thời gian chờ.

Khởi động lại FastAPI sau khi đồng bộ. Ví dụ từ thư mục gốc, với cùng biến môi trường:

```bash
./run.sh run-offline
curl --get --data-urlencode 'q=Từ khóa riêng có trong tài liệu' http://127.0.0.1:8077/api/search
```

API `/api/search` và `/api/chat` trả ID nguồn, ID chunk, trang PDF hoặc trang in và đề mục khi có. `/api/sources` cho phép tra tác giả, nhà xuất bản và trạng thái kiểm duyệt. Ứng dụng đọc SQLite làm nguồn chuẩn. Chroma có thể làm lại từ SQLite. Kiểm tra egress/model với `./run.sh check` và xem hướng dẫn tài nguyên offline trong README chính.

## 4. Sửa, rút và rollback

Sửa tệp, giữ nguyên `key` hoặc đường dẫn định danh, rồi chạy lại `check` và `import`. ID chunk bất biến nếu nội dung và vị trí trích dẫn không đổi. Chunk cũ bị thay thế vẫn còn trong SQLite để giữ liên kết và phục vụ rollback.

```bash
kb withdraw "$KB_SOURCE" --reviewer "Nguyễn Văn A" --note "Thay phiên bản" --apply
kb status
KB_BATCH='thay-bang-batch-id-can-hoan-tac'
kb rollback "$KB_BATCH" --apply
kb reindex --apply
```

Rút nguồn giữ lại thông tin nguồn, chunk và các quan hệ, đồng thời loại nguồn khỏi kết quả sau reindex và khởi động lại. Rollback tự động hoàn tác **lô gần nhất chưa hoàn tác**, bao gồm lô import, duyệt hoặc rút. Lệnh chỉ khôi phục các nguồn thuộc lô đó, có backup riêng trước khi ghi. Nếu một quan hệ, ảnh, sự kiện hoặc trang mới đang tham chiếu đến dữ liệu mà rollback cần xóa, thao tác dừng và SQLite giữ nguyên. Cần kiểm tra quan hệ trước khi quyết định phương án khôi phục. Nếu lô lỗi trước lúc commit, SQLite tự hoàn tác toàn bộ.

## 5. Dựng lại kho nguyên bản

`./run.sh --build` giờ chỉ đồng bộ index của SQLite đang cấu hình rồi chạy ứng dụng. Để đối chiếu dữ liệu curated từ OCR, ảnh, sự kiện và văn kiện có sẵn, dùng lệnh sau ở thư mục gốc. Đường dẫn đích phải chưa tồn tại.

```bash
.venv/bin/python museum-guide/scripts/build_knowledge_base.py --output museum-guide/data/rebuilds/kho-goc-kiem-tra
```

Kết quả gồm `museum.db`, thư mục `knowledge_base/` và `build_report.json`. Đây là bản dựng riêng từ dữ liệu gốc, không mang theo nguồn nhập riêng, hội thoại hoặc cache runtime của kho đang dùng. Để xem thử, cấu hình một môi trường backend riêng. Xác nhận số nguồn, chunk, sự kiện, quan hệ và toàn bộ dữ liệu riêng trước khi tính đến việc chuyển sang kho khác. Giữ backup SQLite của kho đang dùng và bản sao các JSON biên soạn trước khi thay đổi cấu hình production.
