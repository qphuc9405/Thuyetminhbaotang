# RAG worklog

Bộ 30 câu Cầu (`tests/evaluation/rag_test_dataset_bridge.json`) chạy bằng `scripts/run_bridge_rag_eval.py`. Cấu hình theo `backend/.env`: kho `project-completion/knowledge`, hybrid, không rerank, Ollama `qwen2.5:3b`. Kết quả lưu tại `museum-guide/data/runtime/eval/`. Thư mục này bị Git bỏ qua.

- **Điểm.** Số câu có `behavior = 1` theo chấm tự động của script. Câu cần trả lời phải có đủ từ khóa bắt buộc và không bị từ chối. Câu cần từ chối phải được từ chối.
- **Trích dẫn.** Trung bình điểm `citations` trên 26 câu cần trả lời.

## Bảng kết quả

| Lần chạy | Điểm | Trích dẫn | Từ chối đúng | Từ chối nhầm | p50 / p95 | Câu sai |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Mốc (`baseline.jsonl`) | 14/30 | 0,679 | 0/4 | 0/26 | 4,5 s / 6,3 s | BR-08, 11, 12, 13, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 29, 30 |
| Sau Prompt 1 (`after_p1.jsonl`) | 15/30 | 0,692 | 1/4 | 0/26 | 0,8 s / 4,5 s* | BR-08, 11, 12, 13, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 29 |

\* Độ trễ không so sánh được giữa hai lần chạy. Thời gian sinh của Ollama giảm từ 4,46 s xuống 0,76 s trong khi prompt chọn câu không đổi. Lần thứ hai nhiều khả năng dùng lại cache prompt của Ollama từ lần chạy ngay trước. Cần chạy lại cả hai trên máy nguội nếu muốn đo độ trễ.

Có hai câu thay đổi kết quả:

- **BR-30** chuyển từ `extractive` sang `abstain`. Trước đó hệ thống trả số đo 28 m cho câu hỏi về số khách đang đứng trên cầu.
- **BR-20** chuyển từ `extractive_fallback` sang `llm`. Lần mốc, model trả JSON không có khóa `answer`. Lần sau, model trả đúng khuôn nhưng gán số tấm ván mà thiếu chữ Bắc/Nam nên vẫn sai.

## Phát hiện chính

29/30 câu đi qua nhánh **chọn câu trích xuất**: LLM chỉ trả mã dòng như `{"lines":["S1.5"]}` và backend ghép câu. Nhánh này không qua `validate_llm_output`. Vì vậy kiểm tra số liệu, văn bản mẫu và ngôn ngữ ở Bước 1 chỉ bảo vệ nhánh sinh câu trả lời. Trong bộ này, nhánh sinh chỉ có BR-20. Phần lớn câu sai đến từ việc chọn câu trong nhánh trích xuất, vì đáp án thiếu từ khóa như `89 m`, `450/444`, `vùng đệm`. Đó là việc của Prompt 3.

## Thay đổi Prompt 1

`museum-guide/backend/app/services/rag_service.py`:

1. **Văn bản mẫu.** Ví dụ `"text with [S#] citations"` trong `LOCAL_SYSTEM_PROMPT` được thay bằng câu thật ngắn: `Cầu Hiền Lương bắc qua sông Bến Hải [S1].` Câu trả lời chứa `[S#]`/`[I#]`, chứa chuỗi mẫu cũ hoặc trùng nguyên câu ví dụ sẽ nhận cảnh báo `llm_template_echo` và được xử lý như `llm_invalid_response` (chuyển sang `extractive_fallback`).
2. **Số liệu có căn cứ.** Hàm mới `numeric_facts()` lấy số thập phân (`,` hoặc `.`), ngày `d/m/yyyy` (kể cả dạng "ngày D tháng M năm Y" trong nguồn) và số kèm m, m², km, tấn, kg, W, %.
   - Giá trị được chuẩn hóa: `183,65 = 183.65`, `mét = m`, `m2 = m²`, `ki-lô-mét = km`.
   - Mỗi đoạn văn của câu trả lời chỉ được dùng số có trong các đoạn `[S#]` mà chính đoạn văn đó trích. Đoạn văn không có nhãn thì dùng các nguồn đã trích. Số nhắc lại từ câu hỏi được chấp nhận, để câu đính chính tiền đề sai không bị chặn.
   - Thiếu căn cứ thì ghi cảnh báo `ungrounded_numbers:…` và từ chối như `ungrounded_years`.
