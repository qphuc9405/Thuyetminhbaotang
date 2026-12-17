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

### Kết quả tối 04/12 (21:44–22:30)
**G-v1** (`data/imports/eval-runs/g-v1/`, prompt v1, agent off, rewrite off, delay 40 s), bộ 20 câu `run_llm_eval`:

| Chỉ số | G-v1 |
|---|---|
| Câu trả lời / từ chối | 20 / 0 |
| citation_page_accuracy | 0.554 |
| completeness_keywords | 0.525 |
| abstention_accuracy / language_match | 1.0 / 1.0 |
| valid_label_rate / warning_rate | 1.0 / 0.0 |
| Thời gian trung bình | 2.62 s (p50 ~1.5 s; RAG-003 15.5 s) |
| Lượt 429 | 0 |

Đây là mốc so sánh cho G-v2 (chưa có lượt Groq nào của bộ 20 câu trước đó). Ba câu "vì sao" (RAG-015/028/047) đều được trả lời, transcript ở `g-v1/cause/traces.jsonl`; chờ chấm tay cùng v2.

**C13-1 đã trace xong, không phải lỗi reasoning.** Model trả `{"statements":[]}` (tự từ chối). Thử nâng reasoning lên `medium` cho lần hỏi lại: vẫn rỗng, tốn gấp đôi token. Nguyên nhân thật: ngày chiếm Dốc Miếu (31/3–1/4/1972) chỉ có trong các đoạn KC-… còn `pending_review`. Các đoạn SRC001 đã cho dùng (`ocr_unverified`) nhắc Dốc Miếu nhưng không có ngày này. Từ chối là **đúng theo dữ liệu hiện tại**. Lượt B tắt trả lời được có lẽ nhờ lấy năm từ đoạn khác, nên không nên coi đó là chuẩn. Đã bỏ thử nghiệm nâng mức, code giữ nguyên (backend 248 passed, 12 skipped). C13-1 xếp vào nhóm "chờ duyệt nguồn".

Sửa nhỏ: `run_config_eval.sh` đổi thư mục kết quả sang đường dẫn tuyệt đối, vì script `cd backend` trước khi ghi log nên đường dẫn tương đối hỏng.

Quota: tối nay dùng khoảng 90K/97K token được trả lại. Lịch tiếp:
- **Sau ~10:00 ngày 05/12** (khoảng 100K): G-v2 phần `llm` rồi `cause` (~23 lượt), để so ngay với G-v1.
- **Sau ~21:45 ngày 05/12**: G-v2 phần `conv` (~35–46 lượt). Sau đó mới đến H-auto và lượt C.

### Kết quả sáng 05/12: G-v2 so với G-v1 (bộ 20 câu + 3 câu "vì sao")
Lượt chạy 10:14–10:30 (`data/imports/eval-runs/g-v2/`), không có 429.

Sửa bộ chấm `run_llm_eval.py`: dùng `kw_fold` cho độ đủ ý. Hàm này coi U+202F/U+00A0 là dấu cách, U+2010–2015 là '-', rồi bỏ hẳn khoảng trắng. Trước đó, "13‑8‑1954" (gạch nối không ngắt) và "89 m" bị chấm là thiếu, dù câu trả lời đúng. Hai lượt được chấm lại bằng cùng bộ chấm mới:

| Chỉ số | v1 | v2 |
|---|---|---|
| completeness_keywords (bộ chấm cũ) | 0.525 | 0.475 |
| completeness_keywords (chấm lại) | **0.933** | **0.892** |
| citation_page_accuracy | 0.554 | 0.552 |
| abstention / language / valid label | 1.0 / 1.0 / 1.0 | 1.0 / 1.0 / 1.0 |
| Thời gian trung bình (s) | 2.62 | 2.95 (RAG-003 24.9 s) |

Khác biệt theo từ khóa: v2 thiếu "120m" ở RAG-001 (bỏ chiều dài cầu 1928, thiếu thật). "chia đôi" (RAG-002) và "sơn cầu" (RAG-003) chỉ do diễn đạt khác ("chia làm hai phần", "sơn một nửa cầu"). v2 có thêm "5 Cao ủy" ở RAG-015.

Câu "vì sao" (`data/imports/eval-runs/cause-v1-v2.md`, có ô chấm tay). Đối chiếu với SRC004-L001/L011/L020 (trong lời bà Hương, "ta" là phía Bắc, "địch" là chính quyền miền Nam):
- RAG-015: cả hai đúng. v2 thêm suy diễn nhẹ "chính phủ không còn khả năng duy trì cuộc chiến".
- RAG-028 (zh): **v2 tốt hơn**. v1 viết sai "北方把另一段刷成锈红色" (màu gỉ sắt là hiện trạng, không phải phía Bắc sơn). v2 nêu đúng đội của bà Hương cạo gỉ và sơn lại, và mỗi lần phía Nam đổi màu thì phía Bắc sơn lại.
- RAG-047: **cả hai sai chủ thể, v2 sai nặng hơn**. Cả hai gán "để khẳng định quyết tâm thống nhất" cho chính quyền miền Nam. v2 còn đảo bên: viết "phía Bắc (được bà Hương gọi là 'địch')" và "miền Nam sơn lại để cầu có một màu chung".

Lịch tiếp (đã gồm quy tắc ta/địch và sửa đoạn mở bài): sau ~11:00 ngày 06/12 chạy `g-v1-witness2 cause` và `g-v2-witness cause` (6 lượt) để xác nhận RAG-028, rồi chạy `g-v2 conv` (46 lượt × ~3.2K ≈ 150K token).

Nhận định: v2 chưa tốt hơn v1 rõ ràng. Lỗi gán nhầm bên vẫn còn ở cả hai và bắt nguồn từ lời kể ngôi thứ nhất ("ta/địch") trong nguồn. Khuyến nghị **giữ `RAG_PROMPT_VERSION=v1` làm mặc định** cho đến khi có kết quả hội thoại G-v2. Có thể thêm vào prompt một quy tắc: "trong lời trích nhân chứng, quy đổi 'ta/chúng ta/địch' sang đúng bên theo người kể trước khi viết". Đây là thay đổi prompt, không nới bước kiểm nguồn. Chưa làm, để giữ lượt đo sạch; chờ người dùng quyết định.

### Quy tắc quy đổi "ta/địch" (người dùng đồng ý 05/12)
- `prompts.WITNESS_PRONOUNS` được chèn vào cả prompt v1 (Groq) lẫn v2. Nó thay câu cũ "Resolve witness pronouns using the whole context…" (v1) và "Resolve pronouns in testimony only when the passage makes it explicit" (v2). Nội dung: trong lời kể ngôi thứ nhất, "ta/chúng ta/we" là phía người kể, "địch/họ" là phía đối lập; xác định phía người kể từ đoạn nguồn rồi gọi đúng tên; nếu đoạn không cho biết thì giữ nguyên lời người kể, không đoán bên. Test mới `test_witness_pronoun_rule_is_in_v2_prompt`; backend 249 passed, 12 skipped.
- Đo lại 3 câu "vì sao" với v1 + quy tắc (`data/imports/eval-runs/g-v1-witness/`, so sánh ở `cause-witness.md`):
  - RAG-015: vẫn đúng.
  - RAG-047: **đã đúng hoàn toàn**. Chính quyền miền Nam sơn nửa cầu màu xanh; phía Bắc (bà Hương) sơn nửa còn lại "để khẳng định quyết tâm thống nhất"; mỗi khi miền Nam đổi màu thì phía Bắc sơn lại.
  - RAG-028 (zh): **vẫn sai, đảo bên theo kiểu khác**. Câu trả lời gọi phía Bắc là "敌对" và đặt đội bà Hương về phía Nam. Bản v1 trước đó cũng sai câu này. Đã trace ngoại tuyến (không gọi model): ngữ cảnh của câu tiếng Trung có SRC004-L011 ("phía Nam sơn màu xanh, nửa còn lại màu gỉ sắt… nhiệm vụ của bà Hương là cạo gỉ sắt") và L020 ("Hễ địch tạo ra 2 màu… ta lập tức sơn"), nhưng **thiếu L001**. L001 là đoạn duy nhất đối chiếu trực tiếp "chính quyền miền Nam đã sơn… chúng ta cũng sơn…". Câu tiếng Việt có L001. Đây là lỗi truy hồi, không phải lỗi prompt: thiếu L001 thì phía người kể chỉ suy được gián tiếp, và model đoán sai thay vì giữ nguyên lời người kể như quy tắc yêu cầu.
  - v2 + quy tắc dính 429 vì hết quota ngày (cửa sổ 24 giờ có cả lượt tối 04/12 và sáng 05/12), nên đã xoá kết quả không hợp lệ. Đo lại cùng lượt hội thoại G-v2.
- Mỗi cấu hình mới có 1 mẫu cho mỗi câu, nên đây chưa phải kết luận thống kê.

