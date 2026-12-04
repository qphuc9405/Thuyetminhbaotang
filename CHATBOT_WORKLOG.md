# Nhật ký cải thiện chatbot

Theo lộ trình trong [LO_TRINH_CAI_THIEN_RAG.md](LO_TRINH_CAI_THIEN_RAG.md). Mỗi bước ghi việc đã làm, số liệu đo và các lượt sai.

## Bước 1 (Prompt A): Bộ đo hội thoại nhiều lượt và độ trễ

Đã làm:
- `museum-guide/tests/evaluation/conversation_cases.json`: 20 hội thoại, 46 lượt (15 tiếng Việt, 3 tiếng Anh, 2 tiếng Trung). Mọi `context` đã được kiểm là phạm vi hợp lệ trong `ContextManager`. Dữ kiện mong đợi lấy từ nội dung trong `knowledge_base/zones.json`.
  - Loại lượt (`kind`): `start`, `pronoun` (nó, bà ấy, ông ấy, họ, lúc đó, ở đó, it, they, 它, 当时), `followup`, `more` (kể kỹ hơn), `why` (vì sao vậy), `same_zone_switch` (đổi hiện vật cùng khu, có "so với lúc nãy"), `topic_change` (đổi khu/chủ đề, có `forbid_terms` là tên đối tượng cũ), `out_of_kb` (câu ngoài kho ở lượt 2, `answerable=false`).
- `museum-guide/scripts/run_conversation_eval.py`: gửi từng lượt qua `POST /api/chat/stream` với cùng `session_id` trong một hội thoại, đo TTFT (sự kiện `delta`/`reset` đầu), tổng thời gian (`done`), đọc `server_timing`, chấm expect/forbid/từ chối, đếm `llm_rate_limited`. Ghi `turns.jsonl` và `summary.json` vào `--out`.
- Token usage: `LLMResult.usage` lấy từ `usage` (gói thường) hoặc `x_groq.usage` (mẩu stream cuối của Groq); `rag_service` ghi `trace["llm_usage"]` (cộng cả lần repair). Payload API không đổi, nên script đo hội thoại chưa đọc được token; muốn đọc phải qua trace nội bộ.
- Test: `tests/test_llm_service.py::test_groq_usage_is_kept_for_trace_in_plain_and_streamed_calls`.

Cách chạy:

```bash
cd museum-guide
../.venv/bin/python scripts/run_conversation_eval.py --out /tmp/conv-eval-baseline --delay-seconds 3 --label "Mốc ban đầu"
```

Lưu ý khi đọc kết quả: ở mốc này, `chat.py` băm `session_id` theo zone + topic + item, nên các lượt `same_zone_switch` không thấy lịch sử lượt trước. Đó là lỗi Bước 3 (Prompt B) sẽ sửa.

Backend để đo phải chạy với `REQUIRE_TICKET_ACCESS=false` (biến môi trường, không sửa `.env`). Nếu cổng vé đang bật, `/api/chat` trả `login_required` và script dừng ngay, kèm hướng dẫn:

```bash
cd museum-guide/backend
REQUIRE_TICKET_ACCESS=false ../../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8077
```

### Mốc ban đầu

Chạy ngày 03/12/2026, `main` @ `7cd8dc2` cộng thay đổi Bước 1, Groq `openai/gpt-oss-120b`, `--delay-seconds 3`, 46 lượt.

| Chỉ số | Mốc ban đầu |
|---|---|
| Lượt đúng | 26/46 |
| Lượt đầu đúng | 14/20 |
| Lượt nối tiếp đúng (lượt ≥ 2, có đáp án) | 9/23 |
| Từ chối đúng (câu ngoài kho) | 3/3 |
| Từ chối nhầm (câu có đáp án) | 17/43 |
| TTFT p50 / p95 (s), chỉ tính lượt có bản nháp | 16.15 / 27.98 |
| Tổng p50 / p95 (s), mọi lượt | 10.89 / 24.53 |
| Server llm p50 / p95 (ms) | 7263 / 24497 |
| Server retrieval p50 / p95 (ms) | 17 / 48 |
| Số 429 | 1 (C05-3) |

Theo loại lượt: start 14/20, pronoun 6/13, same_zone_switch 0/4, topic_change 1/2, more 1/2, why 0/1, followup 1/1, out_of_kb 3/3.
Theo ngôn ngữ: vi 19/35, en 3/7, zh 4/4.

Lượt sai:
- Từ chối nhầm, trả về trong khoảng 0,02–0,07 s (bị chặn ở cổng bằng chứng trước khi gọi LLM): C02-1, C02-2, C03-2, C04-2, C05-2, C08-2, C09-3, C13-2, C15-1, C15-2, C15-3, C17-2, C17-3, C18-1.
- Từ chối nhầm sau khi gọi LLM: C05-1, C13-1.
- Lỗi 429, trả lời là thông báo model không khả dụng: C05-3.
- Thiếu dữ kiện mong đợi: C01-1 (giải thích Genève, không nêu cuộc sơn cầu 1958–1959), C06-2 (đáp "đồn công an, cảnh sát", không nêu Tổ Quốc tế 76), C16-2 (EN, không nêu 1958–1959; câu trả lời dùng chữ "border" cho vạch giữa cầu).

