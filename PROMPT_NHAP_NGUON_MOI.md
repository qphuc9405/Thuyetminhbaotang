# Prompt cho Claude Code: tải, trích và nhập nguồn mới vào RAG

> Dán toàn bộ khung dưới đây vào Claude Code trên máy của bạn. Mở Claude Code ở thư mục gốc repo `thuyetminhbaotang`. Máy cần có mạng, `.venv` đã cài và Tesseract có gói `vie` và `eng` (xem `KNOWLEDGE_IMPORT_GUIDE.md` mục 1).
> Tải danh mục [DANH_MUC_NGUON_MOI.md](DANH_MUC_NGUON_MOI.md) về rồi đặt vào `museum-guide/data/imports/sources-2026-11/`. Prompt sẽ đọc danh mục từ thư mục đó.

---

```text
Bạn đang làm việc trong repo "thuyetminhbaotang". Đây là app thuyết minh di tích Đôi bờ Hiền Lương – Bến Hải.
Chatbot RAG chạy offline. Kho chuẩn là SQLite, chỉ mục là BM25 + E5/Chroma.
Trước khi làm, đọc các file sau:
- KNOWLEDGE_IMPORT_GUIDE.md (quy trình kb check/import/review/reindex/indexed/rollback; bắt buộc làm theo)
- HANDOFF.md, BRIDGE_RAG_TEST_REPORT.md (kết quả mốc và lỗi đã biết)
- museum-guide/research_sources/SOURCES.md và museum-guide/research_sources/README.md (mã nguồn hiện có, cách đặt zone/topic/item)
- museum-guide/knowledge_base/zones.json (các zone_id, topic_id, item_id hợp lệ)
- museum-guide/backend/app/services/document_import.py (SOURCE_TYPES, classification hợp lệ)
- museum-guide/data/imports/sources-2026-11/DANH_MUC_NGUON_MOI.md (danh mục nguồn cần nhập)

MỤC TIÊU: nhập các nguồn ưu tiên dưới đây vào bản làm việc của kho, ở dạng TRÍCH ĐOẠN có dẫn nguồn.
Sau đó đo lại chất lượng RAG trước và sau khi nhập.

RÀNG BUỘC
- Không nguồn nào có giấy phép mở. KHÔNG nhập toàn văn PDF gốc vào kho.
  Với mỗi nguồn, tạo một tệp JSON "sections" chỉ gồm các đoạn trích liên quan.
  Mỗi đoạn tối đa khoảng 600 ký tự. Một nguồn tối đa khoảng 15% độ dài bài gốc.
  Mỗi đoạn phải có printed_page đúng với bản gốc.
  Giữ nguyên văn phần trích. Không diễn đạt lại số liệu.
- Lưu tệp gốc tải về trong museum-guide/data/imports/sources-2026-11/originals/. Thư mục này phải bị Git bỏ qua.
  Kiểm tra bằng `git check-ignore`. Nếu chưa bị bỏ qua, dừng lại và hỏi tôi.
- Làm trên bản làm việc museum-guide/data/imports/museum.db theo mục 1 của KNOWLEDGE_IMPORT_GUIDE.
  KHÔNG ghi vào museum-guide/data/museum.db mà Git đang theo dõi.
- Dừng FastAPI trước khi import hoặc reindex.
- Chỉ dùng source_type và classification có trong document_import.py.
  Ánh xạ:
  - bài tạp chí, luận án → ACADEMIC_RESEARCH / research
  - quyết định của Thủ tướng, báo cáo ICC 1954 → HISTORICAL_DOCUMENT / primary
  - trang Bộ Quốc phòng Canada, sách hồi ký CAPI → SECONDARY_ARTICLE / secondary
  - báo chí → SECONDARY_ARTICLE / secondary
- Mỗi tệp có .meta.json đủ các trường: key, title, author, publisher, origin, url, language, source_type,
  classification, document_date, zone_id (và topic_id, item_id khi khớp zones.json).
  Trường origin ghi "Trích đoạn phục vụ thuyết minh nội bộ; bản quyền thuộc <chủ sở hữu>".
- KHÔNG tự chạy `kb review --status approved`. Sau khi import, dừng lại.
  Gửi tôi bảng các đoạn trích, kèm trang và các số liệu, để tôi đối chiếu.
  Chỉ duyệt khi tôi trả lời "duyệt", và ghi --reviewer bằng tên tôi đưa.
- Không commit, không push. Không sửa tests/evaluation để "qua bài".
- Nếu một link hỏng hoặc đòi trả phí, ghi lại và bỏ qua nguồn đó. Không thay bằng nguồn khác khi chưa hỏi tôi.

BƯỚC 0 – ĐO MỐC
Chạy các lệnh sau trên bản làm việc hiện tại và lưu kết quả vào museum-guide/data/runtime/eval-sources-2026-11/before/:
- `run_retrieval_eval.py --mode hybrid`
- `run_bridge_rag_eval.py` (cần Ollama đang chạy)
Ghi lại Recall@5, điểm đáp án, số từ chối đúng/nhầm. Nếu Ollama không chạy được, chỉ đo retrieval và báo tôi.

BƯỚC 1 – TẢI NGUỒN ƯU TIÊN (curl -L, kiểm tra content-type và sha256)
A1  Hoàng Chí Hiếu, Huỳnh Tô Minh Châu (2026), Tạp chí Khoa học và Giáo dục ĐHSP Huế 66(1): 216–222, DOI 10.26459/jse.029.2026
    https://tckhgd.dhsphue.edu.vn/index.php/jse/article/download/205/231/801
    zone: union, bridge; topic-1, topic-3 của museum. Item gợi ý: thong-hanh.
    Phải có trong phần trích: 9 cặp bến đò; hơn 10 tấn gạo/ngày (cuối 1954); 8/11/1955 Ban Liên hợp
    Khu phi quân sự ký 8.120 giấy thông hành; Mũi Si thay Vịnh Mốc từ 20/7/1955; kim ngạch 1955–1958;
    NĐ 513/TTg ngày 16/4/1955.
A2  Nguyễn Chí Hiếu (2026), tóm tắt luận án TS "Hậu phương Vĩnh Linh… 1965–1975", ĐHSP Huế
    https://hueuni.edu.vn/portal/vi/data/bandtdh/2026/2/20260225_100935_TOMTATLA_NGUYENCHIHIEU.pdf
    zone: museum; topic-2, topic-4.
A3  Quyết định 2383/QĐ-TTg ngày 09/12/2013 (mục 6: Di tích lịch sử Đôi bờ Hiền Lương – Bến Hải).
    Tìm bản gốc trên vbpl.vn hoặc congbao.chinhphu.vn trước. Nếu không có, dùng trang
    https://hethongphapluat.com/quyet-dinh-2383-qd-ttg-nam-2013-xep-hang-di-tich-quoc-gia-dac-biet-do-thu-tuong-chinh-phu-ban-hanh.html
    Chỉ trích phần tiêu đề, căn cứ, Điều 1 mục 6 và ngày ký. zone: shared.
B1  First interim report of the ICSC in Viet-Nam, 11/8–10/12/1954 (Canada, External Affairs, Supplementary paper 55/1)
    https://gac.canadiana.ca/view/ooe.b1642467 → nút "Download PDF" (khoảng 52 MB).
    Đây là bản quét tiếng Anh. Chạy `kb check` với language "en" để OCR bằng Tesseract eng.
    Chỉ trích chương "Cease-fire, provisional military demarcation line and demilitarized zone",
    phần nói về Ban Liên hợp (Joint Commission) và các đội cơ động.
    Kiểm tra OCR bằng mắt với ảnh trang trước khi đưa vào JSON. zone: union; topic-1 của museum.
B2  https://www.canada.ca/en/department-national-defence/services/military-history/history-heritage/past-operations/asia-pacific/international-commission-supervision-control-vietnam.html
    Trích các đoạn sau: cấu trúc đội cố định và đội cơ động, trụ sở, mốc 3/1965, quân số. zone: union. language: en.
A4  (nếu còn thời gian) Phạm Văn Hồ (2024), Tạp chí KH ĐH Phú Yên số 35, tr. 29–37
    https://vjol.info.vn/pyu/article/view/104267/87819 . zone: museum; topic-1.

BƯỚC 2 – SOẠN TRÍCH ĐOẠN
- Với mỗi nguồn, tạo <key>.json (metadata + sections) và <key>.json.meta.json trong
  museum-guide/data/imports/sources-2026-11/prepared/.
- Mỗi section có:
  - title: đề mục trong bài
  - printed_page: số trang in
  - text: nguyên văn đoạn trích
- Ghi chênh lệch số liệu với kho hiện có vào một tệp ghi chú riêng.
  Tệp này nhập với source_type CURATOR_NOTE, nếu document_import cho phép. Nếu không, ghi vào báo cáo.
  Các điểm cần ghi:
  - 9 cặp bến đò (A1) so với khu 04_ben_do và sách SRC001
  - địa đạo Vịnh Mốc "gần 2 km" (A2) so với WEB011
  Không tự chọn một con số là đúng.

BƯỚC 3 – KIỂM TRA VÀ NHẬP (theo KNOWLEDGE_IMPORT_GUIDE mục 3)
  kb check <các tệp prepared>   → sửa mọi lỗi zone/topic/item, đảm bảo không trùng nguồn đã có
  kb import <các tệp prepared> --apply
  kb status --batch <batch_id>
Rồi DỪNG. Gửi tôi:
- batch_id và đường dẫn backup
- danh sách IMP-… kèm tiêu đề
- bảng trích đoạn gồm: nguồn, trang, đoạn, số liệu
- link gốc để tôi đối chiếu

BƯỚC 4 – SAU KHI TÔI DUYỆT
  kb review <IMP-…> --status approved --reviewer "<tên tôi đưa>" --note "Đã đối chiếu bản gốc" --apply
  kb reindex --apply
  kb indexed <IMP-…> --query "<từ khoá riêng, ví dụ: 8.120 giấy thông hành>"
Mỗi nguồn phải trả mã 0. Khởi động lại FastAPI. Kiểm tra bằng /api/search với 3 câu:
- "Ban Liên hợp ký bao nhiêu giấy thông hành năm 1955?"
- "Di tích Đôi bờ Hiền Lương – Bến Hải được xếp hạng quốc gia đặc biệt năm nào?"
- "How many fixed ICC teams were in North Vietnam?"

BƯỚC 5 – ĐO LẠI VÀ BÁO CÁO
- Chạy lại các lệnh ở BƯỚC 0. Lưu vào .../eval-sources-2026-11/after/.
- Thêm 6–10 câu hỏi mới có đáp án từ các nguồn này vào MỘT tệp đánh giá mới:
  museum-guide/tests/evaluation/rag_test_dataset_sources_2026_11.json.
  Không sửa các tệp gold cũ.
  Mỗi câu ghi expected_source và trang. Thêm 2 câu ngoài nguồn để kiểm tra việc từ chối.
- Chạy đánh giá trên tệp mới.
- Viết museum-guide/data/runtime/eval-sources-2026-11/REPORT.md gồm:
  - bảng trước/sau (Recall@5, điểm đáp án, từ chối đúng/nhầm, độ trễ p50)
  - câu nào cải thiện, câu nào xấu đi
  - các mâu thuẫn số liệu
  - nguồn bị bỏ qua và lý do
- Nếu chất lượng giảm, đề xuất `kb withdraw` hoặc `kb rollback` cho nguồn gây nhiễu. Không tự chạy khi chưa hỏi tôi.
```

---

**Lưu ý:**
- Bước 3 cố ý dừng để bạn tự đối chiếu trích đoạn với bản gốc trước khi duyệt. Đây là yêu cầu của quy trình `kb review` trong repo.
- Báo cáo ICC 1954 là bản quét khoảng 52 MB. Nên làm nguồn này sau cùng vì OCR tiếng Anh tốn thời gian.