### Sửa truy hồi cho lời kể nhân chứng ở câu không phải tiếng Việt (tối 05/12, không tốn quota)
- `rag_service.py`: ở câu "vì sao" dùng bài báo làm đoạn chính, đoạn mở bài (giới thiệu người kể) trước đây chỉ được thêm khi câu hỏi có ≥ 2 từ trùng với đoạn mở bài. Câu tiếng Anh/Trung không có từ tiếng Việt nào trùng nên không bao giờ được thêm. Nay so bằng cả câu hỏi và truy vấn đã mở rộng bằng glossary (`qp["expanded"]`). Không đổi cổng bằng chứng hay bước kiểm nguồn.
- Kiểm tra ngữ cảnh gửi model (model giả, không gọi Groq): câu tiếng Trung "贤良桥为什么有两种颜色？" giờ có SRC004-L001 ("chính quyền miền Nam đã sơn… chúng ta cũng sơn…"); trước đó thiếu. Ngữ cảnh các câu tiếng Việt không đổi. Câu tiếng Anh cũng không đổi, vì ngữ cảnh của nó vốn không có lời kể nhân chứng.
- Test mới `test_chinese_cause_question_gets_witness_article_lead` (lỗi khi chưa sửa, đạt khi đã sửa).
- Bộ đo cổng ngoại tuyến (`data/imports/eval-runs/2026-12-05-gate-witness/`) giống hệt 04/12: qua cổng 34/43, đủ ngữ cảnh 31/43, câu nối tiếp 16/23.
- Sửa test `test_expired_cache_calls_model_again`: trước đây đặt mốc thời gian bộ nhớ đệm bằng 0, nên lỗi khi máy vừa khởi động (time.monotonic() còn nhỏ hơn TTL). Nay đặt mốc cũ hơn TTL. Backend **250 passed, 12 skipped**.
- `run_conversation_gate_eval.py` đổi `--out` sang đường dẫn tuyệt đối. Trước đây kết quả rơi nhầm vào `backend/data/imports/eval-runs/`; đã chuyển `2026-12-04-gate` về đúng `museum-guide/data/imports/eval-runs/`.

### Phạm vi hiện vật: so khớp citation bài báo theo URL (05/12, "việc 2", không tốn quota)
- `visit_context.py`: citation bài báo trong `zones.json` ghi "tên báo, năm" ở `provision`, nên trước đây không khớp chunk nào. Nay khớp thêm theo URL đã chuẩn hoá (bỏ scheme, `www.`, dấu `/` cuối; không phân biệt hoa thường), so với `sources.url` của chunk, áp dụng cho mọi loại nguồn. Để không kéo theo cả bài, chỉ nhận chunk cùng `source_id` mà siêu dữ liệu nhập kho (`kb_import_documents.details`, kể cả `section_scopes`) đặt **đúng khu** và không mâu thuẫn chủ đề/hiện vật. Chunk chưa có khu trong siêu dữ liệu thì không khớp theo URL. Quy tắc cũ cho `HISTORICAL_DOCUMENT` giữ nguyên. Không đổi `rag_service.py` (cổng bằng chứng, anchor bắt buộc cho câu "hiện vật này").
- Không sửa `zones.json`, DB hay import. Đã đọc nội dung chunk: WEB013 hợp với `do-du-kich` (3/4 đoạn: o Dịu, o Thảo, du kích bơi qua sông), có 1 đoạn nói Hoàng Thị Chẩm làm nữ hộ sinh. WEB017 có 2 đoạn về Dốc Miếu/McNamara (`doc-mieu`) và 2 đoạn về khai hoang, rà bom mìn (`tai-thiet`). Cả 4 đoạn WEB019 đều hợp `sum-hop`; không đoạn nào đỡ câu "rớ kéo tôm cá ở Ba Bến" của `tai-thiet`. Citation trong `zones.json` vẫn đúng với bài gốc. Phần lệch nằm ở độ thô của siêu dữ liệu nhập (gán cả nguồn vào một hiện vật), xem đề xuất bên dưới.
- `run_conversation_gate_eval.py`: `--out` tương đối trước đây vẫn bị tính theo `backend/`, vì `resolve()` chạy sau `os.chdir` ở đầu module. Nay tính theo thư mục người chạy.
- Test mới `tests/test_visit_context.py` (5 ca: chuẩn hoá URL; khớp trong phạm vi; không tràn sang nguồn khác, khu/chủ đề/hiện vật khác hoặc chunk chưa có khu; quy tắc văn kiện không đổi; ContextManager chỉ gắn vào hiện vật được trích). Backend **255 passed, 12 skipped**.

| Đo (kho `data/imports/museum.db`, 812 chunk đủ điều kiện; bản published cho cùng kết quả) | Trước | Sau |
|---|---|---|
| Citation ContextManager dùng (không tính 60 citation ở `museum.hall`, phần ContextManager không đọc) | 135 | 135 |
| Citation không khớp chunk đủ điều kiện nào | 30 | 26 (hết WEB005, WEB006 ở union, WEB014 ×2 ở topic-3) |
| Scope 0 anchor | 4/54 | 4/54 (dia-dao, hoang-thi-cham, tai-thiet, nhat-ky) |
| Anchor `museum/topic-3/do-du-kich` | 4 | 6 (+2 WEB014, bến đò C) |
| Anchor của các scope khác (bridge 60, flag 30, museum 151, monument 7, union 16) | | không đổi |
| Gate ngoại tuyến (`data/imports/eval-runs/2026-12-05-gate-scope/`) | 34/43, 31/43, 16/23, same_zone_switch 2/4 | giống hệt, không lượt nào đổi |

Không chạy retrieval eval: phần truy hồi không theo phạm vi không đổi, vì `retrieval_service.py` và chỉ mục không bị sửa.

Còn chờ người dùng:
- Ba scope rỗng sẽ có anchor khi duyệt nguồn: dia-dao +6 (WEB011), hoang-thi-cham +3 (WEB015), tai-thiet +4 (WEB017, gồm cả 2 đoạn Dốc Miếu). `nhat-ky` không có nguồn ứng viên trong kho. Các đoạn "cuốn sổ" trong SRC001 tr.82–83 và 158–159 là sổ kiểm soát thuyền bè/bưu thiếp năm 1954–1955, không phải nhật ký chiến trường.
- Nếu duyệt DOC004: theo quy tắc văn kiện cũ, cả 14 chunk thành anchor của `museum/topic-1` và cả khu `museum`. Chúng cũng vào `hiep-dinh` theo siêu dữ liệu nhập.
- Đề xuất cho siêu dữ liệu nhập (chưa làm): tách `section_scopes` của WEB017 theo đoạn (doc-mieu / tai-thiet). Ghi thêm WEB013 đoạn KC-192f4a93… cho `hoang-thi-cham`. Gán khu cho WEB007/WEB008 theo từng đoạn trước khi duyệt. Hai nguồn này hiện không có khu nên sẽ không thành anchor cho `monument`.

### Bằng chứng cho 4 hiện vật chưa có anchor (06/12, không tốn quota)
- `tai-lieu-kiem-chung` đối chiếu WEB011, WEB015, WEB017 với bài gốc và nguồn khác (Nhân Dân "Một thế giới bên dưới cuộc chiến", Đại Đoàn Kết, Vietnam News). Người dùng duyệt; chạy `kb review --status approved --reviewer qphuc9405` cho 3 nguồn trên `data/imports/museum.db`, rồi `kb reindex --apply` (825 bản ghi, +13), `kb indexed` đạt cả 3.
- `zones.json`: sửa lời hiện vật cho khớp nguồn (vi/en/zh).
  - `dia-dao`: bỏ "đòn gánh" (không nguồn nào nêu) và "theo thiết kế"; ông Lê Xuân Vi là "tổng công trình sư" theo lời con trai. Độ sâu ghi "ba tầng, tầng sâu nhất khoảng 23 m", vì các nguồn lệch nhau về độ sâu từng tầng. "82 căn hộ" ghi kèm "theo báo Nhân Dân". `needs_note` chuyển đòn gánh sang mục chưa có nguồn.
  - `hoang-thi-cham`: bỏ "trận từ đêm 31-3 đến 2-4-1972" (ghép từ hai nguồn); ghi theo lời bà kể: sau 3 ngày tấn công, đêm 31-3-1972 địch tháo chạy. Giải năm 2007 ghi theo bài báo ("Kovalevskaya", gọi tắt "Kova"), vì bài tự mâu thuẫn giữa hai giải khác nhau.
  - `tai-thiet`: Nghị quyết 12 là của BCH Đảng bộ huyện Gio Linh, nội dung rộng hơn khai hoang; "gần 15 nghìn người… lên vùng trung du".
- Kết quả: scope 0 anchor 4/54 → 1/54. dia-dao 6 (WEB011), hoang-thi-cham 3 (WEB015), tai-thiet 4 (WEB017), doc-mieu 7 (SRC001 + WEB017). `nhat-ky` vẫn 0: không tìm được nhật ký có tác giả, ngày và gắn với đôi bờ; giữ nguyên văn bản "chưa tìm được".
- Gate ngoại tuyến (`data/imports/eval-runs/2026-12-06-gate-approve/`): qua cổng 34/43 → 36/43, đủ ngữ cảnh 31/43 → 32/43, câu nối tiếp 16/23 → 18/23, chặn câu không trả lời được 2/3 (không đổi). Backend 255 passed, 12 skipped.
- Chưa làm (chờ người dùng): nhập nguồn mới về địa đạo và Vietnam News; tách đoạn "rớ… bến Ba Bến" của WEB019 và đoạn Hoàng Thị Chẩm của WEB013 thành tài liệu riêng; bổ sung ngày đăng và tác giả cho WEB011/017/019 trong `sources.json`. Link WEB016 đã chết (404). Bản `data/published/museum-guide.db` chưa cập nhật.