Nhận xét:
1. Lỗi lớn nhất là **từ chối nhầm ở cổng bằng chứng**. Lỗi này gặp cả ở lượt đầu, với dữ kiện có sẵn trong nội dung hiện vật: 450 tấm ván (C02-1), đôi rước dâu Hoàng Nghi (C15-1), chiều dài địa đạo Vịnh Mốc hỏi bằng tiếng Anh (C18-1). Thử `GET /api/search` không giới hạn phạm vi cũng không đưa đoạn có "450 tấm" hay "2.034 m" lên đầu. Đây là việc của Bước 2 (nguồn) và Bước 8 (truy xuất), không phải của Bước 3.
2. Câu nối tiếp ngắn có đại từ ("Nó dài bao nhiêu mét?", "Bà ấy được phong…", "Vì sao vậy?", "When did they…") phần lớn bị từ chối ngay. Có vẻ lịch sử chưa giúp truy vấn tìm đủ bằng chứng. Bước 3 sẽ xử lý.
3. Đổi hiện vật trong cùng khu (same_zone_switch) đúng 0/4, khớp với lỗi đã biết: session bị băm theo cả item.
4. Gần như không có stream thật: TTFT xấp xỉ tổng thời gian ở mọi lượt có bản nháp, nghĩa là bản nháp đầu tiên chỉ tới ngay trước `done`. TTFT p50 cao hơn tổng p50 vì các lượt từ chối nhanh không có bản nháp nên không được tính vào TTFT.
5. Token usage chỉ ghi trong trace nội bộ, chưa có trong bảng này.

Dữ liệu thô (thư mục tạm, có thể bị xoá): `/tmp/claude-1000/-home-phuc-cnpm-Thuyetminhbaotang/bc311ab5-09a6-472b-94e0-9d3a25dc54fb/scratchpad/conv-baseline/turns.jsonl` và `summary.json`.

## Bước 2 (Prompt F): Lấp nguồn rỗng, nhập văn kiện gốc, ghi chú tên hành chính

Ngày 03/12/2026. Chưa duyệt nguồn nào sang `reviewed_verified`.

### Kho làm việc

- `.env` trước đây trỏ thẳng vào snapshot Git `museum-guide/data/published/museum-guide.db`. Theo lựa chọn của bạn, tôi đã sao kho này sang **`museum-guide/data/imports/museum.db`** (Git bỏ qua) và trỏ `.env` tới đó:
  `DATABASE_URL=sqlite:////…/museum-guide/data/imports/museum.db`, `VECTOR_DB_PATH=…/museum-guide/data/imports/chroma`.
  Snapshot Git giữ nguyên. Bản `.env` cũ nằm ở scratchpad (`env.before-step2`). Muốn quay lại thì sửa hai dòng trên.
- Duyệt xong, cập nhật snapshot bằng `.venv/bin/python tools/publish_knowledge.py --source museum-guide/data/imports/museum.db`. Lệnh này ghi đè `data/published/museum-guide.db` và `museum-guide.json`.
- Tệp nhập, script dựng tệp (`build_step2.py`), văn bản thô và kết quả eval nằm trong `museum-guide/data/imports/step2/` (Git bỏ qua, vì có trích đoạn báo chí).

### Nguồn rỗng (16) và kết quả

| Nguồn | URL tải | Kết quả | Chunk |
|---|---|---|---|
| DOC003 FRUS d1035 | history.state.gov | Nhập đầu văn bản, ghi chú biên tập FRUS và Chương I Điều 1 (đúng phần danh mục ghi). Không nhập toàn văn để khỏi trùng bản Wikisource | 2 |
| DOC004 FRUS d1038 | history.state.gov | Toàn văn Tuyên bố cuối cùng 21/7/1954, mỗi đoạn một chunk (`Paragraph 1`–`13`) | 14 |
| DOC005 PDF LHQ | peacemaker.un.org | **Không nhập**: tải được (gói Hiệp định Genève 1954), nhưng phần Tuyên bố cuối cùng trùng văn bản với DOC004 | 0 |
| WEB007 VietNamNet | ok | Trích 12 đoạn | 5 |
| WEB008 Nhân Dân | ok (gzip) | Trích 8 đoạn; bỏ đoạn ghi Hiệp định "ký kết 21/7/1954" | 4 |
| WEB009 SGGP | ok | Trích 5 đoạn | 4 |
| WEB010 Nhân Dân chuyên đề | ok | Trích 12/44 đoạn (vĩ tuyến 18 → 17, các mốc 13/7, 19/7, đêm 20/7) | 4 |
| WEB011 Nhân Dân Vịnh Mốc | ok | Trích 10/45 đoạn | 6 |
| WEB012 VTV (.doc) | ok, chuyển bằng LibreOffice | Trích 4 đoạn; bỏ đoạn ghi "114 địa đạo dài 2.000km", trái với số 2.034 m ở các nguồn khác | 2 |
| WEB013 Nhân Dân | ok (gzip) | Trích 6 đoạn (o Thảo, du kích bơi vượt sông, Hoàng Thị Chẩm) | 4 |
| WEB015 Pháp Luật | ok | Trích 7 đoạn | 3 |
| WEB016 Báo Văn Hóa | **404**, không có bản lưu Wayback | Không nhập | 0 |
| WEB017 Nhân Dân chuyên đề | ok | Trích 10 đoạn | 4 |
| WEB018 LSVN | ok | Trích 4 đoạn | 3 |
| WEB019 Nhân Dân chuyên đề | ok | Trích 8 đoạn | 4 |
| WEB020 GD&TĐ | ok (gzip) | Sapo và 5 chú thích ảnh TTXVN | 1 |