3. **Sai ngôn ngữ.** `validate_llm_output(..., lang)` ghi cảnh báo `answer_language_mismatch:<ngôn ngữ>` và hạ độ tin cậy xuống `low`. Câu tiếng Anh có tên riêng tiếng Việt có dấu không bị coi là sai.
4. **Cổng dữ liệu thời gian thực.** `_LIVE_ALWAYS` luôn chặn các câu hỏi về số khách, lượt khách, giá vé, giờ mở/đóng cửa và thời tiết bằng vi/en/zh, kể cả khi câu không có từ chỉ thời gian.
5. **`evidence_ok` giữ nguyên** theo yêu cầu.

Test (`backend/tests/test_rag_pipeline.py`) có thêm 13 ca:

- BR-13: số bịa về vùng đệm.
- BR-14: diện tích bịa, và số đúng nhưng nằm ở nguồn mà đoạn văn không trích.
- Chuẩn hóa số và ngày.
- BR-30: văn bản mẫu dẫn tới fallback, và 7 câu dữ liệu thời gian thực vi/en/zh.
- Từ chối khi có số bịa.
- Sai ngôn ngữ.

Test cũ `test_llm08_followup_uses_history` được sửa câu LLM giả lập. Câu cũ ghi "24 m² [S1]" trong khi 24 m² nằm ở S7, tức trích sai nguồn mà kiểm tra mới bắt đúng. Test này chỉ kiểm tra lịch sử hội thoại.

Kết quả: `test_rag_pipeline.py` đạt 37/37. Toàn bộ backend đạt 162/162.

## Câu bị chặn nhầm (để Prompt 3 xử lý)

- Cả hai lần chạy đều không có câu cần trả lời nào bị cổng bằng chứng chặn. **BR-14 qua cổng** và đạt ở cả hai lần, nên chưa có căn cứ đo được để nới `evidence_ok`.
- Ba câu cần từ chối là BR-24 (tên kỹ sư 1952), BR-25 (số hiệu hồ sơ bản vẽ) và BR-29 (loa 500 W trên mặt cầu) vẫn được trả lời bằng câu trích không liên quan ở nhánh trích xuất. Đây là lỗi **không chặn**, không phải chặn nhầm. Cần một cổng cho nhánh trích xuất ở Prompt 3.

## Prompt 2: nhập 3 nguồn ưu tiên (27/11/2026)

Kho: `museum-guide/data/imports/project-completion/knowledge/museum-five-zones.db` (theo `DATABASE_URL`). Tất cả nguồn đang ở trạng thái `pending_review`, nên **chưa vào truy xuất**. Chunk mặc định tối đa 900 ký tự.

| source_id | Nguồn | Loại | Chunk | Phạm vi nhập |
| --- | --- | --- | ---: | --- |
| `IMP-1ee1a373f13086803a840a08c9c9` | Tài liệu tuyên truyền 70 năm truyền thống Vĩnh Linh, Ban Tuyên giáo HU Vĩnh Linh, 07/02/2024 | SECONDARY_ARTICLE | 17 | Tr.1 (đoạn giới tuyến), mục II, III, IV (tr.3–6). Bỏ phần địa lý, dân cư và phần sau 1975. Đoạn cột cờ năm 1962 tách thành mục riêng, gắn khu `flag`. |
| `IMP-09cd1bad4da9a85634422c486b38` | Nguyễn Chí Hiếu, "Vai trò của hậu phương Vĩnh Linh… 1965–1975", TC Khoa học ĐH Huế 133(6D), 2024 | ACADEMIC_RESEARCH | 38 | Phần nội dung tiếng Việt, trang in 78–86. Bỏ tóm tắt, abstract và tài liệu tham khảo. Không gắn khu. |
| `IMP-d0b1af73b4affb3e6b5c5ae69a4e` | Google Arts & Culture, "Hien Luong Bridge: The Connection of Love" (Quang Binh Tourism Department) | WEB_ARTICLE (en) | 7 | **Tóm tắt dữ kiện do nhóm viết, không chép nguyên văn**, kèm URL. Mục cầu gắn khu `bridge`, mục cột cờ gắn khu `flag`, mục tượng đài gắn khu `monument`. |
| `IMP-e2d528a2a8fdf86d522127c370ee` | Ghi chú đối chiếu (nhóm phát triển) | CURATOR_NOTE | 3 | Xem bên dưới. |

Hai batch: `dc0eaf1d3f6d449680429600a04c7f5b` (3 nguồn) và `03562d3c36624d47a73b5471ddbfd06e` (ghi chú). Backup nằm trong `museum-five-zones.db.kb-backups/`.