### Duyệt thêm 7 bài báo (06/12)
- `tai-lieu-kiem-chung` so máy từng câu của 31 chunk WEB với bài gốc tải ngày 06/12: tất cả chép đúng nguyên văn. Người dùng duyệt WEB009, WEB010, WEB012, WEB013, WEB018, WEB019, WEB020 (`--reviewer qphuc9405`, 22 chunk); reindex 847 bản ghi, `kb indexed` đạt cả 7.
- Chưa duyệt: WEB007 (3/5 chunk trùng WEB006 đã duyệt), IMP-9672… (tên hành chính thiếu Đặc khu Vĩnh Linh 1955, lỗi thời sau NQ 1680/NQ-UBTVQH15), IMP-e2d5… (dẫn tới 3 nguồn IMP còn pending), WEB008.
- Điểm cần biết khi đọc câu trả lời: KC-8a49 (WEB013) thiếu câu "o Thảo đã hy sinh từ năm 1971"; KC-92a7 (WEB010) ghi 7 phiên toàn thể + 24 phiên hẹp, SRC001-0085 ghi 8 + 23; WEB018 ghi mở màn 11 giờ 30/3/1972, Nhân Dân ghi 11 giờ 30; KC-c4ca/KC-92a7 (WEB010) mất ngữ cảnh Liễu Châu (3–5/7) và Bern (23/6); WEB012 dùng sai thuật ngữ "giới tuyến phi quân sự tạm thời".
- Metadata còn phải sửa (chưa làm): nơi đăng WEB020 là Báo điện tử Giáo dục Việt Nam (ảnh TTXVN), không phải Giáo dục & Thời đại; ngày/tác giả WEB009 (An Du, 20/7/2024), WEB013 (Lê Đức Dục), WEB018 (Hải Hưng, 01/5/2022, URL mới), WEB019 (Lâm Quang Huy, 11/8/2024); phạm vi theo từng đoạn (`section_scopes`). Item `doc-mieu` trong zones.json đang link WEB020, nhưng WEB020 không nói về Dốc Miếu.

### Bộ eval 200 câu (Q200) và baseline truy hồi (06/12, không gọi Groq)
- `museum-guide/tests/evaluation/rag_q200_dataset.json`: 200 câu (vi 140, en 30, zh 30). Đáp án vàng chỉ dùng chunk `reviewed_verified` (82 chunk khác nhau, gồm 7 nguồn vừa duyệt). Phân bố theo khu (gắn theo context hoặc chunk): museum 113, bridge 27, flag 20, union 17, monument 16, câu chung 7. Theo loại: fact 123, why 26, item 15 ("hiện vật này", có context item), explain 12, compare 9, unanswerable 15 (`should_refuse`: giá vé, thời tiết, giờ mở cửa, nhat-ky, ngày khánh thành tượng đài, kiến trúc sư cầu phục dựng…). Có 50 câu `llm_subset`: vi 35, en 8, zh 7, trong đó 5 câu từ chối. `items_pending_sources` gồm 5 câu cho WEB007, IMP-9672…, IMP-e2d5… (chưa duyệt). Đã tránh hỏi năm mất o Thảo, số phiên họp Genève và giờ mở màn 30/3/1972.
- Đã tự kiểm: mọi expected/also_relevant chunk tồn tại, `reviewed_verified` và có trong `load_chunks`. Mọi `expected_keywords` có trong chunk (so theo `kw_fold`). Mọi context resolve được trong `ContextManager`. 170/171 câu có context có chunk vàng nằm trong phạm vi.
- `museum-guide/scripts/run_q200_eval.py --mode retrieval|gate|llm [--subset llm] [--delay-seconds] [--stream] --out`. Chế độ llm chấm theo `kw_fold` (nhóm `answer_keywords`), trích dẫn đúng chunk, từ chối đúng/nhầm và ngôn ngữ, giống `run_llm_eval.py`. Chưa chạy chế độ này.
- Baseline trên kho 847 chunk, hybrid E5, không rerank (`data/imports/eval-runs/2026-12-06-q200-baseline/`). Truy hồi theo cách pipeline gọi (giới hạn theo context nếu có): R@5 0.843, R@10 0.941, MRR 0.677. Nếu tìm toàn kho thì R@5 0.749, MRR 0.559. Theo ngôn ngữ, R@5 là vi 0.884, en 0.679, zh 0.821. Gate thật với LLM giả: 167/185 câu trả lời được tới LLM. Câu từ chối bị chặn trước LLM 7/15; 8 câu còn lại phải dựa vào LLM từ chối. Ngữ cảnh gửi model có chunk vàng ở 133/185 câu; có đủ từ khóa ở 140/185 câu.
- Phát hiện: (1) Câu en/zh về Hiệp định bị chunk văn kiện tiếng Anh KX00x (chèn "cùng ngôn ngữ") và SRC001-0044 (OCR nhiễu) đẩy chunk HB4524 ra khỏi top 10. (2) Cổng chặn nhầm 17 câu en/zh/so sánh vì lý do `evidence_gate`, dù chunk vàng đứng hạng 1–3. (3) Q200-172 (zh, "1976年上半年") bị chặn nhầm vì `live_data_outside_archive`. Ngược lại, "How much is an adult ticket… right now?" lại lọt qua bộ lọc dữ liệu thời gian thực. (4) Một số câu bị tính trượt vì gold hẹp: SRC004/SRC003/KX có cùng dữ kiện nhưng chưa duyệt, nên Recall ở đây là cận dưới.

### Câu hỏi chung bị từ chối khi đang đứng ở một hiện vật; dự phòng Ollama khi Groq hết hạn mức (06/12)
- Triệu chứng: đứng ở `bridge/doi-bo` ("Đổi bờ ngày chẵn, ngày lẻ") hỏi "Cầu Hiền Lương được xây lần đầu khi nào?" → "Kho tư liệu hiện có chưa đủ căn cứ". Log: Groq trả 200 (không 429), Chroma 847 bản ghi, E5 sẵn sàng. Cùng câu không có context hoặc ở `bridge` trả đúng "1928" (SRC003-L010).
- Nguyên nhân: `rag_service.py` tìm trong phạm vi của hiện vật (`_search_scopes` trả chính `visit`, `_search_visit` lọc `restrict_ids=scope.chunk_ids`). Đoạn của hiện vật khớp đủ từ "cầu Hiền Lương" (coverage ≥ 0.45) nên không mở rộng; ngữ cảnh 6 đoạn không có năm 1928, model từ chối đúng theo ngữ cảnh.
- Sửa: khi đứng ở hiện vật mà câu không trỏ "hiện vật này" (`item_reference` sai), phạm vi tìm = đoạn của hiện vật ∪ đoạn của cả khu. Câu "hiện vật này" vẫn đi nhánh anchor cũ; cổng bằng chứng và kiểm nguồn không đổi. Test `test_general_question_at_an_item_searches_the_whole_zone` (lỗi khi bỏ bản sửa).
- Gate ngoại tuyến: 36/43 → 37/43 (câu nối tiếp 18/23 giữ nguyên); Q200 gate: tới LLM 167 → 168/185, ngữ cảnh có chunk vàng 133 → 134, không câu nào xấu đi.
- Dự phòng: cấu hình mới `LLM_LOCAL_FALLBACK_MODEL` (mặc định rỗng = tắt; `.env` máy này đặt `qwen2.5:3b`). Khi Groq 429 hết mọi model (hoặc header cho biết đang khoá), `llm_service.py` gọi một lần Ollama cục bộ (`OLLAMA_HOST` phải loopback, `format` JSON, không stream). Trả lời vẫn qua đủ bước kiểm nguồn; payload ghi `llm_model: ollama:qwen2.5:3b`. 429 có Retry-After > 60 s không thử lại Groq nữa. Test: chuyển sang Ollama, lần sau đi thẳng Ollama, không chuyển khi Ollama không phải loopback. Thử thật với máy chủ giả trả 429: câu trên trả "1928" [SRC003-L010] bằng qwen2.5:3b.
- Backend 258 passed, 12 skipped.

### Q200: LLM Groq 50 câu đại diện (06/12, bản trước khi sửa phạm vi hiện vật)
- `data/imports/eval-runs/2026-12-06-q200-llm/`, openai/gpt-oss-120b, prompt v1, delay 40 s, không gặp 429.
- Trả lời được 39/45 (từ chối nhầm 6), từ chối đúng 5/5, đủ từ khóa 31/44 (độ phủ 0.873: vi 0.802, en 0.714, zh 0.5), trích dẫn đúng chunk 0.671, đúng ngôn ngữ 1.0, thời gian trung vị 1.1 s, p95 2.86 s.
- Từ chối nhầm: Q200-028 lỗi mạng tạm thời (ConnectError, không phải chất lượng); Q200-055 (en), Q200-124 (zh, hiện vật dia-dao), Q200-156 (so sánh nguồn ở doc-mieu) bị cổng bằng chứng chặn trước LLM; Q200-074 (zh), Q200-083 (en) model từ chối vì ngữ cảnh thiếu đoạn đáp án (truy hồi chéo ngôn ngữ yếu).

### Đo lại câu "vì sao" sau quy tắc ta/địch và sửa đoạn mở bài (06/12, 16:00, 6 lượt Groq)
- `data/imports/eval-runs/g-v1-witness2/` (v1) và `g-v2-witness/` (v2), lần lượt RAG-015/028/047, chạy với `LLM_LOCAL_FALLBACK_MODEL=` để Ollama không chen vào khi Groq báo 429 (không gặp 429).
- RAG-015: v2 trả lời đúng. v1 lần này tự từ chối (`statements` rỗng, 13,7 s), còn lần `g-v1-witness` trước đó trả lời đúng, nên đây là dao động của model, không phải do code.
- RAG-028 (zh): ngữ cảnh đã có SRC004-L001, nhưng **cả hai vẫn sai chủ thể**. v1 viết sai tên (阮氏芳) và gán "为表明统一意愿" cho việc sơn xanh. v2 gán "坚持国家统一的决心" cho chính quyền miền Nam.
- RAG-047: **cả hai vẫn sai, v1 còn đảo bên** ("phía Bắc (địch)", "phía miền Nam (ta)").
- Nguyên nhân nằm trong câu nguồn SRC004-L001: "…chính quyền miền Nam đã sơn một nửa cầu thành màu xanh. Để khẳng định quyết tâm thống nhất đất nước, chúng ta cũng sơn…". Mệnh đề mục đích đứng đầu câu sau, và model gắn nó vào câu trước. Quy tắc ta/địch trong prompt không đủ để sửa. Đây đúng là trường hợp lộ trình dành cho Bước 7 (actor + quote, kiểm bằng code). Chưa làm, chờ người dùng quyết.