Kết quả: 14/16 nguồn có nội dung. Hai nguồn còn rỗng là DOC005 (trùng DOC004) và WEB016 (404).
Bài báo chỉ nhập trích đoạn liên quan kèm URL. Gắn phạm vi tham quan: WEB009, WEB010, DOC003, DOC004, Wikisource → `museum/topic-1/hiep-dinh`; WEB011 → `topic-2/dia-dao`; WEB012 → `topic-2/bom-dan`; WEB013 → `topic-3/do-du-kich`; WEB015 → `topic-4/hoang-thi-cham`; WEB019 → `topic-4/sum-hop`; WEB017, WEB018, WEB020 → `topic-4`.

### Nguồn mới

- `IMP-6520489500b7ca7e03cd466d56a0`: Hiệp định đình chỉ chiến sự ở Việt Nam 20/7/1954, toàn văn tiếng Anh từ Wikisource. Có 47 điều và phần chữ ký, 52 chunk (`--max-chars 2000`; điều 15, 16, 17… dài nên tách 2 chunk), `provision` = `Article N`. Wikisource ghi nhầm tiêu đề Điều 15 thành "Article 16"; tôi sửa nhãn theo FRUS d1035, nội dung giữ nguyên kể cả lỗi OCR ("DELTEII", "he evacuated").
- `IMP-9672a887d79ed0e9ead666644165`: CURATOR_NOTE "Tên hành chính theo thời kỳ", 2 chunk. Thời kỳ lịch sử: huyện Vĩnh Linh/Gio Linh, xã Vĩnh Thành (WEB007), QĐ 2383/QĐ-TTg (WEB007), Vĩnh Thạch → Kim Thạch (WEB011), Phong Bình/Gio An/Hải Thái (WEB017). Hiện nay: theo Nhân Dân 16/4/2026, các xã Vĩnh Thủy, Cửa Tùng (bờ bắc) và Cồn Tiên, Bến Hải (bờ nam), cùng thôn Hiền Lương thuộc xã Cửa Tùng. Có ghi "cần đối chiếu nghị quyết sắp xếp đơn vị hành chính".

### Thay đổi code

- `app/services/document_import.py`: `provision_of()` điền `chunks.provision` khi tên mục kết thúc bằng `Article N` / `Điều N` / `Paragraph N` / `Đoạn N`. Không đổi chunk_id hay revision của dữ liệu đã nhập. Có test `test_provision_is_taken_from_article_or_paragraph_section_titles`.
- Lưu ý cho lần nhập sau: khi dùng `existing_source_id` phải ghi lại `title` trong metadata, nếu không CLI đặt tiêu đề bằng tên tệp. Các tệp ở bước này đã giữ tiêu đề và `classification` cũ.

Batch: `87a5b131cda64b2dbcae735e56f3b193` (văn kiện), `6c42b7f71c6c44a791d40c547f53055b` (bài báo và ghi chú). Backup ở `museum-guide/data/imports/museum.db.kb-backups/`.

### Chroma và retrieval eval (`--mode hybrid`, `rag_test_dataset.json`, 60 câu)

`./run.sh build-index` trên kho làm việc cho ra 812 bản ghi, bằng trước, vì chunk chờ duyệt bị loại khỏi truy xuất.

| Chỉ số | Trước (snapshot) | Sau nhập (pending) | Giả định: duyệt hết 16 nguồn (chỉ trong bản sao tạm) |
|---|---|---|---|
| Số chunk được truy xuất | 812 | 812 | 926 |
| Recall@3 | 0.645 | 0.645 | 0.600 |
| Recall@5 | 0.726 | 0.726 | 0.699 |
| Recall@10 | 0.818 | 0.818 | 0.808 |
| MRR | 0.578 | 0.578 | 0.568 |
| NDCG@5 | 0.525 | 0.525 | 0.512 |
| Hit@5 | 0.796 | 0.796 | 0.776 |
| Abstention accuracy | 0.636 | 0.636 | 0.636 |
| Câu có đáp án qua cổng | 0.980 | 0.980 | 0.959 (thêm RAG-042) |
| Độ trễ p95 (ms) | 21 | 23 | 23 |

