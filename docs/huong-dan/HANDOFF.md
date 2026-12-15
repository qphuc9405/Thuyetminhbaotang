# Bàn giao dự án Thuyết minh bảo tàng Vĩ tuyến 17

Rà soát ngày 27/11/2026 trên nhánh `main`, commit nền `b2a63e4` cùng các thay đổi trong workspace.

## 1. Phạm vi bàn giao

Ứng dụng tham quan số Đôi bờ Hiền Lương – Bến Hải chạy offline trên Ubuntu sau khi chuẩn bị model và phụ thuộc. Khách chọn điểm trên bản đồ, đọc hoặc nghe thuyết minh, xem ảnh và dòng thời gian, hỏi đáp tiếng Việt, Anh hoặc Trung giản thể theo khu, chủ đề và hiện vật. Chat dẫn nguồn đến trang, mục hoặc điều khoản khi có căn cứ và báo thiếu bằng chứng khi cần.

- Bản đồ có năm khu Cầu, Kỳ đài, Nhà trưng bày, Tượng đài và Nhà Liên hợp (`bridge`, `flag`, `museum`, `monument`, `union`). Bến đò thuộc `museum/topic-3`, với `area_id=ben_do`. Nhà trưng bày có Gian khánh tiết, bốn chủ đề và 19 mục theo nhóm 4/4/6/5.
- Khách mở **Vé và tài khoản** để đăng ký, đăng nhập, đặt vé theo ngày, thanh toán mô phỏng, tải PNG QR và xem lại đơn của mình. Admin nhập mã hoặc tải ảnh QR rồi xác nhận vào cửa một lần.
- Admin biên tập nội dung bổ sung cho năm khu theo bốn loại lịch sử, nguồn, hiện vật và thông tin khu. Mục đã xuất bản xuất hiện trên trang khu. Quản trị có thống kê tài khoản khách, đơn vé, lượt vào cửa, tổng tiền mô phỏng và số mục đã xuất bản. Nhập, duyệt và hoàn tác tư liệu cho RAG tiếp tục dùng CLI. [Hướng dẫn nhập kho](KNOWLEDGE_IMPORT_GUIDE.md)

## 2. Trạng thái và bằng chứng

- **Kho đang cấu hình.** SQLite có 53 nguồn, 746 đoạn và 66 ảnh. Kiểm tra chỉ đọc trong phiên này cho kết quả `quick_check=ok` và `foreign_key_check` không có lỗi ở SQLite kho. SQLite của Chroma có 746 bản ghi embedding, `quick_check=ok`. Kiểm tra khóa ngoại nội bộ của Chroma báo hai dòng `segments` tham chiếu `collection`, cùng kết quả ở các snapshot trước. Smoke test đã lưu ghi nhận Chroma sẵn sàng và năm API khu trả HTTP 200. [Kiểm kê kho](../../museum-guide/data/imports/project-completion/archive-audit.json) · [Smoke test](../../museum-guide/data/imports/project-completion/runtime-smoke.json)
- **RAG năm khu.** Bài chạy đã lưu với FastAPI, Chroma/E5 và Ollama `qwen2.5:3b` đạt 80/80 câu tiếng Việt, 74/74 câu có đáp án dẫn đúng nguồn, 6/6 câu thiếu căn cứ được từ chối. Recall@5 và Hit@5 đều 100%, MRR 0,880. Cầu 04 dẫn đúng năm xây cầu mẫu 1952 và năm bị phá hủy 1967. Kỳ đài 08 dẫn đoạn xác nhận việc xây cột cao 38,6 m năm 1962. Kỳ đài 06 vẫn dẫn đúng cột phi lao 12 m năm 1954. [Tổng hợp bài chạy](../../museum-guide/data/imports/project-completion/rag-final/summary.json) · [Báo cáo hoàn thiện](../bao-cao/trien-khai/PROJECT_COMPLETION_REPORT.md)
- **Trình duyệt và audio.** Nhật ký Chrome ghi nhận 16 bước demo với SQLite riêng, gồm tài khoản, vé, QR dùng một lần và quản trị nội dung. Chrome đã thử giao diện ở 360/390 px và xác nhận yêu cầu thuyết minh tự động theo đúng năm khu. Piper trả WAV 22.050 Hz qua proxy Vite ở cả ba ngôn ngữ. [Demo Chrome](../../museum-guide/data/imports/project-completion/browser-demo.json) · [Tự động thuyết minh](../../museum-guide/data/imports/project-completion/automatic-narration.json) · [Kết quả WAV](../../museum-guide/data/imports/project-completion/offline-tts.json)
- **Test và build.** Nhật ký đợt hoàn thiện ghi 147 ca backend chính, 17 ca frontend và 10 ca backend cũ đạt. Trong phiên cập nhật handoff, frontend chạy lại đạt 17/17 và build TypeScript/Vite thành công. Backend đạt 11/11 ca chọn lọc về nhập liệu và xác thực RAG. Lượt chạy lại bộ đầy đủ thu thập 147 ca và bị ngắt khi đang chờ ca API đầu tiên. Kết quả backend đầy đủ, RAG 80 câu và demo Chrome ở trên lấy từ nhật ký đã lưu. [Test chính](../../museum-guide/data/imports/project-completion/final-tests.log) · [Test backend cũ](../../museum-guide/data/imports/project-completion/legacy-tests.log)