Tệp:

- PDF gốc ở `museum-guide/research_sources/shared/originals/`: `VinhLinh70nam_BanTuyenGiao_2024.pdf`, `HauPhuongVinhLinh_NguyenChiHieu_2024.pdf`.
- JSON đã nhập ở `museum-guide/research_sources/shared/prepared/`. Văn bản tách bằng `pdftotext -layout`. Mỗi mục được chia theo trang, giữ trang PDF và trang in (bài báo: trang in = trang PDF + 76).
- Toàn văn 65 chunk để duyệt: `museum-guide/research_sources/shared/prepared/REVIEW_CHUNKS_2026-11-27.md`.

Thay đổi code: thêm `CURATOR_NOTE` vào `SOURCE_TYPES` trong `backend/app/services/document_import.py`. Trước đó CLI không nhận loại này, dù truy xuất và context đã xử lý riêng ghi chú. `tests/test_knowledge_import.py` đạt 10/10.

### Ghi chú đối chiếu (`IMP-e2d528a2a8fdf86d522127c370ee`), không chọn bên nào

1. **Lá cờ trên cột 38,6 m năm 1962** (khu `flag`):
   - Kho đang ghi lá cờ **134 m²** (SRC001 tr.188, SRC003 dòng 77, QĐND `IMP-520b…`).
   - Nguồn 1 ghi lá cờ **108 m²** (tr.4).
2. **Cột cờ hiện nay** (khu `flag`):
   - Nguồn 3 ghi **28 m**, gồm 6 ống thép.
   - Cột năm 1962 cao **38,6 m**, nên đây là hai cột khác nhau.
   - Ngoài ra, VnExpress (WX005) ghi cột hiện nay **38,6 m** theo mẫu 1962. Các nguồn vênh nhau cả về cột hiện nay.
3. **Chiều dài cầu phục dựng** (khu `bridge`):
   - Nguồn 3 và SRC003 (dòng 34) ghi **182,97 m**.
   - Cục Di sản (WEB006) ghi **183,65 m**.
   - NOTE-02 cho biết biển trong ảnh IMG038 ghi 183,8 m.

### Lệnh người dùng cần chạy sau khi đối chiếu bản gốc

Chạy trong `museum-guide/backend`. Lệnh `reindex` cần backend đã dừng.

```bash
kb() { ../../.venv/bin/python -m app.knowledge_import "$@"; }
for S in IMP-1ee1a373f13086803a840a08c9c9 IMP-09cd1bad4da9a85634422c486b38 IMP-d0b1af73b4affb3e6b5c5ae69a4e IMP-e2d528a2a8fdf86d522127c370ee; do
  kb review "$S" --status approved --reviewer "<tên người duyệt>" --note "Đã đối chiếu bản gốc và số trang" --apply
done
kb reindex --apply
kb indexed IMP-1ee1a373f13086803a840a08c9c9 --query "cột cờ mới bằng thép cao 38,6m"
kb indexed IMP-09cd1bad4da9a85634422c486b38 --query "hậu phương Vĩnh Linh"
kb indexed IMP-d0b1af73b4affb3e6b5c5ae69a4e --query "182.97 m"
```

Nếu không duyệt một nguồn, dùng `kb review <ID> --status rejected --apply`. Muốn hoàn tác lô gần nhất thì dùng `kb rollback`. Sau khi duyệt, chạy lại eval Cầu để xem ảnh hưởng tới điểm số trước Prompt 3.

## Prompt 3: truy xuất, sinh câu trả lời, đa ngôn ngữ (27/11/2026)

Các nguồn Prompt 2 vẫn `pending_review`, nên kho truy xuất không đổi so với Prompt 1. Mốc mới chạy lại trên cùng code.

**Cách đo độ trễ.** Mỗi lần chạy, model được gỡ khỏi RAM trước (`keep_alive: 0`) để không dùng lại cache prompt của lần chạy trước. Với cách này, mốc có p50 4,2 s chứ không phải 0,7 s như khi chạy nóng (`p3_base.jsonl`). Mọi dòng dưới đây đều đo nguội. Tệp nằm trong `museum-guide/data/runtime/eval/`.