Cột "giả định" đo trên bản sao trong scratchpad, đã duyệt thử ở đó rồi reindex. Kho làm việc vẫn để mọi nguồn ở pending.
Bộ câu hỏi chuẩn chỉ gắn nhãn nguồn cũ, nên một phần mức giảm là do nguồn mới chen vào top-5 mà không được tính là liên quan. Hai điểm cần lưu ý khi duyệt:
1. **WEB008** đứng đầu top-5 cho RAG-003, RAG-028, RAG-047 ("vì sao cầu hai màu"). Đoạn của bài ghi "bắc sơn lại màu xanh thì bờ nam sơn vàng… kéo dài mãi đến 1960 thì giữ nguyên 2 màu xanh-vàng", trái với sách SRC001 (16/1/1959, bờ Nam sơn xanh) và trái với nội dung hiện vật. Bài còn ghi lá cờ 96 m² (sách ghi 134 m²). **Khuyến nghị: không duyệt WEB008, hoặc chỉ duyệt sau khi thêm ghi chú đối chiếu.**
2. Toàn văn Hiệp định (11 lượt vào top-5) và DOC004 (5 lượt) lấn các câu chung chung tiếng Anh, ví dụ RAG-042 "How did people in the two zones keep in touch…" bị chặn ở cổng. Đây là việc của Bước 8 (tinh chỉnh truy xuất), không phải lỗi dữ liệu.

### Việc của bạn

- Đọc và duyệt từng nguồn: `kb review <ID> --status approved|rejected --reviewer "…" --note "…" --apply`, sau đó `./run.sh build-index` và khởi động lại backend.
- Các đoạn cần đối chiếu khi duyệt: WEB008 (như trên); WEB015 (lời kể "đêm 31/3/1972 địch tháo chạy", hiện vật ghi đêm 31/3 đến 2/4/1972); WEB010 (đoạn 38 ghi "rạng sáng 21/7/1954 Hiệp định được ký… thời gian ghi 24 giờ ngày 20/7"); CURATOR_NOTE (đối chiếu nghị quyết sắp xếp xã năm 2025).

## Bước 3 (Prompt B): Ngữ cảnh hội thoại

### Thay đổi
- **Một phiên cho mỗi khu.** `App.tsx` `sessionOf(key)` khoá theo khu. `chat.py` `_prepare` băm `session_id|zone:<zone_id>`. Đổi hiện vật hay chủ đề trong cùng khu vẫn thấy lịch sử, còn phạm vi truy xuất vẫn theo hiện vật. Sang khu khác là phiên khác.
- **Nhãn nơi hỏi và đánh dấu từ chối.** `repository.save_message(..., meta)` lưu `{"place": ...}` cho lượt khách và `{"insufficient": true}` cho lời từ chối, đặt cuối `content` sau ký tự phân cách `\x1f`. Không đổi lược đồ: bảng `chat_messages` không có migrate cột. `recent_messages` tách metadata ra, nên dòng cũ vẫn đọc được. `HISTORY_MESSAGES = 16` để sau khi lọc vẫn còn đủ 4 lượt.
- **Câu nối tiếp.** `_FOLLOWUP` nhận đại từ vi/en/zh. `conversation_subject()` lấy chủ thể của câu trước gồm tên riêng viết hoa, thuật ngữ glossary dạng tiếng Việt và nhãn nơi hỏi. `rq` = câu hiện tại + chủ thể. Riêng khi khách xin "kể kỹ hơn", vẫn ghép toàn văn câu trước như cũ.
- **Viết lại câu hỏi** (`RAG_QUERY_REWRITE`, mặc định `false`). `LLMService.quick_text` gọi một lần, timeout 1,5 s. Câu viết lại chỉ dùng để truy xuất. Khi lỗi thì quay về cách ghép chủ thể. Trace có `rewrite_query`, `rewrite_ms`, `rewrite_error`; `server_timing.rewrite` có khi bước viết lại thực sự chạy.
  - **Lệch so với lộ trình:** `llama-3.1-8b-instant` không có trong tài khoản Groq hiện tại (`/models` trả 11 model, không có llama). Mặc định `GROQ_REWRITE_MODEL=openai/gpt-oss-20b` (reasoning low, 0,4–1,3 s, viết đúng "Nó dài bao nhiêu mét?" → "Địa đạo Vịnh Mốc dài bao nhiêu mét?").
- **Lịch sử gửi model** (`history_for_model`): bỏ cặp lượt có câu trả lời là từ chối hoặc báo lỗi model, bỏ `[S#]/[I#]`, giữ tối đa 4 lượt, cắt câu trả lời còn 400 ký tự. Câu hỏi cũ có tiền tố `[nơi hỏi]`. Với câu nối tiếp, user message có thêm dòng `CONVERSATION SUBJECT` (chỉ để tham chiếu, không phải bằng chứng).
- Không đổi `evidence_ok`, `validate_guide_output`, `missing_evidence_fields`.

### Công cụ đo mới
- `scripts/run_conversation_gate_eval.py`: đo ngoại tuyến, không tốn quota. Dựng app thật với model giả, kiểm tra lượt có qua cổng bằng chứng không và ngữ cảnh có chứa `expect_terms` không. Ở lượt tiếng Anh/Trung, chỉ số ngữ cảnh chỉ để tham khảo, vì tư liệu là tiếng Việt.
- `scripts/compare_conversation_runs.py`: so sánh nhiều lượt đo thành một bảng.
- Sửa bộ chấm `run_conversation_eval.py` vì đã chấm sai hai lượt đúng. U+202F (khoảng trắng hẹp, Groq hay chèn giữa "7" và "ngày") nay được coi là dấu cách, và cụm tiếng Anh nhận đuôi -s/-ed/-ing ("destroy" khớp "destroyed"). Thêm `--rescore`; cả mốc ban đầu và lượt mới đều đã chấm lại bằng bộ chấm mới (mốc ban đầu không đổi, vẫn 26/46).