Kho 731 đoạn và bộ 30 câu trong báo cáo Cầu là mốc cũ. Đợt RAG trung gian dùng kho 745 đoạn và đạt 78/80 khi đọc đối chiếu chặt. Kho hiện hành thêm một đoạn đã xác minh về Kỳ đài và đã chạy lại bộ 80 câu. Bộ 30 câu Cầu vẫn cần chạy riêng để xác nhận các ca BR-12, BR-14, BR-25, BR-29 và BR-30 trên kho hiện hành. [Báo cáo Cầu](../bao-cao/rag-chatbot/BRIDGE_RAG_TEST_REPORT.md) · [Báo cáo RAG năm khu](../bao-cao/rag-chatbot/FIVE_ZONES_RAG_REPORT.md)

## 3. Chạy trên Ubuntu

Tạo `museum-guide/backend/.env` từ [tệp mẫu](../../museum-guide/backend/.env.example). Đặt `DATABASE_URL` theo dạng `sqlite:///<đường-dẫn-tuyệt-đối>` đến SQLite ở mục 4 và `VECTOR_DB_PATH` đến thư mục Chroma đi cùng. Cấu hình đã đo dùng Ollama ở `http://127.0.0.1:11434`, `OLLAMA_MODEL=qwen2.5:3b`, `EMBEDDING_BACKEND=onnx`, `RAG_RETRIEVAL_MODE=hybrid`, `RAG_RERANK_ENABLED=false` và `TTS_PROVIDER=piper`. SQLite kho chứa tư liệu. SQLite runtime mặc định ở `museum-guide/data/runtime/state.db` chứa hội thoại, tài khoản, phiên, vé và nội dung biên tập. Có thể đổi đường dẫn runtime qua `RUNTIME_DB_PATH`.

```bash
# Từ gốc dự án, khi còn có mạng và cần chuẩn bị phụ thuộc hoặc model
./run.sh setup-online
./run.sh check

# Khởi động offline. Vite :5173, FastAPI :8077, Ollama :11434
./run.sh run-offline
curl -fsS http://127.0.0.1:5173/mg/api/health
```

Mở `http://127.0.0.1:5173`. Vite chuyển `/mg/*` tới FastAPI. Tạo Admin bằng lệnh dưới đây với email đã chọn. Lệnh hỏi mật khẩu trong terminal và dùng SQLite runtime đã cấu hình. Tài khoản của lần chạy demo nằm trong SQLite demo riêng.

```bash
(cd museum-guide/backend && ../../.venv/bin/python -m app.account_admin admin@example.invalid)
./run.sh run-tests
(cd frontend && npm run build)
```

Dùng `./run.sh build-index` khi backend đã dừng nếu cần dựng lại Chroma. Dùng `./run.sh precompute-audio` để tạo trước audio thuyết minh cố định (không cần backend chạy; cần `frontend/node_modules`; xem `docs/bao-cao/trien-khai/GIONG_DOC_THEO_NHAN_VAT_REPORT.txt` mục 7). Xem yêu cầu Python, Node, Ollama, vị trí model và cách đổi cổng trong [README](../../README.md).

## 4. Dữ liệu và Git cần bàn giao

Tại thời điểm rà soát, nhánh `main` và ref local `origin/main` cùng trỏ tới `b2a63e4`. Trước khi sửa handoff có 17 file tracked thay đổi, 18 file untracked và chưa có thay đổi staged. Hai báo cáo mới, mã tài khoản/vé/quản trị, test, dữ liệu bổ sung và script đánh giá có trong các thay đổi local. Dùng `git diff` và `git ls-files --others --exclude-standard` để kiểm kê khi chuyển.