| Mục | Tệp | Điểm | Trích dẫn | Từ chối đúng | Từ chối nhầm | p50 / p95 | Câu sai | Quyết định |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Mốc P3 | `p3_base_cold.jsonl` | 15/30 | 0,692 | 1/4 | 0/26 | 4,2 s / 8,5 s | 08, 11, 12, 13, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 29 | |
| 1. Context | `p3_1_context_cold.jsonl` | 18/30 | 0,798 | 2/4 | 0/26 | 5,8 s / 9,7 s | 11, 13, 16, 17, 19, 20, 21, 22, 23, 24, 25, 28 | Giữ |
| 2. evidence_ok + dense | `p3_2_gate_cold.jsonl` | 18/30 | 0,798 | 2/4 | 0/26 | 5,8 s / 10,6 s | như mục 1 | Giữ |
| 3. Reranker bge-reranker-v2-m3 (top 12) | `p3_3_rerank_cold.jsonl` | 17/30 | 0,635 | 2/4 | 0/26 | 11,2 s / 17,5 s | 11, 12, 13, 16, 19, 20, 21, 22, 23, 24, 25, 26, 28 | **Loại** |
| 4. JSON Schema + temperature 0 | `p3_4_schema_cold.jsonl` | 18/30 | 0,798 | 2/4 | 0/26 | 5,8 s / 10,0 s | như mục 2 | Giữ |
| 5. Trích nguyên văn trước (câu số liệu) | `p3_5_quote_cold.jsonl` | 18/30 | 0,760 | 2/4 | 0/26 | 5,6 s / 9,2 s | như mục 2 | **Hoàn tác** |

### Ghi chú từng mục

1. **Context.**
   - Nguyên nhân chính: nhánh chọn câu trích xuất chỉ giữ chunk `reviewed_verified`. Chunk sách đúng ở hạng 1–5 bị loại khỏi context, như SRC001-0432 (BR-08), SRC003-L018 (BR-12) và SRC003-L034 (BR-15).
   - Sửa: nhánh trích xuất giữ 5 đoạn đầu theo thứ tự truy xuất (`LOCAL_CONTEXT_CHUNKS`), nên đoạn hạng 1 luôn có mặt và đứng đầu. Các hàm bằng chứng trực tiếp (bờ, chủ đề, năm xây, cột cờ) vẫn chỉ dùng chunk đã duyệt. Câu trích từ chunk chưa duyệt có `confidence = medium`, không phải `high`. Nhãn xác minh vẫn đi kèm nguồn.
   - Chế độ compact cắt mỗi đoạn theo các câu chứa nhiều từ khoá câu hỏi nhất (`context_builder.focused_excerpt`, tối đa 520 ký tự), không cắt 900 ký tự đầu nữa. Đường LLM local giữ trần 2400 ký tự (có test độ trễ ràng buộc) và cũng dùng cách cắt này, nên vừa 4–5 đoạn thay vì khoảng 3.
   - BR-12 đạt (450/444 tấm ván). BR-08 và BR-15 cũng đạt. BR-29 chuyển sang từ chối đúng.
   - BR-28 chuyển sang sai, nhưng ở mốc nó đạt nhờ chữ "không" trong "trục không gian", tức trùng chữ khi chấm. Câu trả lời mới nói đúng về bến Tùng Luật.
2. **evidence_ok.**
   - Thu đặc trưng cổng cho 186 câu có nhãn trong `tests/evaluation/*.json` (`rag_test_dataset`, `supplement`, `bridge`, `five_zones`), LLM tắt. Grid search độ phủ × cosine dense × ngưỡng chặn dense.
   - Dense **không tách được** câu cần từ chối: các câu này có cosine 0,80–0,88, trong khi câu en/zh cần trả lời thấp tới 0,78. Mọi ngưỡng *chặn* theo dense đều chặn nhầm trước khi chặn đúng, nên không dùng.
   - Chỉ giữ luật *nới*. Khi không có khái niệm đặc thù, câu qua cổng nếu một đoạn top-3 có độ phủ ≥ `rag_gate_dense_cov` (0,70), có ít nhất 1 cụm từ khớp và cosine ≥ `rag_gate_dense_min` (0,85). Hai ngưỡng nằm trong `config.py`. Chế độ sparse giữ luật cũ.
   - Kết quả trên 186 câu: chặn nhầm giảm từ 2 xuống 1 (RAG-011 qua; RAG-039 vẫn bị chặn vì thực thể lạ IMG015). Câu cần từ chối không đổi: 14 bị chặn, 7 lọt (BR-24, 25, 29 lọt ở cổng; RAG-048, 049, 050; monument-13). Ngưỡng là đầu chặt nhất của khoảng hoà (độ phủ 0,60–0,74, dense 0,82–0,85) nhưng chỉ dựa trên một ví dụ, nên biên độ hẹp.
   - BR-14 qua cổng. BR-30 vẫn bị chặn ở cổng dữ liệu thời gian thực.