### Kết quả
Ngoại tuyến (cổng bằng chứng, 43 lượt có đáp án): qua cổng 29 → **32**; ngữ cảnh đủ cụm kỳ vọng 27 → **29**; lượt nối tiếp qua cổng 12 → **15/23**.

Trực tiếp (Groq, delay 4 s):

| Chỉ số | Mốc ban đầu | Sau B (rewrite tắt) | Sau B (rewrite bật) |
|---|---|---|---|
| Lượt đúng | 26/46 | **30/46** | chưa đo được |
| Lượt đầu đúng | 14/20 | 14/20 | |
| Lượt nối tiếp đúng | 9/23 | **13/23** | |
| Đại từ | 6/13 | **10/13** | |
| Đổi hiện vật cùng khu | 0/4 | 0/4 | |
| Đổi khu/chủ đề | 1/2 | 1/2 | |
| Từ chối đúng (ngoài kho) | 3/3 | 3/3 | |
| Từ chối nhầm | 17/43 | **13/43** | |
| Số 429 tới khách | 1 | 0 | |
| TTFT p50/p95 (s) | 16.15 / 27.98 | 16.56 / 26.18 | |
| Tổng p50/p95 (s) | 10.89 / 24.53 | 14.24 / 25.0 | |
| LLM máy chủ p50 (ms) | 7263 | 14211 | |

Lượt sửa được: C03-2, C04-2, C17-2, C17-3 (từ chối nhầm → đúng). Không lượt nào tụt.
LLM p50 tăng vì có thêm lượt tới được model, và backend tự thử lại 37 lần 429 trong log (hạn mức 8.000 token/phút), không phải do thay đổi của B.

**Rewrite bật chưa đo được.** Lượt đo đầu dùng llama-3.1-8b-instant (không có quyền) và chạm hạn mức ngày giữa chừng, nên đã huỷ. Hạn mức xem ở mục "Hạn mức Groq" bên dưới.

### Các lượt còn sai và nguyên nhân
- **Thiếu tư liệu đã duyệt:** C05 (2.034 m ở WEB011), C08-2 (Hoàng Thị Chẩm ở WEB013/WEB015), C13-2, C15 (sum họp 1973). Dữ kiện chỉ có trong nguồn Bước 2 còn `pending_review`. Ngay cả câu độc lập "Địa đạo Vịnh Mốc dài bao nhiêu mét?" cũng bị chặn, và hiện vật `dia-dao` có 0 đoạn trong phạm vi. Sẽ hết khi bạn duyệt nguồn.
- **Xếp hạng:** C02-1/C02-2. SRC003-L018 và SRC001-0432 (450/444 tấm) có trong top-5 nhưng coverage thấp nên không qua cổng. Đây là việc của Bước 8, không nới cổng.
- C06-2 (model trả lời về đồn công an thay vì Tổ 76), C16-2 (không nêu năm 1958/1959): câu trả lời có nguồn, nhưng chưa trúng ý bộ chấm.

## Bước 4 (Prompt G): System prompt v2 — code xong, chưa đo
- `services/prompts.py`: `GUIDE_SYSTEM_PROMPT_V2` (nguyên văn trong lộ trình), `build_system_prompt(lang, max_words, plan, tools_enabled, max_tool_rounds)`. Không có tool thì bỏ mục TOOLS. Với zh có thêm quy tắc giữ tên riêng; với khách mới có câu chào.
- `RAG_PROMPT_VERSION=v1|v2` (mặc định v1). v2 dùng chung cho Groq và Ollama ở guide mode, vẫn nối `TRUSTED ANSWER REQUIREMENTS`.
- `tests/test_prompts.py`: v2 có Genève 20/7–21/7, "không phải biên giới", tên hành chính; system prompt không chứa câu hỏi của khách; TOOLS chỉ xuất hiện khi bật.
- `run_llm_eval.py` thêm `--allow-cloud` (trước đây chỉ chạy với Ollama offline) và `--delay-seconds`. Mặc định không đổi.
- **Chưa đo v1/v2** vì hết quota ngày. Lệnh để đo xem cuối mục.