### Sửa cổng bằng chứng chặn nhầm câu en/zh và bộ lọc dữ liệu thời gian thực (06/12, không tốn quota)
Không đổi ngưỡng nào (`min_cov`, `rag_gate_dense_*`), không đổi bước kiểm nguồn hay validate. Ba chỗ sửa:
- `glossary.py`: thêm tên riêng của hiện vật đã có trong kho để câu en/zh nhận ra thực thể. Gồm `vinhmoc` (Vịnh Mốc/địa đạo/tunnel/永木/地道), `docmieu` (德庙, 多妙), `mcnamara`, `hoangthicham` (黄氏枕), `ceasefire` (đình chiến/ngừng bắn/停火/停战). Thêm biến thể "reunification aspiration"/"khu tượng đài", 由灵 cho Gio Linh, 展馆/陈列馆 cho nhà trưng bày. Đã thử thêm "chiếc loa/hệ thống loa" nhưng bỏ lại, vì làm Q200-119/120 tụt khỏi top 10.
- `retrieval_service.unknown_entities`: bỏ qua danh xưng viết hoa (`HONORIFICS`: Mrs, Miss, Madam…). Trước đây "Mrs" bị coi là thực thể ngoài kho nên cả câu bị chặn. "Aspiration" hết bị chặn nhờ glossary.
- `rag_service`: tách `is_live_operational()`. Bỏ `多少人` đứng một mình và "how many people" chung chung (đây là số người trong tư liệu, vd "伤亡多少人"). Chỉ chặn "how many people visit/come…", `多少人参观`, `参观人数`. Bắt thêm "how much is an adult ticket", "mở cửa đến mấy giờ", "mấy giờ đóng cửa".
- Test mới trong `test_rag_pipeline.py`: hai câu dữ liệu vận hành, ba câu số người lịch sử không bị chặn, danh xưng, và 7 câu glossary en/zh. Backend **271 passed, 12 skipped**.

| Đo ngoại tuyến (LLM giả) | Trước | Sau |
|---|---|---|
| Q200 gate: câu trả lời được tới LLM (`2026-12-06-q200-gate-glossary/`) | 168/185 | **184/185** (còn Q200-120) |
| Q200 gate: ngữ cảnh có chunk vàng / đủ từ khóa | 134 / 141 | **149 / 156** (en 15→23, zh 15→19, vi 104→107) |
| Q200 gate: câu từ chối bị chặn trước LLM | 7/15 | 9/15 (thêm Q200-191 giờ mở cửa, Q200-197 giá vé) |
| Q200 truy hồi pipeline R@5 / R@10 / MRR (`2026-12-06-q200-retrieval-glossary/`) | 0.843 / 0.941 / 0.677 | 0.849 / 0.941 / 0.668 |
| Gate hội thoại 43 lượt (`2026-12-06-gate-glossary/`) | 37/43, ngữ cảnh 32/43, nối tiếp 18/23 | **41/43**, 36/43, 21/23 |
| `run_retrieval_eval.py --mode hybrid` (bộ cũ) | R@5 0.726, MRR 0.578 | giống hệt |

MRR Q200 giảm nhẹ: Q200-084 tụt từ hạng 1 xuống 5 (vẫn nằm trong ngữ cảnh) và 5 câu từ 1 xuống 2; Q200-122 lên từ hạng 6 lên 1, 121 từ 5 lên 3. Không câu nào bị chặn thêm. 6 câu từ chối còn tới LLM (lễ khánh thành, kiến trúc sư, bãi đỗ xe, nhà hàng, wifi) phải trông vào LLM tự từ chối: chúng không phải dữ liệu thời gian thực, nên không chặn bằng regex.

### Lịch đo Groq còn lại (sau 06/12)
Quota 24 giờ trượt: khoảng 160K đã dùng lúc 09:40–10:13 ngày 06/12 (Q200-llm), cộng 6 lượt lúc 16:00. Lượt lớn tiếp theo chỉ chạy được sau ~10:15 ngày 07/12. Mọi lượt đo đặt `LLM_LOCAL_FALLBACK_MODEL=`.
1. `g-v2 conv` (~46 lượt) → quyết v1/v2.
2. Q200 `--mode llm --subset llm` (50 lượt) để đo lại sau khi sửa cổng (~160K, ngày riêng).
3. H-auto (~65 lượt + tool), C-burst (10 lượt).

### Bước 7 (Prompt D): kiểm chủ thể câu "vì sao" — code xong, đo Groq chưa đủ (06/12)
- `guide_response.py`: `ACTOR_KINDS` = {cause, historical_explanation, comparison}. Với các loại câu này, schema thêm `actor` và `quote` bắt buộc cho mỗi statement, và prompt thêm `ACTOR_PROMPT` (áp cho cả v1 lẫn v2). Bật/tắt bằng `RAG_ACTOR_CHECK` (mặc định true).
- `check_actor_quote` kiểm bằng code, so khớp sau fold và bỏ dấu câu. Các mã cảnh báo:
  - `quote_not_in_evidence`: quote không phải nguyên văn. Quote được phép gồm nhiều mảnh nối bằng "…", miễn là các mảnh nằm trong cùng một đoạn và đúng thứ tự. Tìm trước trong các đoạn statement trích, sau đó trong mọi đoạn của ngữ cảnh.
  - `actor_not_in_quote`: actor không có trong câu chứa quote. Câu liền trước chỉ được tính khi câu chứa quote không có đại từ ngôi thứ nhất. Nếu câu chứa quote có "chúng ta/ta/we/我们" mà actor là bên được gọi tên ở câu khác (không phải câu dẫn lời "…bà X kể lại"), thì báo lỗi. Đây chính là lỗi RAG-047.
  - `purpose_not_in_quote` (thêm ngoài lộ trình): lời văn nêu mục đích ("để/nhằm/to show/为了…") nhưng quote không chứa mục đích đó.
  - `actor_quote_missing`: thiếu actor hoặc quote.
  - Các lỗi này đi vào vòng repair sẵn có, kèm phản hồi cụ thể (đoạn nào, actor nào). Repair xong vẫn lỗi thì từ chối `failed_grounding_validation`. actor/quote chỉ ghi vào trace (`statement_actors`) và log, không hiện cho khách. Câu dữ kiện không bị ảnh hưởng.
- `llm_service.py`: lỗi 400 `json_validate_failed` của Groq được gửi lại đúng một lần không kèm `response_format`, và nội dung lỗi 400 được ghi vào log. Nguyên nhân: quote chép lời nhân chứng có dấu `"` thẳng, model không escape nên Groq trả 400. Prompt cũng dặn thay `"` trong quote bằng `'`.
- Test: 7 ca `check_actor_quote`, quote nhiều mảnh, sai actor → repair → đúng, sai cả sau repair → từ chối, câu dữ kiện không có trường actor, 2 test cho `json_validate_failed`. Backend **284 passed, 12 skipped**, frontend 99 passed.
- Đo Groq (`data/imports/eval-runs/d-actor-v1/`, `d-actor-v1b/`, prompt v1), với số lượt rất ít vì đã hết quota:
  - RAG-015 trả lời đúng.
  - Ở lượt đầu, RAG-028/047 gặp 400 `json_validate_failed` (đã sửa như trên).
  - Ở lượt sau, cả hai bị từ chối vì `quote_not_in_evidence` sau repair, và Groq đã bắt đầu 429. Không có trace nên chưa biết model chép quote thế nào. Sau đó tôi nới phần so khớp (nhiều mảnh, mọi đoạn ngữ cảnh) và thêm log, nhưng chưa đo lại.
  - **Chưa có số câu sai chủ thể trước/sau**: cần đo lại sau ~10:15 ngày 07/12 với `CAUSE_IDS="RAG-015 RAG-028 RAG-047"` cho cả v1 và v2, rồi đọc log "Kiểm chủ thể không đạt". Nếu tỉ lệ từ chối cao, có thể đặt `RAG_ACTOR_CHECK=false` để quay về hành vi cũ.

### Sửa metadata nguồn WEB và cập nhật bản phát hành (06/12, người dùng đồng ý)
- Sao lưu: `data/imports/museum.db.kb-backups/before-metadata-2026-12-06.sqlite3`. Không đổi trạng thái duyệt nào. Dữ liệu theo báo cáo đối chiếu của `tai-lieu-kiem-chung` ngày 06/12:
  - Tác giả: WEB009 An Du; WEB012 Ban Thanh thiếu niên – VTV (ngày 2016-09-01); WEB013 Lê Đức Dục; WEB017 Lâm Quang Huy, Thảo Lê, Thiên Lam (ngày 2024-08-26); WEB019 Lâm Quang Huy (ngày 2024-08-11).
  - Ngày: WEB011 2024-08-15.
  - WEB018: tác giả Hải Hưng, URL mới `…1651374041-a118251.html`.
  - WEB020: nơi đăng là Báo điện tử Giáo dục Việt Nam (ảnh TTXVN), tác giả TTXVN, sửa tên.
  - Ghi chú: WEB016 link 404.
- Phạm vi theo từng đoạn: `repository.load_chunks` đọc thêm `chunk_scopes` trong `kb_import_documents.details`, ưu tiên hơn `section_scopes` và phạm vi tài liệu. Lý do: các bài báo chỉ có một mục "trích đoạn", nên không tách được bằng `section_scopes`. Test `test_chunk_scopes_override_document_and_section_scopes`.
  - Đã gán: WEB009 (2 đoạn hiep-dinh, 1 flag, 1 topic-3), WEB012 (KC-6e4e → dia-dao), WEB013 (KC-192f → hoang-thi-cham), WEB017 (KC-b519 → doc-mieu; KC-f8c2, KC-c830 → tai-thiet; KC-b35a để chung topic-4 vì nói cả hai), WEB018 (KC-2dca → doc-mieu).
  - **WEB019 giữ nguyên `sum-hop`.** Báo cáo 06/12 đề xuất chuyển KC-e081 sang bến đò và KC-6657 sang topic-1, mâu thuẫn với nhận định 05/12. Hơn nữa, khi thử, Q200-183/184 (Ba Bến) rơi khỏi phạm vi. Chờ người dùng quyết.
  - Lưu ý: chạy lại `kb import` cho các nguồn này sẽ ghi đè `details` và mất `chunk_scopes`.