| Thành phần | Đường dẫn và cách chuyển |
| --- | --- |
| Kho hiện hành | Chuyển cùng nhau `museum-guide/data/imports/project-completion/knowledge/museum-five-zones.db` và thư mục `chroma/` bên cạnh. Git bỏ qua cả hai. Có thể dựng lại Chroma từ SQLite. |
| Ảnh nhập từ kho trước | Giữ `museum-guide/data/imports/five-areas/originals/cong-cau-2010.jpg` ở đúng đường dẫn tương đối để API đọc được ảnh. Giữ các symlink trong `museum-guide/data/raw/` và tệp đích trong `museum-guide/research_sources/`. |
| Chứng cứ kiểm thử | Nếu cần lưu để đối chiếu, chuyển `museum-guide/data/imports/project-completion/rag-final/` (tệp JSON/JSONL), nhật ký test/build, kiểm kê SQLite, kiểm tra trích dẫn và kết quả Chrome/TTS. Báo cáo đợt 745 đoạn tham chiếu các kết quả trong `museum-guide/data/imports/five-zones/`. |
| Máy đích và dữ liệu vận hành | Chuẩn bị model Ollama, `museum-guide/data/models/` và phụ thuộc trước khi ngắt mạng. Tạo lại `.env` trên máy đích. Dùng SQLite runtime mới cho bản demo và tạo Admin tại máy đích. Nếu cần giữ dữ liệu vận hành, bàn giao bản sao SQLite runtime qua kênh riêng. |

Chạy lại cùng bộ 80 câu với Ollama đang chạy. Kết quả ghi vào thư mục tạm để giữ bản ghi nghiệm thu cũ.

```bash
knowledge="museum-guide/data/imports/project-completion/knowledge"
.venv/bin/python museum-guide/scripts/eval_five_zones.py \
  --db "$knowledge/museum-five-zones.db" \
  --vector "$knowledge/chroma" \
  --output "$(mktemp -d /tmp/museum-five-zones.XXXXXX)"
```

Có thể chọn `--zone union` hoặc `--case bridge-04`. Nếu cần dựng bản sao kho từ snapshot nền của đợt RAG, dùng [script nhập năm khu](../../museum-guide/scripts/import_five_zones.py) với `--baseline`, `--baseline-vector` và `--work`.

## 5. Điểm vào mã nguồn

| Thành phần | File |
| --- | --- |
| Vận hành | `run.sh`, `museum-guide/backend/app/{config,offline,main}.py` |
| Bản đồ, các khu và chat | `frontend/src/{App,Museum,Zones,ChatDock}.tsx`, `frontend/src/mg.ts` |
| Tài khoản, vé và quản trị | `frontend/src/{VisitPortal,AdminPanel}.tsx`, `frontend/src/visitPortalApi.ts`, `museum-guide/backend/app/api/{accounts,tickets,editorial}.py`, `museum-guide/backend/app/database/visitor_models.py` |
| RAG và giọng đọc | `museum-guide/backend/app/services/{visit_context,retrieval_service,context_builder,rag_service,llm_service,tts_service}.py` |
| Dữ liệu và đánh giá | `museum-guide/knowledge_base/{zones,visit_evidence}.json`, `museum-guide/knowledge_base/tai_lieu_5_khu_vuc/verified/five_zones_additions.json`, `museum-guide/tests/evaluation/five_zones_cases.json` |

Luồng chính dùng `frontend/` và `museum-guide/backend/`. Hai thư mục `backend/` và `museum-guide/frontend/` của ứng dụng cũ đã xoá ngày 10/12/2026. Dùng [README chính](../../README.md) để cấu hình bản offline hiện hành.

## 6. Việc còn lại

- Bổ sung hồ sơ cho chín mục `needs_source`, xác nhận vị trí hiện trạng Nhà trưng bày, thông số và mốc phục dựng cầu, kích thước Kỳ đài và quyền tái sử dụng ảnh liên quan. [Rà soát hiện vật](../bao-cao/du-lieu/EXHIBIT_VERIFICATION_REPORT.md) · [Kiểm toán kho gốc](../bao-cao/du-lieu/DATA_AUDIT_REPORT.md)
- Chạy lại bộ 30 câu Cầu trên kho 746 đoạn. Với BR-30, kiểm tra API trả `mode=abstain` và `insufficient_evidence=true` cho câu hỏi số khách hiện thời, đồng thời kiểm tra BR-01–05 vẫn đạt 5/5. Bộ thử năm khu đã có ca từ chối dữ liệu tức thời riêng.
- Nghiệm thu riêng khi chuyển từ demo local sang triển khai vận hành, gồm chạy dài dưới tải cao, HTTPS, reverse proxy và khôi phục từ bản sao SQLite. Thanh toán hiện dùng mô phỏng. Quản trị dùng tiếng Việt. Khi trình duyệt chặn tự phát audio, khách có thể bấm nút phát. [Phạm vi nghiệm thu](../bao-cao/trien-khai/PROJECT_COMPLETION_REPORT.md#hạn-chế-và-phạm-vi-nghiệm-thu)