## Bước 5 (Prompt H): Agentic RAG hai pha — code xong, chưa đo
- `services/agent_tools.py`: 5 tool cục bộ là `search_archive`, `read_passage`, `get_exhibit`, `get_timeline`, `find_source_disagreements`, khai báo bằng JSON schema có `additionalProperties: false`. `EvidenceRegistry` cấp mã R1…R8 và không lộ chunk_id. Snippet dài tối đa 350 ký tự, kèm `"note": "untrusted archive data"`. Khi lỗi, tool trả `{"is_error": true}` chứ không ném ngoại lệ. Không dùng tool có sẵn của Groq.
- `LLMService.chat_with_tools`: chỉ Groq, không `response_format`. Lỗi 400 `tool_use_failed` được thử lại đúng một lần. 429 hay hết giờ thì báo lỗi ngay để bỏ qua pha 1.
- `RagService`: `RAG_AGENT_MODE=off|auto|always` (mặc định off), `RAG_AGENT_MAX_ROUNDS=3`, `RAG_AGENT_BUDGET_S=8`, `RAG_AGENT_MAX_PASSAGES=8`, `GROQ_REASONING_AGENT=low`. Chế độ auto chỉ chạy khi `answer_plan.kind` thuộc {cause, historical_explanation, comparison} hoặc `prof.kind` thuộc {story, period}.
  - **Quyết định thiết kế (an toàn):** pha 1 chỉ chạy khi truy xuất gốc **đã qua** cổng bằng chứng. Tool chỉ thay tập đoạn đưa vào pha viết (5 đoạn mồi + đoạn model tìm thêm), không bao giờ cứu được câu bị cổng chặn. Sau pha 1, mọi bước cũ vẫn chạy: `missing_evidence_fields`, `build_context`, lời gọi JSON statements, validate, repair, từ chối. Nếu model không gọi tool nào thì giữ nguyên ngữ cảnh cũ.
  - Trace `agent`: rounds, tool_calls (tên + tham số), ms, stop (model_done/max_rounds/budget/error), registry_refs, read_refs, usage. `server_timing` có thêm `agent`, `agent_rounds`, `tokens`.
- `/api/chat/stream` phát sự kiện `status` (vi/en/zh) theo tool đang chạy. Frontend (`mgChatStream` → `App` → `ChatDock`) hiện dòng trạng thái đó thay chữ "đang tìm"; câu trả lời chính thức vẫn chỉ lấy từ `done`.
- `tests/test_agent_rag.py` (8 test): search → read thì pha viết chỉ nhận đoạn trong Registry; tool_use_failed thì thử lại một lần rồi quay về pipeline cũ; 429 ở pha 1 thì quay về pipeline cũ; tool lạ hay ref sai chỉ báo lỗi cho model; câu ngoài kho bị từ chối trước mọi lời gọi tool; nhãn lạ vẫn bị loại; mode off không gửi tool; Registry giới hạn số đoạn và không lộ chunk_id. Có thêm test frontend cho dòng trạng thái.
- **Chưa đo 3 cấu hình** (v1/off, v2/off, v2/auto).

## Bước 6 (Prompt C): Tốc độ và chống 429 — code xong, chưa đo
- Cache: bỏ điều kiện `fast`, chỉ cache câu không nối tiếp và không có lịch sử gửi model. Khoá cache = (ngôn ngữ, câu chuẩn hoá, zone_id, topic_id, item_id). Vẫn chỉ lưu câu có nguồn và không có cảnh báo.
- `CHAT_PREWARM` (mặc định false), `CHAT_PREWARM_LANGS=vi`, `CHAT_PREWARM_DELAY_S=4`. `services/prewarm.py` hỏi tuần tự các câu gợi ý và dừng khi gặp 429. Câu gợi ý được sao ra `museum-guide/knowledge_base/prewarm_questions.json`; test frontend `prewarm_questions.test.ts` báo lỗi nếu bản JSON lệch với `suggestedQuestions.ts`. Mặc định chỉ tiếng Việt vì cả 3 ngôn ngữ (~66 câu × ~5.000 token) vượt hạn mức ngày.
- Mức suy luận theo loại câu: câu dữ kiện (lookup/time/architecture/followup) dùng `GROQ_REASONING_FACT=low` với trần 900 token; câu giải thích (cause/historical_explanation/comparison/meaning) dùng `GROQ_REASONING_EXPLAIN=medium`. Lượt repair dùng cùng mức. `trace.reasoning_effort`.
- Chống 429: `GROQ_FALLBACK_MODELS` (mặc định rỗng). Khi gặp 429 mà Retry-After > 5 s hoặc không có, gọi ngay model kế tiếp. Model bị khoá được nhớ tới hết Retry-After, và nếu header `x-ratelimit-remaining-tokens` thấp hơn kích thước yêu cầu thì chọn model dự phòng ngay từ đầu. Model thực dùng được ghi vào `trace.llm_model` và `payload.retrieval.llm_model`. Thêm `LLM_MAX_CONCURRENCY=2` (semaphore quanh lời gọi Groq).
- Frontend: khi gặp `llm_error:llm_rate_limited` (hoặc lỗi stream `llm_rate_limited`), hiện câu thân thiện vi/en/zh và nút "Thử lại sau N giây" đếm ngược 30 s.
- `tests/test_speed_429.py` (7 test) và 1 test frontend.

## Bước 7 (Prompt D): Chưa làm
Lộ trình chỉ làm bước này nếu sau H vẫn còn lỗi gán sai bên (chấm tay). H chưa đo được, nên chưa có căn cứ.