- `zones.json`: đổi URL WEB018 trong citation doc-mieu, bỏ link WEB020 khỏi doc-mieu. `knowledge_base/sources.json` và `research_sources/SOURCES.md` đã đồng bộ metadata. `kb reindex --apply` (chỉ cập nhật metadata), `kb indexed` đạt.
- Anchor thay đổi: hiep-dinh 21→19, bom-dan 6→5, dia-dao 6→7, do-du-kich 10→9, hoang-thi-cham 3→4, doc-mieu 10→8, tai-thiet 4→3, flag +1. `nhat-ky` vẫn 0.
- Đo ngoại tuyến:
  - Q200 gate (`2026-12-06-q200-gate-scopes/`): 184/185 tới LLM; ngữ cảnh có chunk vàng 149→150, đủ từ khóa 156→157 (Q200-036 tốt lên); không câu nào xấu đi.
  - Q200 truy hồi: R@5 0.849, R@10 0.941 không đổi; MRR 0.668→0.662 (vài câu dia-dao/hoang-thi-cham tụt một hạng vì phạm vi có thêm đoạn).
  - Gate hội thoại: giống hệt (41/43).
- Bản phát hành: `tools/publish_knowledge.py --source data/imports/museum.db`, cho ra 59 nguồn, 991 đoạn (847 đủ điều kiện), 66 ảnh, 0 chat. Đã cập nhật số liệu trong README và CLAUDE.md. Lưu ý: snapshot nay có trường `review.reviewer = qphuc9405` (tên GitHub) trong `kb_import_documents`.

### Bước 7: đo Groq và chỉnh (07/12, 22:27–22:50)
Lượt đầu (`d-actor-v1c`, `d-actor-v2`) để lộ 3 vấn đề, đã sửa:
1. **JSON rỗng (400 `json_validate_failed`, `failed_generation` 0 ký tự).** Ở mức medium, model tiêu hết trần 2.048 token cho suy luận. Lượt gửi lại liền sau đó vượt 8.000 token/phút nên dính 429. Sửa bằng cấu hình mới `GROQ_REASONING_ACTOR=low`, dùng cho câu có kiểm actor/quote; bước kiểm bằng code làm thay phần tự kiểm của model. Log nay ghi độ dài và phần cuối của `failed_generation`.
2. **`purpose_not_in_quote` quá chặt.** Nó bắt cả đoạn bối cảnh Hiệp định Geneva. Nay chỉ báo khi mệnh đề mục đích trong lời văn trùng (≥ 3 từ, ≥ 60%) với mệnh đề "để/nhằm…" của một câu nguồn **khác** câu trích. Đó đúng là lỗi bê mục đích của RAG-047.
3. **Quote lệch một chữ** ("nước Pháp" thay "Pháp") làm RAG-015 v2 bị từ chối nhầm. Nay chấp nhận khi ≥ 90% số từ của quote khớp theo thứ tự trong một câu nguồn; quote dưới 6 từ vẫn phải khớp nguyên văn.
Test mới: mục đích bối cảnh không bị báo, quote thêm một chữ vẫn khớp còn quote diễn ý thì không. Backend **287 passed, 12 skipped**.

Chấm tay lượt `d-actor-v1e` / `d-actor-v2c` (mức low, trước sửa 3), so với lượt `g-*-witness2` ngày 06/12 (không kiểm actor):

| Câu | v1 trước | v1 + kiểm chủ thể | v2 trước | v2 + kiểm chủ thể |
|---|---|---|---|---|
| RAG-015 | từ chối (dao động) | đúng | đúng | từ chối nhầm (quote lệch một chữ, đã sửa ở mục 3) |
| RAG-028 (zh) | sai chủ thể | **đúng chủ thể**: mục đích thuộc "我们"; nhưng để nguyên "我们" và chữ "địch" chưa quy ra bên | sai chủ thể | **đúng chủ thể**, cùng lỗi để nguyên "我们" |
| RAG-047 | sai, đảo bên | **đúng**: "chúng ta (phía Bắc)… để khẳng định quyết tâm thống nhất"; "chính quyền miền Nam (địch)… ta lập tức sơn lại" | sai | **còn sai**: "miền Bắc sơn nửa còn lại màu vàng" (bịa màu), gộp mục đích cho "họ"; model viết một statement cho cả hai bên nên bước kiểm không bắt được |

- Số câu sai chủ thể (RAG-028/047): v1 2 → 0, v2 2 → 1. Không gặp 429 ở lượt low; thời gian model trả lời 1,6–7,4 s.
- Còn lại:
  - Lời văn vẫn giữ đại từ của người kể ("ta", "我们") thay vì gọi tên bên.
  - v2 có thể gộp hai bên vào một statement.
  - Màu "vàng" là chi tiết bịa mà bước kiểm số/năm không bắt được.
- Khuyến nghị:
  - Giữ `RAG_PROMPT_VERSION=v1`, vì ở bộ câu "vì sao" v2 không tốt hơn mà còn tệ hơn ở RAG-047.
  - Lượt `g-v2 conv` (~150K token) chỉ cần chạy nếu người dùng vẫn muốn cân nhắc v2.

### Q200 với Groq sau các bản sửa (08/12, dừng giữa chừng theo yêu cầu)
- Đợt 1 bắt đầu lúc 09:16 ngày 08/12 và bị dừng khi chưa xong câu nào; thư mục kết quả dở dang đã xoá.
- Script mới `museum-guide/scripts/run_q200_llm_batch.sh <thư_mục> <id...>`: bật backend riêng ở cổng 8078 với v1, không cache, không prewarm, `LLM_LOCAL_FALLBACK_MODEL=` (tắt Ollama), nghỉ 45 s giữa các câu (đổi bằng `DELAY`).
- Quota: lượt 22:27–22:50 ngày 07/12 dùng khoảng 120K token, trả lại dần đến ~22:50 ngày 08/12. 50 câu cần khoảng 175K, nên chia hai đợt 25 câu:
  ```bash
  cd museum-guide
  IDS=$(python3 -c "import json;print(' '.join(q['test_id'] for q in json.load(open('tests/evaluation/rag_q200_dataset.json'))['items'] if q.get('llm_subset')))")
  scripts/run_q200_llm_batch.sh data/imports/eval-runs/2026-12-08-q200-llm-b1 $(echo $IDS | cut -d' ' -f1-25)
  scripts/run_q200_llm_batch.sh data/imports/eval-runs/2026-12-08-q200-llm-b2 $(echo $IDS | cut -d' ' -f26-50)
  ```
- So sánh với mốc `2026-12-06-q200-llm/` (trước khi sửa cổng): 39/45 trả lời được, từ chối nhầm Q200-028/055/074/083/124/156, đủ từ khóa 0.873 (vi 0.802, en 0.714, zh 0.5), trích dẫn đúng 0.671. Sau khi đo, nêu nguyên nhân và hướng khắc phục cho từng câu lỗi.

### Q200 llm sau các bản sửa — kết quả (08/12, 2 đợt × 25 câu, prompt v1, không 429)

Thư mục: `data/imports/eval-runs/2026-12-08-q200-llm-b1`, `-b2`. So với `2026-12-06-q200-llm` (cùng 50 câu):

| Chỉ số | 06/12 | 08/12 |
|---|---|---|
| Câu trả lời được không bị từ chối sai | 39/45 | 42/45 |
| Từ chối đúng (câu ngoài kho) | 5/5 | 5/5 |
| Đủ từ khoá (TB) | 0.873 | 0.865 |
| Câu đủ 100% từ khoá | 31/38 | 33/42 |
| Độ chính xác trích nguồn | 0.671 | 0.766 |
| Có trích ít nhất 1 chunk vàng | 34/45 | 38/45 |
| Đúng ngôn ngữ | 50/50 | 49/50 |

Hết từ chối sai: Q200-028, 055, 083, 124, 156. Còn/xuất hiện: Q200-058 (zh, mới), Q200-074 (zh), Q200-137 (vi, mới).