3. **Reranker (loại).**
   - Chạy với `RAG_RERANK_ENABLED=true`, `RAG_RERANK_TOP_K=12` (biến môi trường, không sửa `.env`). Model ONNX int8 nạp được (`reranker_ready: true`). RAM đỉnh của tiến trình eval là 2,3 GB, cộng Ollama 2,3 GB.
   - Riêng bước rerank mất trung vị 4,9 s/câu trên CPU. p95 tăng từ 10,6 s lên 17,5 s (+6,9 s, ngưỡng cho phép là 1,5 s). p50 tăng từ 5,8 s lên 11,2 s.
   - Chất lượng giảm: điểm 18 → 17, trích dẫn 0,798 → 0,635. BR-12 và BR-26 chuyển sang sai, BR-17 chuyển sang đạt. Câu cần từ chối không đổi: BR-24 và BR-25 vẫn lọt.
   - Không đổi code: `rag_rerank_enabled` vẫn mặc định `false`. Muốn thử lại thì nên giảm `RAG_RERANK_TOP_K` hoặc độ dài đầu vào, hoặc dùng máy có GPU.
4. **JSON Schema cho Ollama.**
   - `rag_service.answer_schema(ctx)` truyền vào tham số `format` thay cho `"json"` ở đường sinh câu trả lời. Khoá `answer` đứng đầu. `used_sources` và `used_images` là enum các nhãn có trong context (không có ảnh thì `maxItems: 0`). `confidence` là enum `low/medium/high`. Nhánh chọn câu vốn đã dùng schema.
   - `llm_service.chat` ép `temperature = 0` khi Ollama chạy cục bộ (`local_llm`), kể cả khi `LOCAL_FAST_MODE=false`.
   - Điểm bộ Cầu không đổi, vì 29/30 câu đi qua nhánh chọn câu. BR-20 trả đúng output như trước, vẫn thiếu chữ Bắc/Nam.
   - Thử thêm 8 câu en/zh của `rag_test_dataset` qua đường sinh: cả 8 đều trả JSON hợp lệ, không có cảnh báo nhãn lạ. RAG-026 bị chặn vì `ungrounded_numbers:12m` (kiểm tra của Prompt 1). RAG-U02 từ chối đúng.
   - Test mới: `test_local_ollama_gets_schema_format_and_zero_temperature`. Backend đạt 165/165.
5. **Trích nguyên văn trước khi trả lời (hoàn tác).**
   - Đã thử: với câu `simple` ở đường sinh, schema có thêm `quote_source` (enum nhãn) và `quote` trước `answer`. Backend kiểm tra câu trích có nguyên văn trong đoạn đó (bỏ qua khác biệt khoảng trắng, ngoặc kép, nhãn; tối thiểu 12 ký tự). Thiếu câu trích hợp lệ thì từ chối với `unverified_quote`.
   - Điểm giữ 18/30 nhưng trích dẫn giảm từ 0,798 xuống 0,760. BR-20 tệ hơn: model chép đúng câu có thật nhưng là câu về nhịp cầu, rồi trả lời "7" thay vì "450 tấm ván và 444 tấm ván". Câu trích hợp lệ không bảo đảm câu trả lời đúng.
   - Trên 8 câu en/zh: RAG-025 (zh, "5 km", vốn đúng) bị từ chối nhầm, vì model 3B không chép nguyên văn được câu tiếng Việt khi trả lời tiếng Trung. RAG-026 chuyển từ từ chối sang trả lời "1962".
   - Hoàn tác toàn bộ: code, mock trong `conftest.py` và test. Nhánh trích xuất (29/30 câu Cầu) vốn đã trả nguyên văn câu tư liệu kèm `[S#]`. Có thể thử lại với model 7B.

## 13/12/2026 - Quy tac dinh dang 3 phan, nguon cuoi, nguon lech nhau (guide mode)
- Them `GUIDE_FORMAT_RULES`/`GUIDE_WORDS`/`GUIDE_MAX_STATEMENTS` vao `services/prompts.py`, dung chung cho prompt v2, Groq, Ollama; schema toi da 6 statement. Khong sua kiem tra bang chung.
- pytest 308 passed, 12 skipped. Thu 4 cau khu cau tren Groq: 2/4 dung cau truc, 1 lan cau "vi sao" bi tu choi boi kiem actor/quote. Frontend chua ve markdown. Chi tiet: docs/bao-cao/rag-chatbot/GUIDE_FORMAT_3_PHAN_NGUON_BAO_CAO.txt