## Bước 8 (Prompt E): Tinh chỉnh truy xuất — một phần
- Hai lượt tìm facet chạy song song (`asyncio.gather` + `run_in_threadpool`), giữ thứ tự kết quả. Trace có `facet_ms` và `dense_ms` (thời gian mã hoá E5 + truy vấn Chroma).
- `run_retrieval_eval.py --mode hybrid` trên kho làm việc (thư mục tạm): Recall@5 0.726, Hit@5 0.796, NDCG@5 0.525, abstention 0.636, p95 21 ms, giống Bước 2.
- **Chưa so được `--rerank`:** model `BAAI/bge-reranker-v2-m3` chưa tải (`data/models/reranker` không có). Lệnh tải: `./run.sh setup-online --reranker` (~2 GB; lệnh này cũng cài thư viện và dựng chỉ mục; phải dừng backend trước). Chưa đề xuất bật `RAG_RERANK_ENABLED`.

## Hạn mức Groq (đo 03/12/2026)
- Header: 8.000 token/phút, 1.000 request/ngày. Thông báo 429: **200.000 token/ngày (TPD)**, cửa sổ trượt 24 giờ.
- Một lời gọi chính tốn khoảng 5.000 token (Groq ghi "Requested 5086"). Nghĩa là **mỗi ngày đo được khoảng 35–40 lượt**, chưa đủ một lượt đo hội thoại đầy đủ (46 lượt, ~33 lượt tới model).
- Còn cần ít nhất 6 lượt đo: B rewrite bật, G v2 (hội thoại + 20 câu llm eval), G v1 llm eval 20 câu, H v2/auto, C lượt 10 câu không delay. Theo hạn mức hiện tại, việc này mất khoảng 5–6 ngày.

### Lệnh đo (chạy khi còn quota)
```bash
cd museum-guide/backend
# backend đo riêng; đổi biến theo cấu hình cần đo
REQUIRE_TICKET_ACCESS=false RAG_QUERY_REWRITE=true RAG_PROMPT_VERSION=v1 RAG_AGENT_MODE=off \
  ../../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8077
# terminal khác
cd museum-guide
../.venv/bin/python scripts/run_conversation_eval.py --out /tmp/conv-X --label "..." --delay-seconds 40
../.venv/bin/python scripts/run_llm_eval.py --allow-cloud --limit 20 --delay-seconds 40 --out /tmp/llm-X
../.venv/bin/python scripts/compare_conversation_runs.py "Mốc=/tmp/conv-baseline" "X=/tmp/conv-X" --changed
```
`--delay-seconds 40` giữ dưới 8.000 token/phút.

## File thay đổi ở Bước 3–8 (chưa commit)
- Backend: `app/api/chat.py`, `app/config.py`, `app/main.py`, `app/database/repository.py`, `app/services/{rag_service,llm_service,retrieval_service}.py`, mới: `app/services/{prompts,agent_tools,prewarm}.py`, `.env.example`.
- Test backend: `tests/test_rag_pipeline.py` (sửa 1 assert, thêm 6 test), mới: `tests/{test_prompts,test_agent_rag,test_speed_429}.py`.
- Frontend: `src/{App,ChatDock}.tsx`, `src/{mg,i18n}.ts(x)`, `src/__tests__/app.test.tsx` (sửa assert phiên cùng khu, thêm test trạng thái và 429), mới: `src/__tests__/prewarm_questions.test.ts`.
- Dữ liệu và script: `museum-guide/knowledge_base/prewarm_questions.json`, `scripts/{run_conversation_gate_eval,compare_conversation_runs}.py`, `scripts/run_conversation_eval.py` (bộ chấm, `--rescore`), `scripts/run_llm_eval.py` (`--allow-cloud`, `--delay-seconds`).
- Kết quả test: backend 247 passed, 12 skipped; frontend 99 passed; `tsc --noEmit` sạch.

## Cập nhật 04/12/2026

### Đo trực tiếp: Bước 3 (rewrite bật) + Bước 6 (mức suy luận theo loại câu)
Cấu hình: code hiện tại, `RAG_QUERY_REWRITE=true` (gpt-oss-20b), prompt v1, agent off, delay 40 s.
Kết quả lưu ở `museum-guide/data/imports/eval-runs/2026-12-04-conv-B-C-rewrite-on/` (gitignored). Dữ liệu thô của mốc ban đầu và lượt B tắt nằm trong scratchpad cũ và đã bị dọn; số tổng hợp của hai lượt đó vẫn còn ở bảng phía trên.

| Chỉ số | Mốc ban đầu | Sau B (rewrite tắt) | Sau B+C (rewrite bật) |
|---|---|---|---|
| Lượt đúng | 26/46 | 30/46 | 28/46 (2 lượt mất do 429 ở cuối) |
| Lượt nối tiếp đúng | 9/23 | 13/23 | 11/23 |
| Từ chối đúng (ngoài kho) | 3/3 | 3/3 | 3/3 |
| Từ chối nhầm | 17/43 | 13/43 | 15/43 (gồm 2 lượt 429) |
| TTFT p50/p95 (s) | 16.15 / 27.98 | 16.56 / 26.18 | **1.5 / 6.08** |
| Tổng p50/p95 (s) | 10.89 / 24.53 | 14.24 / 25.0 | **1.21 / 5.97** |
| LLM máy chủ p50/p95 (ms) | 7263 / 24497 | 14211 / – | **909 / 4542** |
| Token mỗi lượt p50/p95 | ~5.000 | ~5.000 | **3195 / 3676** |
| Viết lại câu hỏi p50/p95 (ms) | – | – | 672 / 1266 (20 lượt) |