Lỗi thật và hướng khắc phục:
- **Q200-008 sai chủ thể** (đảo Bắc/Nam trong "chiến tranh màu sơn"): ngữ cảnh có SRC004-L004/L020 (hồi ký, ngôi "ta"/"địch") đứng trên KC-879ef (nguồn trung tính ghi nửa Bắc xanh, nửa Nam vàng). Kiểm chủ thể vẫn đạt vì trích dẫn đúng câu và có đại từ ngôi thứ nhất. Hướng: (1) khi câu trích có "ta/địch/我们/敌" thì buộc `actor` phải là bên được gọi tên trong nguồn trung tính cùng ngữ cảnh, nếu không có thì sửa lại 1 lượt; (2) ưu tiên nguồn trung tính (MUSEUM_DESCRIPTION/KC) lên trước hồi ký khi cùng điểm.
- **Q200-103 sai ngày hiệu lực** (nói 21/7/1954 lúc ký; đáp án vàng cần ngày "22", phải đối chiếu lại KC-a8dda/nguồn): chunk vàng KC-a8dda không vào ngữ cảnh, model suy từ giờ ký. Hướng: thêm nhóm glossary 生效/有效/hiệu lực/take effect và gắn chunk hiệu lực theo vùng vào topic-1; nếu câu hỏi hỏi "khi nào có hiệu lực" mà không có câu nguồn chứa ngày hiệu lực thì từ chối.
- **Q200-074 từ chối sai** (zh, thành phần Ủy ban Quốc tế): KC-1ae96 không vào top-8. Hướng: glossary 国际委员会 ↔ Ủy ban Quốc tế ↔ International Commission (ICSC) và 印度/波兰/加拿大.
- **Q200-058 từ chối sai** (zh, mẹ con hướng bờ Bắc): chunk vàng KC-c36c ở hạng 6 nhưng không lọt ngữ cảnh. Bản vi (Q200-051) trả lời được. Hướng: glossary 北岸/南岸 ↔ bờ Bắc/bờ Nam, 母亲/孩子 ↔ người mẹ/em bé; nâng số chunk ngữ cảnh cho câu cause khi điểm sát nhau.
- **Q200-137 từ chối sai** ("Bến đò B đã tu bổ xong chưa?"): KC-f21319 (QĐ 1949/QĐ-UBND 9/10/2025) không được truy hồi. Hướng: glossary "tu bổ/trùng tu/phê duyệt dự án"; đây là câu dạng tiến độ nên trả lời đúng là "đã phê duyệt dự án 10/2025, nguồn chưa ghi hoàn thành".
- **Q200-086 thiếu ý + thêm số liệu**: ngữ cảnh bị cắt còn 2 chunk, chunk vàng KC-3142 (hạng 4) bị loại; câu trả lời thêm "5 km mỗi bên" cần đối chiếu nguồn SRC001. Hướng: không cắt ngữ cảnh xuống dưới 3 khi chunk vàng/anchor của item nằm trong top-5.
- **Q200-062 thiếu ý** (không nêu Tổ Quốc tế 76), **Q200-065** (thiếu "ngang nhau"): model gọn quá với câu explain. Hướng: thêm dòng "nêu tên đơn vị/đối tượng cụ thể có trong nguồn" vào hồ sơ explain.

Không phải lỗi (chấm từ khoá cứng): Q200-035 ("khâu vá lại từng lá cờ"), Q200-051 ("mong gặp người thân"), Q200-092 ("Geneva", "20 tháng 7 năm 1954"), Q200-026 (thiếu ngày 10/8/1954 nhưng không được hỏi), Q200-055 (tiếng Anh đúng nhưng bộ dò ngôn ngữ nhận nhầm vì "Thanh Hóa"), Q200-083 (trả lời đúng, trích chunk khác chunk vàng). Hướng: thêm biến thể từ khoá vào dataset (Geneva, 20 tháng 7, vá).

### Glossary zh + Bến đò, bỏ ghép tên khu cho câu đã có chủ thể (08/12)

Nguyên nhân thật của Q200-058/074/137 không phải thiếu glossary: `rag_service` ghép tên khu vào truy vấn khi câu
"ngắn" (`len(message.split()) <= 10`). Câu tiếng Trung không có dấu cách nên luôn bị coi là 1 từ và bị ghép, đẩy đoạn
đúng ra sau (074: hạng 2→7, 058: 1→6, 137: 4→10). Sửa:
- `glossary.py`: thêm nhóm `effective` (hiệu lực / take effect / 生效), `mother_child` (người mẹ, em bé / 母亲, 孩子),
  `renovation` (tu bổ, trùng tu / renovation / 修缮).
- `rag_service.py`: chỉ ghép tên khu khi câu không gọi tên khái niệm riêng (không có nhóm glossary ngoài `WEAK_GROUPS`).
- Test: 4 ca glossary mới, 1 ca truy vấn zh giữ nguyên còn câu "Nơi này được xây năm nào?" vẫn được ghép tên khu.

Đo ngoại tuyến (`eval-runs/2026-12-08-q200-gate-glossary`):
- Q200 gate: ngữ cảnh chứa chunk vàng 150→158/185 (zh 19→24/28, vi 108→111), đủ từ khoá trong ngữ cảnh 157→165,
  recall@5 trên trace 0.859→0.908, MRR 0.702→0.735; câu tới LLM giữ 184/185; câu ngoài kho chặn giữ 9/15.
- Mới có ngữ cảnh đúng: Q200-058, 074, 076, 095, 106, 137, 142, 144, 148.
- Giảm 1: Q200-025 (zh, sơn cầu): chunk vàng lên hạng 2 (trước 4) nhưng bước chọn ngữ cảnh câu "vì sao" bỏ nó —
  cùng cơ chế với Q200-008 (hồi ký "ta/địch" chiếm chỗ nguồn trung tính), xử lý chung khi sửa Q200-008.
- Q200-103 (生效) chưa có chunk vàng trong top 6 dù đã thêm nhóm `effective`.
- Không đổi: retrieval eval cũ (recall@5 0.726, MRR 0.578), conversation gate 41/43, 21/23 follow-up.
- Pytest backend: 292 passed, 12 skipped. Chưa đo lại bằng Groq.

### Q200-008/025: ngữ cảnh câu "vì sao" và phe người kể (08/12 tối)