Nhận xét:
- Tốc độ cải thiện lớn nhờ Bước 6: câu dữ kiện dùng reasoning `low` với trần 900 token, ít bị 429 theo phút hơn, và delay 40 s. Token mỗi lượt giảm khoảng 35%, nên mỗi ngày đo được khoảng 60 lượt thay vì khoảng 40.
- Rewrite bật **chưa cho thấy lợi ích**: thêm khoảng 0,7 s mỗi câu nối tiếp mà điểm không tăng. **Khuyến nghị: giữ `RAG_QUERY_REWRITE=false`.** Hai lượt đo khác nhau cả cấu hình Bước 6, nên đây chưa phải A/B sạch.
- C13-1 ("Căn cứ Dốc Miếu bị chiếm vào ngày nào?") đúng ở lượt B tắt nhưng bị từ chối lần này. Câu vẫn qua cổng, nên khả năng cao là câu trả lời viết ở reasoning `low` không qua bước kiểm nguồn. Cần trace để xác nhận (lượt sau).
- C20-1/C20-2 dính 429 do hết hạn mức ngày. Groq báo "Used 197302", vì cửa sổ 24 giờ còn tính cả phần đã dùng tối 03/12.

### Sửa thêm (Bước 3/8, không nới cổng)
- Glossary thêm khái niệm `planks` ("tấm ván", "tấm gỗ", "ván mặt cầu" / planks / 木板). Câu "Nửa cầu phía Bắc có bao nhiêu tấm ván?" trước đây không khớp thuật ngữ nào nên cổng đòi độ phủ từ vựng ≥ 0,8; nay được tính như khái niệm đặc thù. Retrieval eval hybrid không đổi: Recall@5 0.726, abstention 0.636, NDCG@5 0.525 → 0.522.
- `_FOLLOWUP` nhận thêm "lúc nãy / khi nãy / ban nãy / vừa rồi / so với lúc nãy…".
- Câu nối tiếp ở hiện vật khác trong cùng khu được tìm thêm trong phạm vi hiện vật của lượt trước (lưu `ctx` cùng nhãn nơi hỏi). Mốc hiện vật hiện tại (`anchor_ids`) giữ nguyên, nên câu "hiện vật này" vẫn phải dẫn đúng hiện vật đang xem.
- Bộ đo ngoại tuyến (`data/imports/eval-runs/2026-12-04-gate/`): qua cổng 32 → **34/43**, ngữ cảnh đủ cụm kỳ vọng 29 → **31/43**, đổi hiện vật cùng khu 1/4 → **2/4** (C02-2, C06-2).
- C17-3: bộ chấm thêm "collapse / hit by a bomb / bombed", vì câu trả lời "hit by a bomb, causing it to collapse" là đúng.
- Test mới: `test_followup_after_item_switch_also_searches_previous_item_scope`. Backend 248 passed, 12 skipped.

### Nguyên nhân còn lại của từ chối nhầm (không sửa bằng code được)
`dia-dao` chỉ trích WEB011; `tai-thiet` trích WEB017 và WEB019; dữ kiện sum họp 1973 nằm ở WEB009/WEB019; Hoàng Thị Chẩm ở WEB013/WEB015. Tất cả còn `pending_review`, nên phạm vi các hiện vật này rỗng. Các lượt C05, C08-2, C13-2, C15, C18-1 chỉ hết khi các nguồn này được duyệt.

### Công cụ đo cho các bước còn lại
- `scripts/run_config_eval.sh <out> <conv|llm|both|cause|all> KEY=VALUE…`: bật backend riêng ở cổng 8078 với biến của cấu hình, đo, rồi tắt. `cause` chạy các câu nguyên nhân RAG-015/028/047.
- `scripts/export_cause_transcripts.py --out x.md "v1=…" "v2=…"`: xuất transcript câu "vì sao" của nhiều cấu hình, kèm ô chấm tay.

### Lịch đo còn lại (khoảng 60 lượt mỗi 24 giờ)
| Lượt | Lệnh | Lượt gọi model |
|---|---|---|
| G-v1 | `scripts/run_config_eval.sh data/imports/eval-runs/g-v1 llm RAG_PROMPT_VERSION=v1` rồi `… g-v1 cause RAG_PROMPT_VERSION=v1` | ~23 |
| G-v2 | `scripts/run_config_eval.sh data/imports/eval-runs/g-v2 all RAG_PROMPT_VERSION=v2` | ~58 |
| H-auto | `scripts/run_config_eval.sh data/imports/eval-runs/h-auto all RAG_PROMPT_VERSION=v2 RAG_AGENT_MODE=auto` | ~65 + tool |
| C-10 câu | `DELAY=0 LLM_LIMIT=10 scripts/run_config_eval.sh data/imports/eval-runs/c-burst llm` | 10 |
Lượt v1/off đầy đủ đã có ở trên (Sau B+C), nên không chạy lại hội thoại cho v1.