Nguyên nhân: với câu `cause`, `rag_service` xếp top-4 theo số từ nối nguyên nhân (`_CAUSAL_EVIDENCE`). Hồi ký SRC004-L020
("nhằm", "nhắc nhớ") thắng, sau đó luật lấy đoạn mở bài của bài báo thay hết chỗ, nên đoạn đã duyệt KC-879 ("lan can xanh và
vàng trên cầu phục dựng tái hiện ký ức về chia cắt", trả lời thẳng câu hỏi) bị loại. Model chỉ còn lời kể xưng "ta/địch"
và gán hành động của "ta" (phía bà Hương) cho "phía Nam", dù L020 gọi tên "chính quyền miền Nam" là bên kia.
Lưu ý dữ liệu: các nguồn lệch nhau về màu từng nửa cầu (SRC004-L001: miền Nam sơn xanh trước; KC-879: nửa Bắc xanh, nửa Nam
vàng; NOTE-06 ghi SRC001 khác về thời điểm/màu). Chưa sửa dữ liệu, cần người dùng/tài liệu kiểm chứng quyết định.

Sửa:
- `rag_service.keep_verified_cause`: nếu ngữ cảnh câu "vì sao" chưa có đoạn `reviewed_verified`, thêm đoạn đã duyệt đầu tiên
  trong top-4 có từ nối nguyên nhân (không thay đoạn nguyên nhân chính).
- `guide_response.ACTOR_PROMPT`: thêm quy tắc "ta/chúng ta/我们" là phía người kể, "địch/họ" là phía bên kia; khi đoạn đã gọi
  tên bên kia thì không gán hành động của người kể cho bên đó; không rõ phe thì thuật lại là lời kể của nhân chứng.
- Test `test_cause_context_keeps_a_verified_causal_passage`. Pytest backend 293 passed, 12 skipped.

Đo ngoại tuyến (`eval-runs/2026-12-08-q200-gate-cause`): ngữ cảnh chứa chunk vàng 158→162/185 (vi 111→114, zh 24→25), đủ từ
khoá trong ngữ cảnh 165→167; mới có ngữ cảnh đúng: Q200-008, 025, 069, 086. Câu tới LLM 184/185, chặn câu ngoài kho 9/15,
conversation gate 41/43, 21/23 không đổi.

Chưa đo Groq (quota 08/12 đã dùng ~175K từ 19:25). Lệnh đo lại các câu đã đổi (~45K token), chạy sau ~20:10 ngày 09/12:
`SUBSET=all DELAY=70 scripts/run_q200_llm_batch.sh data/imports/eval-runs/2026-12-09-q200-llm-fix Q200-008 Q200-025 Q200-058 Q200-069 Q200-074 Q200-086 Q200-103 Q200-137 Q200-144 Q200-148`
(SUBSET=all vì một số câu ngoài llm_subset). Sau đó đo lại RAG-028/047 vì ACTOR_PROMPT đổi.

### Groq đo lại 10 câu đã sửa (08/12 22:15, `eval-runs/2026-12-09-q200-llm-fix`, không 429)

| Câu | Trước | Sau |
|---|---|---|
| Q200-008 vi vì sao sơn xanh-vàng | đảo phe, thiếu "chia cắt" | đúng phe (thuật theo bà Hương), trích KC-879 "tái hiện ký ức chia cắt"; câu đầu trích S3 (L020) cho chi tiết màu từng nửa vốn lấy từ KC-879 |
| Q200-025 zh | (ngữ cảnh thiếu chunk vàng) | đúng, trích KC-879; viết lệch "1952年桥梁分为北段和南段" (nguồn: cầu 1952 chia hai phần trong thời kỳ giới tuyến) |
| Q200-058 zh | từ chối sai | đúng |
| Q200-069 vi | (ngữ cảnh thiếu chunk vàng) | đúng |
| Q200-074 zh | từ chối sai | đúng (印度、波兰、加拿大) |
| Q200-086 vi | thiếu "tái diễn chiến sự" | đủ ý, trích KC-3142 |
| Q200-103 zh 生效 | sai | **vẫn sai**: "7月20日24时生效" — nguồn trích (KC-4ca0, KC-a15d) chỉ ghi giờ KÝ 24h 20/7; KC-a8dda (hiệu lực 24h 22/7) không vào ngữ cảnh |
| Q200-137 vi Bến đò B | từ chối sai | trả lời được, nhưng câu đầu "chưa được tu bổ xong" là suy diễn; nguồn chỉ có QĐ phê duyệt 9/10/2025 |
| Q200-144 zh tổng đầu tư | (chưa đo) | **sai**: "3 亿元人民币"; nguồn ghi 3 tỷ đồng (VND; 3 tỷ = 30亿越南盾). Kiểm số chỉ so "3" nên không bắt |
| Q200-148 vi quê bà Chẩm | (ngữ cảnh thiếu chunk vàng) | đúng |

Hướng sửa còn lại:
- Q200-144: kiểm đơn vị tiền tệ và bậc số (tỷ/triệu ↔ 亿/万, đồng ↔ 越南盾/VND/dong). Số trong câu trả lời có đơn vị tiền
  khác nguồn (元/人民币/美元/$) hoặc sai bậc → `ungrounded_numbers` → sửa lại 1 lượt/từ chối. Thêm vào prompt dịch: giữ đơn vị
  tiền gốc.
- Q200-103: câu hỏi "khi nào có hiệu lực" mà đoạn được trích không có "hiệu lực/生效/effect" → cảnh báo, sửa lại hoặc từ chối;
  đẩy KC-a8dda lên (đoạn có "hiệu lực" + năm khớp) khi nhóm glossary `effective` khớp.
- Q200-137: câu hỏi tiến độ ("xong chưa", "đã ... chưa") — yêu cầu chỉ nêu mốc có trong nguồn, không kết luận chưa/đã xong
  khi nguồn không nói.

### Sửa Q200-144 (tiền tệ), Q200-103 (hiệu lực), Q200-137 (tiến độ) (08/12 khuya)

Code (`rag_service.py`, tất cả nằm trong `validate_llm_output` nên áp cho từng statement của guide mode):
- `money_facts`: quy số tiền về (giá trị đầy đủ, mã tiền): "3 tỷ đồng" = (3e9, vnd), "3亿元人民币" = (3e8, cny),
  "30亿越南盾" = (3e9, vnd). Chỉ nhận số có đơn vị tiền hoặc "tỷ"; bỏ "đồng chí/đồng bào/đồng thời", "1万人".
  Sai giá trị hoặc loại tiền → `ungrounded_numbers:` → sửa 1 lượt rồi từ chối.
- `vnd_translation_note`: câu trả lời en/zh mà ngữ cảnh có tiền VND → thêm yêu cầu nêu sẵn dạng đúng
  (vd. "3,000,000,000 VND = 30亿越南盾"), chỉ đổi đơn vị của số trong nguồn.
- `effect_not_in_cited_source`: câu hỏi "hiệu lực/生效/take effect" mà đoạn được trích không có chữ hiệu lực. Thêm yêu cầu
  "giờ ký không phải giờ hiệu lực"; nhóm glossary `effective` được cộng điểm focus trong `retrieval_service`
  (KC-a8dda hạng 8→4).
- `completion_status_not_in_cited_source`: câu hỏi tiến độ ("xong chưa", "完成了吗"...) mà câu trả lời khẳng định đã/chưa
  xong trong khi nguồn không có câu khẳng định hoàn thành. Bỏ qua mệnh đề dè dặt ("chưa chứng minh/không xác nhận ... đã
  hoàn thành") ở cả câu trả lời lẫn nguồn; chuẩn hoá khoảng trắng hẹp U+202F mà model hay chèn. Thêm yêu cầu chỉ nêu mốc.
- Gợi ý sửa riêng cho 3 cảnh báo trên trong vòng repair.
- 8 test mới; pytest backend 299 passed, 12 skipped.

Kiểm bắt nhầm: chấm lại mọi câu trả lời Groq đã lưu (06/12, b1, b2, llm-fix): chỉ bắt Q200-103 (cả 3 lần), Q200-137 và
Q200-144 bản sai; không câu đúng nào bị bắt. Gate Q200 (`2026-12-09-q200-gate-checks`): ngữ cảnh có chunk vàng
162→163/185 (zh 25→26), đủ từ khoá 167→168; conversation gate không đổi.

Groq (`2026-12-09-q200-llm-checks`, `-checks2`):
- Q200-103: "停战协定于1954年7月22日24时（日内瓦时间）生效。" trích KC-a8dda — đúng.
- Q200-137: "Các nguồn không ghi nhận Bến đò B đã hoàn thành tu bổ; chỉ có Quyết định 1949/QĐ‑UBND ngày 9/10/2025 phê
  duyệt dự án tu bổ" — đúng (còn thừa "(S4)" trong lời).
- Q200-144: lần đầu bị bắt và từ chối (sửa lại vẫn ra 亿元); sau khi thêm `vnd_translation_note`:
  "B渡口修缮项目的总投资为3,000,000,000 VND。" — đúng nhưng trượt từ khoá dataset.
- Dataset Q200-144 `answer_keywords` có biến thể sai "3万亿" (= 3 nghìn tỷ) và thiếu "3,000,000,000"; chờ người dùng duyệt sửa.

### Kiểm chứng màu sơn cầu Hiền Lương (08/12, tai-lieu-kiem-chung, chỉ đề xuất — chưa nhập kho)

- 9-11-1958, Đội 337 (10 người) sơn lại nâu đỏ: chỉ SRC001 (dẫn công điện 4-1-1959 và The Nation 6-5-1960); "10 thợ" trong VnExpress
  27-3-2014 là chú thích ảnh đợt sơn 2014, không xác nhận năm 1958 (rag-chatbot phát hiện khi nhập). Mốc 1956 và "đội 20 người" chỉ có trong lời kể bà Hương.
- Lời bà Hương có 2 bản lệch: Dân trí 21-7-2024 (= SRC004) kết thúc 1960 với xanh–vàng; Nhân Dân 25-4-2022 kết thúc
  ~1962–1963 với cầu một màu xanh.
- "Bắc xanh / Nam vàng" giai đoạn 1960–1967: chỉ báo chí từ 2014 (dẫn BQL di tích, tham vấn nhân chứng), chưa có nguồn
  cùng thời. Infonet 2022 ghi Nam đổi sang nâu. KC-879 (reviewed_verified) chỉ là mô tả du lịch.
- Phục dựng cầu: khởi công 2001, khánh thành 2008 (Cục Di sản, WEB006) → hai mốc đều đúng. Phục hồi màu xong cuối 3/2014:
  Bắc xanh, Nam vàng (VnExpress, Dân trí 27-3-2014; TT&VH 11-4-2014; Vietnam News 30-4-2014).
- Nguồn mới đề xuất: Dân trí 27-3-2014, VnExpress 27-3-2014, TT&VH 11-4-2014, Nhân Dân 25-4-2022, Báo Vĩnh Long
  10-11-2018, Infonet 23-4-2022 (đối chứng), The Press 7-7-1960 (bị chặn, cần mở tay); bổ sung URL/tác giả/ngày cho SRC004
  (Dân trí 21-7-2024, Nhật Anh). Có bản nháp NOTE-06 mới (~170 từ). Chờ người dùng duyệt.

### Nhập kho màu sơn cầu: thay NOTE-06 và thêm 5 bài báo (08/12 khuya, rag-chatbot)

- Kho làm việc `museum-guide/data/imports/museum.db`; backup trước khi ghi:
  `museum.db.kb-backups/before-paint-2026-12-08.sqlite3`. Không có backend ở cổng 8077/8078.
- **NOTE-06** (NOTE01, CURATOR_NOTE): thay `content` bằng văn bản người dùng duyệt, tính lại `folded` bằng
  `text_utils.fold` (UPDATE trực tiếp SQLite vì NOTE01 là ghi chú biên soạn, không do importer quản lý; CLI không có
  lệnh sửa). Giữ chunk_id, tiêu đề, trạng thái, keywords, quan hệ. Đồng bộ cùng văn bản vào
  `knowledge_base/chunks.json` và `scripts/curation_supplement.py`. `reindex`: upserted 1 (NOTE-06), Chroma 847 bản ghi,
  dense ready.
- **Nguồn mới** (WEB_ARTICLE, secondary, `zone_id=bridge`, trích nguyên văn, bản tải ở
  `data/imports/paint-2026-12-08/raw/`, JSON nhập ở `.../json/`): WEB021 Dân trí 27/3/2014 (3 đoạn), WEB022 VnExpress
  27/3/2014 (4 đoạn, toàn bộ là chú thích ảnh phóng sự), WEB023 TT&VH 11/4/2014 (2), WEB024 Nhân Dân 25/4/2022 (6, ghi
  chú "Bài báo thuật lại lời kể nhân chứng Nguyễn Thị Hương"), WEB025 Báo Vĩnh Long 10/11/2018 (1). Tổng 16 đoạn.
  Dòng nguồn WEB021–025 được tạo trước trong `sources` theo `sources.json` để importer dùng `existing_source_id`
  (giống WEB009–020). Batch import `54474faa262a4eb8a3f232f711f60c09` (đã rollback hai lô nháp trước đó để không để lại
  đoạn superseded).
- **Trạng thái kiểm chứng: `pending_review`** cho cả 5 nguồn. Chưa chạy `kb review --status approved`: chờ người dùng
  đối chiếu bảng đoạn trích rồi trả lời "duyệt". `indexed` trả mã 2 (chờ duyệt) đúng như thiết kế.
- Đo: pytest backend 299 passed, 12 skipped. Gate Q200 (`eval-runs/2026-12-09-q200-gate-paint`) giữ nguyên mốc:
  ctx vàng 163/185, từ khoá 168/185, reach_llm 184/185, refuse_blocked 9/15, Recall@5 0,914, MRR 0,736. Q200-008/025
  không đổi (NOTE-06 vẫn trong ngữ cảnh). NOTE-06 mới (có mốc 2001/2008) thay NOTE-07 trong ngữ cảnh Q200-003/190, thêm
  vào Q200-015; không câu nào đổi kết quả. Conversation gate (`2026-12-09-conversation-gate-paint`) 41/43, nối tiếp 21/23,
  giống mốc.
- Publish lại `data/published/museum-guide.db`: 64 nguồn, 1007 đoạn tổng, 847 đủ điều kiện; cập nhật README.md, CLAUDE.md.
  Sau khi người dùng duyệt 5 nguồn: `review` → `reindex --apply` → `indexed` → gate lại → publish lại (eligible 863).

### Duyệt WEB021, WEB022 (08/12 23:30, người duyệt qphuc9405)

- `kb review --status approved` WEB021 (3 chunk), WEB022 (4 chunk; ghi chú: chú thích "10 thợ, ba tuần" là đợt sơn 2014),
  `reindex --apply`, `indexed` OK. Sao lưu: `museum.db.kb-backups/before-review-web021-022-2026-12-08.sqlite3`.
  WEB023–025 vẫn pending_review. Chưa publish lại (snapshot công khai vẫn 847 eligible).
- Gate Q200 (`2026-12-09-q200-gate-web021-022`): ctx vàng 163→161 (Q200-008, 025 mất KC-879 và từ khoá "chia cắt"),
  recall@5 0.914→0.897, MRR 0.736→0.716 do chunk WEB021/022 đứng trước gold ở các câu cầu (006, 007, 011, 021, 024) —
  chunk mới liên quan nhưng chưa có trong gold. Conversation gate 41/43, 21/23 không đổi.
- Groq (`2026-12-09-q200-llm-web021-022`): Q200-007, 021 đúng (Bắc xanh / Nam vàng, trích KC-879 + WEB021/022).
  Q200-008 nêu được lý do phục dựng (điểm nhấn, ý nghĩa thống nhất) nhưng sai quan hệ thời gian "Trong giai đoạn sau 1960,
  phía bờ Bắc đã sơn lại" (nguồn: kéo dài đến 1960), không nêu năm 2014, viết lỗi "Haiền Lương". Q200-025 kể lịch sử
  nhưng không trả lời lý do sơn lại hiện nay. Nguyên nhân: ngữ cảnh câu "vì sao" chỉ còn 2 chunk WEB021/022; KC-879
  không được giữ vì `keep_verified_cause` chỉ thêm khi ngữ cảnh chưa có đoạn đã duyệt.

### Ngữ cảnh câu "vì sao" sau khi duyệt WEB021/022 — `RAG_CAUSE_CONTEXT=v2` (09/12 23:00–23:30, rag-chatbot)

Nguyên nhân (trace ngoại tuyến): với Q200-008/025, 4 ứng viên đầu đều là WEB021/022 và KC-879 đứng hạng 7 (008) / 9 (025),
ngoài top-6. Ba lỗi chồng nhau trong bước chọn ngữ cảnh câu `cause`:
1. KC-6c82 (VnExpress) và KC-04af (Dân trí) là cùng một bản tin (55–59% bộ ba từ trùng) nhưng chiếm cả hai chỗ ngữ cảnh.
2. `_CAUSAL_EVIDENCE` chạy trên chữ đã bỏ dấu nên "vĩ tuyến", "vị trí" bị đếm là "vì" (KC-c49f, KC-6657 được 1–2 điểm
   "nguyên nhân" chỉ nhờ "vĩ tuyến"). Q200-183 trước đây đúng là nhờ may.
3. `keep_verified_cause` chỉ thêm đoạn đã duyệt khi ngữ cảnh chưa có đoạn đã duyệt nào; WEB021/022 đã duyệt nên KC-879 bị loại.

Sửa (`backend/app/services/rag_service.py`, sau cờ mới `RAG_CAUSE_CONTEXT`, `config.py`/`.env.example`; v1 = hành vi cũ):
- `causal_cues()`: đếm "vì/bởi vì/cho nên/(là|có lẽ|có thể|chính|một phần|phần lớn) do" trên chữ có dấu, các cụm còn lại
  như cũ; "do" đứng một mình (do Pháp xây) không tính.
- `drop_redundant()`: bỏ đoạn có >= 50% bộ ba từ đã nằm trong đoạn xếp trên (bản tin trùng).
- `keep_verified_causes()`: giữ tới 2 đoạn `reviewed_verified` có từ nối nguyên nhân, mỗi đoạn một nguồn, không trùng nội
  dung, điểm truy hồi >= 0,75 điểm đoạn đầu (đoạn đúng đo được 0,78–0,94; đoạn lạc đề 0,61–0,68). Không bỏ đoạn đã chọn.
- Câu `cause` lấy top-10 thay vì top-6 làm nhóm ứng viên (Recall@5 không đổi; MRR chỉ đổi vì vàng hạng 7–9 nay có rr > 0).
- Không đổi kiểm chứng bằng chứng, prompt hay lời model. Mặc định `v2` sau khi đo (đặt `RAG_CAUSE_CONTEXT=v1` để quay lại).
- Test `test_cause_context_v2_keeps_independent_verified_causes`. Pytest backend: 300 passed, 12 skipped.

Gate ngoại tuyến (so `2026-12-09-q200-gate-web021-022` → `2026-12-09-q200-gate-cause-v2`):

| Chỉ số | web021-022 | cause-v2 |
|---|---|---|
| ngữ cảnh có chunk vàng | 161/185 | 167/185 (vi 113→118, zh 25→26) |
| đủ từ khoá trong ngữ cảnh | 166/185 | 172/185 |
| câu tới LLM / chặn câu ngoài kho | 184/185, 9/15 | 184/185, 9/15 |
| Recall@5 / MRR | 0,897 / 0,716 | 0,897 / 0,718 |

Mới có ngữ cảnh đúng: Q200-008, 025, 051, 110, 117, 154; không câu nào mất. Conversation gate
(`2026-12-09-conversation-gate-cause-v2`, so `-paint`): 41/43, nối tiếp 21/23 giữ nguyên; từ khoá ngữ cảnh 36→37/43 (C16-1).

Groq (`2026-12-09-q200-llm-cause-v2`, `-r2`, `2026-12-09-rag-cause-v2`; v1 prompt, không fallback Ollama, DELAY=70; 7 lượt,
một 429 theo phút ở Q200-008 được app tự thử lại sau 6 s, không 429 theo ngày):
- Q200-007, 021: đúng (Bắc xanh / Nam vàng; trích KC-6c82, KC-04af, KC-879).
- Q200-008: đúng phe (bà Hương sơn lại khi "phía đối phương" tạo hai màu, trích L020) và lý do hiện nay "phục dựng để tái hiện
  ký ức thời kỳ chia cắt" (KC-879). Hết lỗi "sau 1960". Vẫn không nêu 2014: đoạn có năm (KC-3c6b) hạng 11, ngoài nhóm ứng viên.
- Q200-025: lần 1 nêu đúng mục đích phục dựng ("旨在突出统一与领土完整的意义") nhưng ghép việc Bắc đổi đỏ→xanh thời chia cắt
  vào "quyết định phục dựng" (lỗi quan hệ thời gian của model; KC-04af kể cả hai thời kỳ trong một đoạn). Lần 2 đúng ý chính
  (phục dựng nhằm giáo dục ý nghĩa thống nhất, tái hiện ký ức, trích KC-04af + KC-879) nhưng viết lỏng "北岸决定" và
  "1952年分割时期的涂装方案".
- RAG-028 (zh): đúng chủ thể (miền Nam sơn trước, phía Bắc sơn lại để cầu một màu, trích L001/L004/L020); sai tên người kể
  "胡氏老人" (đúng: Nguyễn Thị Hương).
- RAG-047: đúng chủ thể nhưng đơn giản (trích KC-6c82: bờ Bắc sơn xanh, bờ Nam sơn vàng; 1954–1967 hai bên quản lý).

"Haiền Lương" (Q200-008 lượt trước): không có lớp kiểm tên riêng/địa danh trong `validate_llm_output` (chỉ năm, số, tiền,
hiệu lực, tiến độ, trích dẫn, ngôn ngữ, chủ thể). Trong 242 câu trả lời Groq đã lưu chỉ gặp 1 lần (lỗi sinh ngẫu nhiên);
"Hiển Lương" 6 lần là do 120 đoạn OCR trong kho viết như vậy. Không thêm hậu xử lý; prompt đã yêu cầu giữ tên riêng thống nhất.

Gate giảm Recall@5 sau khi duyệt WEB021/022 chỉ do Q200-008, 021, 025 (vàng KC-879 rơi khỏi top-5); 006, 007, 011, 020, 024 chỉ
giảm MRR. Đề xuất gold (chờ người dùng duyệt, chưa sửa dataset):
- Q200-007, Q200-021 (màu hai nửa cầu thời chia cắt): thêm `also_relevant_chunk_ids` KC-6c82 (WEB022) và KC-04af (WEB021)
  — nêu Bắc xanh / Nam vàng; không thay KC-879 vì chỉ KC-879 có "vạch trắng".
- Q200-008, Q200-025 (vì sao lan can bây giờ xanh-vàng): thêm KC-6c82, KC-04af (lý do phục dựng: tạo điểm nhấn, giáo dục ý
  nghĩa thống nhất) và KC-3c6b (WEB021, mốc 2014, "nhằm nêu bật giá trị và ý nghĩa thống nhất") — đề xuất đưa vào
  `expected_chunk_ids` cùng KC-879 vì trả lời thẳng "bây giờ"; nếu muốn giữ nguyên Recall thì để ở `also_relevant`.
  Có thể thêm `answer_keywords` biến thể "thống nhất" / "điểm nhấn".
- Q200-006 (cầu đầu tiên 1928, gỗ), Q200-011 (bố cục không gian), Q200-024 (tải trọng 18 tấn): KHÔNG thêm — KC-3c6b/04af/6c82/
  bbb2 không chứa đáp án; đây là xếp hạng sai (khớp từ "lần đầu tiên", "khu di tích", "1952 … 178 m").

Còn mở: Q200-008 thiếu mốc 2014; Q200-025 dễ trộn hai thời kỳ trong KC-04af; tên người kể trong câu zh (RAG-028);
xếp hạng WEB021/022 quá cao ở câu không hỏi về màu sơn (006, 011, 024).
