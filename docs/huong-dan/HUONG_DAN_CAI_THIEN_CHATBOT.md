# Hướng dẫn cải thiện chatbot RAG: ngữ cảnh, tốc độ, độ chính xác

Ngày lập: 03/12/2026. Dựa trên code `main` @ `7cd8dc2` (chỉ đọc, không sửa repo).

Các file đã đọc: `museum-guide/backend/app/api/chat.py`, `services/rag_service.py` (hàm `answer`), `services/llm_service.py`, `config.py`, `.env.example`, `frontend/src/App.tsx` (`changeChatScope`, `send`), `docs/bao-cao/rag-chatbot/GROQ_RUNTIME_REPORT.txt`, các bộ đánh giá trong `museum-guide/tests/evaluation/`.

---

## 1. Hiện trạng: những gì code đang làm

| Khía cạnh | Code hiện tại | Hệ quả |
|---|---|---|
| Phiên hội thoại | Frontend `App.tsx::sessionOf` tạo session mới cho mỗi cặp khu + phạm vi, và `chat.py::_prepare` còn băm thêm `session_id` theo **cả** `zone_id + topic_id + item_id` | Khách đổi sang hiện vật khác trong cùng khu thì giao diện vẫn hiện các câu cũ (App.tsx giữ luồng + dòng phân cách), nhưng backend **không còn nhớ** gì. Hỏi "so với hiện vật lúc nãy thì sao?" sẽ trượt. |
| Nhận diện câu nối tiếp | `is_followup()`: ≤ 4 từ hoặc khớp regex `_FOLLOWUP` (còn, thế, vậy, cầu đó, cột đó, kỹ hơn…) | Bỏ sót đại từ phổ biến: "nó", "ông ấy", "họ", "lúc đó", "khi ấy", "ở đó", "người ta", "phía bên kia". Ví dụ "Tại sao người Pháp lại làm như vậy?" (7 từ) không được coi là nối tiếp. |
| Truy vấn cho câu nối tiếp | Ghép thô `message + câu hỏi trước` (`rq = f"{message} {previous}"`) | Câu ghép có nhiều từ của câu cũ, BM25 dễ kéo về đúng tài liệu cũ thay vì phần mới khách hỏi. |
| Lịch sử gửi LLM | 6 lượt cuối, mỗi lượt 600 ký tự, gồm cả các câu từ chối "Kho tư liệu chưa đủ căn cứ…" | Tốn token (ảnh hưởng hạn mức 8.000 token/phút của Groq Free) và có thể làm model bắt chước lời từ chối. |
| Cache câu trả lời | `cacheable = fast and not followup and visit is None`; `fast` chỉ đúng khi chạy **Ollama cục bộ** | Với Groq, cache **không bao giờ** được dùng. Câu gợi ý bấm sẵn (chip) lần nào cũng gọi model. |
| Reasoning | `GROQ_REASONING_EFFORT=medium` cho **mọi** câu | Câu tra cứu đơn giản ("cầu dài bao nhiêu?") cũng trả giá suy luận như câu "vì sao". Báo cáo Groq ghi `low` gây lỗi đảo phía ở câu nguyên nhân, nên chỉ hạ cho câu dữ kiện. |
| Truy xuất phụ cho câu "vì sao" | 2 lần tìm "facet" chạy **tuần tự** | Cộng dồn thời gian truy xuất (E5 chạy CPU). |
| Lỗi 429 | Thử lại tối đa 2 lần nếu `Retry-After` ≤ 60 s; không có model dự phòng | Khi demo nhiều người hỏi liền, khách đợi đến 1–2 phút rồi nhận "model không khả dụng". |
| Câu "vì sao" | Prompt yêu cầu "không gán mục đích phía này cho phía kia", nhưng chỉ kiểm bằng **số và năm** sau khi sinh | Lỗi gán sai chủ thể không bị code bắt; báo cáo Groq ghi rõ chưa đạt nghiệm thu. |
| Đo lường | Có `Server-Timing` (retrieval/rerank/llm/total), có `run_llm_eval.py`, `run_retrieval_eval.py` | **Không có** bộ hội thoại nhiều lượt, **không đo** thời gian tới chữ đầu tiên (TTFT) của stream. |

Lưu ý: khung chat đã tách luồng theo từng khu (`threadOf(context) = zone_id`), nên vấn đề "chat dùng chung mọi khu" trong tổng hợp cũ đã được giải quyết một phần. Phần còn thiếu là bộ nhớ backend khi đổi hiện vật trong cùng khu (mục 3.1).

---

## 2. Thứ tự đề xuất

| # | Cải tiến | Mức | Công sức | Lợi ích chính |
|---|---|---|---|---|
| 0 | Bộ đo: hội thoại nhiều lượt + benchmark độ trễ | Bắt buộc trước | 0,5 ngày | Có số liệu trước/sau cho báo cáo |
| 1 | Giữ trí nhớ hội thoại trong cùng khu | P1 | 0,5 ngày | Ngữ cảnh |
| 2 | Nhận diện câu nối tiếp + viết lại truy vấn | P1 | 1 ngày | Ngữ cảnh, độ chính xác truy xuất |
| 3 | Lịch sử gọn: bỏ lượt từ chối, thêm "chủ đề đang nói" | P1 | 0,5 ngày | Ngữ cảnh, token |
| 4 | Cache cho Groq + làm nóng câu gợi ý | P1 | 0,5 ngày | Tốc độ, chống 429 |
| 5 | Reasoning và max token theo loại câu hỏi | P1 | 0,5 ngày | Tốc độ |
| 6 | Chống 429: model dự phòng, giới hạn song song, thông báo thân thiện | P1 (trước demo) | 1 ngày | Ổn định |
| 7 | Câu "vì sao": bắt buộc trích dẫn nguyên văn + chủ thể, code kiểm | P2 | 1–1,5 ngày | Độ chính xác |
| 8 | Song song hoá truy xuất phụ, thử bật rerank có đo | P2 | 0,5 ngày | Tốc độ / độ chính xác |
| 9 | Vòng phản hồi 👍/👎 và nhật ký lý do từ chối | P3 | 0,5 ngày | Cải tiến lâu dài |

Làm theo thứ tự 0 → 1 → 2 → 3 rồi 4 → 5 → 6. Mỗi bước chạy lại bộ đo ở mục 0 và ghi vào một file nhật ký chung (đề xuất `docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md`).

---

## 3. Chi tiết từng cải tiến

### 0. Bộ đo trước khi sửa (bắt buộc)

**Vì sao:** không có số trước/sau thì không chứng minh được cải tiến, và dễ sửa xong phần này lại hỏng phần khác.

**Cần tạo:**

1. `museum-guide/tests/evaluation/conversation_cases.json`: khoảng 20 hội thoại, mỗi hội thoại 2–4 lượt, có `context` (zone/topic/item) cho từng lượt. Phủ các dạng:
   - Đại từ: "Cầu Hiền Lương xây năm nào?" → "Nó dài bao nhiêu?"
   - Đổi hiện vật trong cùng khu: hỏi ở item A → chuyển item B → "So với hiện vật lúc nãy thì sao?"
   - Đổi chủ đề hẳn: "Cột cờ cao bao nhiêu?" → "Còn đôi bờ thì có gì?" (không được dính sang cột cờ)
   - "Kể kỹ hơn", "vì sao vậy?", "khi đó ai làm việc này?"
   - Câu ngoài kho ở lượt 2 (phải từ chối dù lượt 1 đúng)
   - Ít nhất 3 hội thoại tiếng Anh, 2 tiếng Trung
   Mỗi lượt có `expect_terms` (từ phải có), `forbid_terms` (từ không được có, ví dụ tên đối tượng của lượt trước khi đã đổi chủ đề), `answerable`.
2. `museum-guide/scripts/run_conversation_eval.py`: gửi từng lượt qua `/api/chat/stream` với cùng `session_id`, ghi:
   - TTFT (thời điểm sự kiện `delta` đầu tiên), tổng thời gian (sự kiện `done`), `server_timing` (retrieval, rerank, llm)
   - đúng/sai theo `expect_terms` / `forbid_terms` / từ chối đúng
   - `--delay-seconds` để không dính 429, `--out` thư mục tạm.

**Chỉ số theo dõi** (ghi bảng trong `docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md`):

| Chỉ số | Cách tính |
|---|---|
| Tỉ lệ lượt nối tiếp đúng | lượt 2+ đạt expect và không vi phạm forbid / tổng lượt 2+ |
| Từ chối đúng / từ chối nhầm | như `run_llm_eval.py` |
| TTFT p50 / p95 | từ request tới `delta` đầu |
| Tổng p50 / p95 | từ request tới `done` |
| Token trung bình mỗi lượt | `usage` của Groq nếu có (ghi vào trace) |
| Số lần 429 | đếm mã `llm_rate_limited` |

Chạy thêm 2 bộ có sẵn để chắc không hỏng chỗ khác: `run_retrieval_eval.py --mode hybrid` (không tốn quota) và `run_llm_eval.py --limit 20`.

### 1. Giữ trí nhớ hội thoại trong cùng khu (P1)

**Sửa:** `frontend/src/App.tsx` (`sessionOf`, hiện khoá theo `${key}|${scope}`) **và** `museum-guide/backend/app/api/chat.py` (`_prepare`). Phải sửa cả hai chỗ, vì hiện tại cả frontend lẫn backend đều tách phiên theo hiện vật.

**Cách làm:** frontend dùng một session cho mỗi khu (khoá theo `key`), backend băm `session_id` theo **zone_id** thay vì cả zone+topic+item. Phạm vi hiện vật hiện tại vẫn truyền qua `scope` như cũ để truy xuất đúng chỗ khách đang đứng. Khi lưu lịch sử, kèm nhãn nơi hỏi (ví dụ ghi vào nội dung lượt user dạng ngắn "[tại: Nhà trưng bày › Chủ đề 2 › Hiện vật X]") để model biết câu trước hỏi ở đâu. Không cần cột DB mới.

Giữ nguyên quy tắc hiện có: sang **khu khác** thì là luồng khác (đúng với giao diện).

**Đo:** tỉ lệ đúng của nhóm "đổi hiện vật trong cùng khu" trong bộ hội thoại. Kỳ vọng tăng rõ; nhóm "đổi khu" không được giảm.

### 2. Nhận diện câu nối tiếp và viết lại truy vấn (P1)

**Sửa:** `services/rag_service.py` (`_FOLLOWUP`, `is_followup`, đoạn tạo `rq`), `services/visit_context.py` (`HERE` nếu cần), test trong `tests/test_rag_pipeline.py`.

**Cách làm, hai tầng:**

- **Tầng 1 (không tốn quota):** mở rộng regex đại từ vi/en/zh: `nó, ông ấy, bà ấy, họ, người đó, lúc đó, khi ấy, hồi đó, ở đó, nơi đó, việc đó, điều này, phía kia, bên kia`; en: `it, he, she, they, there, that time, those`; zh: `它, 他, 她, 他们, 那里, 当时`. Thay vì ghép toàn văn câu trước, chỉ lấy **chủ thể** của câu trước (các từ trong glossary/tên riêng mà `prepare_question` và `mentioned_zones` đã nhận ra) rồi ghép vào câu hiện tại.
- **Tầng 2 (tuỳ chọn, bật bằng cấu hình `RAG_QUERY_REWRITE=true`):** chỉ khi tầng 1 xác định là câu nối tiếp, gọi một model nhỏ, nhanh trên Groq (ví dụ `llama-3.1-8b-instant`) với prompt rất ngắn: "Viết lại câu hỏi cuối thành câu hỏi độc lập, giữ nguyên ngôn ngữ, không trả lời". Câu viết lại **chỉ dùng cho truy xuất**; câu gửi model chính vẫn là câu gốc của khách và lịch sử. Hết thời gian 1,5 s hoặc lỗi thì quay về tầng 1.

Không ảnh hưởng cổng bằng chứng: câu viết lại vẫn phải qua `evidence_ok` như cũ.

**Đo:** tỉ lệ nối tiếp đúng; Recall@5 của truy xuất ở lượt 2+ (thêm vào script ở mục 0 bằng cách ghi `retrieved` trong trace); độ trễ thêm của tầng 2 (mục tiêu < 400 ms p50).

### 3. Lịch sử gọn và có "chủ đề đang nói" (P1)

**Sửa:** `api/chat.py` (`_prepare`), `services/rag_service.py` (vòng `for h in history[-6:]`).

**Cách làm:**
- Bỏ các lượt assistant là câu từ chối (`MSG["insufficient"]`, lời báo model không khả dụng) và lượt user tương ứng khỏi lịch sử gửi LLM.
- Bỏ nhãn `[S#]` trong câu trả lời cũ trước khi gửi (nhãn của lượt trước không khớp CONTEXT lượt này, dễ làm model trích sai nhãn).
- Giảm còn 4 lượt gần nhất; câu trả lời cũ cắt 400 ký tự.
- Thêm một dòng ngắn trong user message: `CONVERSATION SUBJECT: <chủ thể câu trước>` lấy từ tầng 1 mục 2.

**Đo:** token đầu vào trung bình mỗi lượt (kỳ vọng giảm 20–35%), tỉ lệ nối tiếp đúng không giảm, cảnh báo `removed_unknown_citation_labels` giảm.

### 4. Cache cho Groq và làm nóng câu gợi ý (P1, lợi lớn nhất cho demo)

**Sửa:** `services/rag_service.py` (`cacheable`, `cache_key`), `main.py` (lifespan, tuỳ chọn), `config.py`.

**Cách làm:**
- Đổi điều kiện: `cacheable = not followup and not history_used` (bỏ phụ thuộc `fast`). Khoá cache thêm phạm vi: `(lang, câu chuẩn hoá, zone_id, topic_id, item_id)`. Vẫn chỉ lưu câu trả lời **không có cảnh báo** và có nguồn như hiện tại, nên không nới kiểm chứng.
- Thêm cấu hình `CHAT_PREWARM=true`: khi backend khởi động (chạy nền, cách nhau vài giây để không chạm hạn mức), gửi lần lượt các câu gợi ý của từng khu (câu trong chip `suggestions` ở frontend; chuyển danh sách đó ra một file JSON dùng chung hoặc copy sang backend) để lấp cache.
- Có thể lưu cache ra SQLite runtime để khởi động lại không mất (tuỳ chọn).

**Đo:** tỉ lệ cache hit khi chạy kịch bản demo; tổng thời gian p50 của câu gợi ý (kỳ vọng dưới 50 ms khi trúng cache); số request Groq mỗi phiên demo.

### 5. Reasoning và độ dài theo loại câu hỏi (P1)

**Sửa:** `services/llm_service.py` (thêm tham số `reasoning_effort` cho `chat()`), `services/rag_service.py` (truyền theo `answer_plan["kind"]` / `question_intent`), `config.py`.

**Cách làm:**
- `lookup`, `time`, `architecture`, `followup` dạng dữ kiện: `reasoning_effort=low`, `max_completion_tokens` khoảng 900.
- `cause`, `historical_explanation`, `comparison`, `meaning`: giữ `medium` (báo cáo Groq ghi `low` gây đảo phía), có thể thử `high` riêng cho `cause` nếu mục 7 chưa đủ.
- Đưa thành cấu hình: `GROQ_REASONING_FACT=low`, `GROQ_REASONING_EXPLAIN=medium`.
- Ghi `usage` (prompt/completion/reasoning tokens) của Groq vào trace để đo.

**Đo:** TTFT và tổng p50 của nhóm câu dữ kiện (kỳ vọng giảm rõ), tỉ lệ đúng của nhóm dữ kiện không giảm; nhóm "vì sao" giữ nguyên.

### 6. Chống lỗi 429 khi demo (P1, làm trước buổi bảo vệ)

**Sửa:** `services/llm_service.py`, `config.py`, `.env.example`, frontend `App.tsx` / `i18n.tsx` (thông báo).

**Cách làm:**
- `GROQ_FALLBACK_MODELS=openai/gpt-oss-20b` (danh sách phân cách dấu phẩy). Khi model chính trả 429 mà `Retry-After` > 5 s, chuyển ngay sang model kế tiếp thay vì ngồi đợi. Theo tài liệu Groq, hạn mức tính theo từng model trong tổ chức, nên model dự phòng có hạn mức riêng; nên kiểm tra lại trong trang Limits của console trước khi chọn. Câu trả lời của model dự phòng vẫn qua đúng các bước kiểm nguồn; ghi `llm_model` vào payload để biết câu nào dùng dự phòng.
- Đọc header `x-ratelimit-remaining-tokens` / `x-ratelimit-reset-tokens` sau mỗi lần gọi; nếu còn ít hơn ước lượng token của câu sắp gửi thì chủ động dùng dự phòng hoặc chờ ngắn.
- Giới hạn song song: `asyncio.Semaphore(2)` quanh lần gọi Groq để nhiều khách cùng hỏi không đốt hết token/phút trong vài giây.
- Frontend: khi nhận `llm_rate_limited`, hiện "Hướng dẫn viên đang bận, thử lại sau N giây" kèm nút thử lại tự bật khi hết đếm ngược.
- Kết hợp mục 4 (cache, làm nóng) và mục 3 (ít token hơn) là cách giảm 429 hiệu quả nhất.

**Đo:** chạy 10 câu liên tiếp không delay (kịch bản "cả lớp cùng hỏi"): số 429 lộ ra cho khách, tổng thời gian p95.

### 7. Câu "vì sao": buộc trích dẫn nguyên văn và chủ thể, code kiểm (P2)

**Vấn đề:** model gán mục đích hay hành động cho sai bên. Hiện code chỉ kiểm năm và số, không kiểm "ai làm gì".

**Sửa:** `services/guide_response.py` (`guide_schema`, `render_guide_response`), `services/rag_service.py` (`validate_guide_output`, đoạn repair), test `tests/test_guide_response.py`.

**Cách làm (giữ LLM là người viết, chỉ thêm bằng chứng kiểm được):**
- Với `answer_plan["kind"] in {"cause", "historical_explanation", "comparison"}`, mở rộng schema mỗi statement: `{text, evidence, actor, quote}`. `actor` là chủ thể hành động chính của đoạn (ví dụ "chính quyền Sài Gòn", "phía miền Bắc"); `quote` là một cụm **nguyên văn** ngắn (≤ 25 từ) trong đoạn tư liệu được trích, chứa hành động hoặc mục đích đó.
- Code kiểm: `quote` (sau `fold`) phải là chuỗi con của nội dung một đoạn trong `evidence`; `actor` (hoặc tên viết tắt đã có trong glossary) phải xuất hiện trong câu chứa `quote` hoặc câu ngay trước đó (để xử lý đại từ). Không đạt → cảnh báo `actor_not_in_quote` → dùng đúng một vòng repair hiện có với phản hồi cụ thể. Vẫn sai → từ chối như các lỗi kiểm nguồn khác.
- `quote` và `actor` **không** hiện cho khách, chỉ ghi trace. Câu trả lời vẫn là văn của model, không ghép câu trích.

Đây là kiểm thêm, không nới bất kỳ kiểm tra nào trong `rag_service.py`, đúng quy tắc CLAUDE.md.

**Đo:** chấm tay 10–15 câu "vì sao" (dùng `guide_answer_rubric.json` và các câu nguyên nhân trong `five_zones_cases.json`, `rag_test_dataset_bridge.json`): số câu sai chủ thể/mục đích trước và sau, tỉ lệ từ chối tăng thêm bao nhiêu (chấp nhận tăng nhẹ), độ trễ thêm do repair.

### 8. Song song hoá truy xuất phụ, thử bật rerank có đo (P2)

**Sửa:** `services/rag_service.py` (vòng `for facet in (...)`), `.env`.

**Cách làm:**
- Chạy 2 lần tìm facet bằng `asyncio.gather(run_in_threadpool(...), run_in_threadpool(...))`.
- Ghi riêng thời gian E5 embedding câu hỏi vào trace (để biết retrieval chậm do E5 hay BM25).
- Thử `RAG_RERANK_ENABLED=true`: chạy `run_retrieval_eval.py --mode hybrid --rerank` so với không rerank. Chỉ bật khi MRR/Recall@5 tăng rõ (ví dụ ≥ 3 điểm) và `rerank_ms` p95 < 400 ms trên máy demo.

**Đo:** `retrieval_ms` p50 của câu "vì sao" (kỳ vọng giảm gần một nửa phần facet); bảng metric retrieval có/không rerank.

### 9. Vòng phản hồi và nhật ký từ chối (P3)

**Sửa:** `api/feedback.py`, `api/admin_operations.py` hoặc `AdminPanel.tsx`.

**Cách làm:** trong trang admin thêm mục "Câu hỏi cần xem lại": các câu bị 👎 và các câu bị từ chối, nhóm theo `trace.reason` (`evidence_gate`, `failed_grounding_validation`, `missing_requested_fact`…). Đây là nguồn câu hỏi thật để bổ sung bộ đánh giá và kho tư liệu.

**Đo:** số câu mới đưa vào bộ đánh giá mỗi tuần; tỉ lệ 👍.

---

## 4. Prompt dán vào Claude Code

Mẹo chung: mỗi prompt chạy trong một phiên mới (hoặc `/clear` trước khi dán). Các phiên nối với nhau qua `docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md`. Chạy ở thư mục gốc repo. Theo CLAUDE.md, bạn tự commit/push, nên các prompt đều dặn không commit.

### Prompt A: bộ đo (mục 0)

```text
Repo: app thuyết minh bảo tàng, chatbot RAG dùng Groq (xem CLAUDE.md). Chỉ đọc những file nêu dưới; đọc hàm cần dùng thay vì cả file. Không commit.

Mục tiêu: tạo bộ đo cho hội thoại nhiều lượt và độ trễ, CHƯA sửa logic chatbot.

Đọc: museum-guide/backend/app/api/chat.py, museum-guide/scripts/run_llm_eval.py (phần tham số, cách gọi API, cách ghi output),
museum-guide/tests/evaluation/five_zones_cases.json (vài mục đầu, để lấy zone/topic/item id thật), museum-guide/knowledge_base/zones.json (id hợp lệ).

1. Tạo museum-guide/tests/evaluation/conversation_cases.json: 20 hội thoại, mỗi hội thoại 2–4 lượt, mỗi lượt có
   q, language, context {zone_id, topic_id?, item_id?}, expect_terms, forbid_terms, answerable.
   Phủ: đại từ (nó, ông ấy, họ, lúc đó, ở đó), đổi hiện vật trong cùng khu rồi hỏi "so với lúc nãy",
   đổi chủ đề hẳn (forbid tên đối tượng cũ), "kể kỹ hơn", "vì sao vậy", câu ngoài kho ở lượt 2.
   Ít nhất 3 hội thoại tiếng Anh, 2 tiếng Trung. Chỉ dùng dữ kiện có trong kho; nếu không chắc, kiểm bằng GET /api/search.
2. Tạo museum-guide/scripts/run_conversation_eval.py: gửi từng lượt qua POST /api/chat/stream (cùng session_id trong một hội thoại),
   đo TTFT (sự kiện delta đầu), tổng thời gian (done), đọc server_timing, chấm expect/forbid/abstain, đếm lỗi llm_rate_limited.
   Tham số: --base (mặc định http://127.0.0.1:8077), --only, --delay-seconds (mặc định 3), --out (bắt buộc, thư mục tạm).
   In bảng tóm tắt: tỉ lệ lượt nối tiếp đúng, từ chối đúng/nhầm, TTFT p50/p95, tổng p50/p95, số 429.
3. Thêm vào trace của rag_service (không đổi payload công khai) số token usage nếu Groq trả về, để script đọc được qua log hoặc bỏ qua nếu khó.
4. Chạy script một lần với backend đang chạy (nếu backend chưa chạy, dừng và nhắc tôi chạy ./run.sh run-online).
5. Tạo docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md, ghi bảng "Mốc ban đầu" và danh sách id lượt sai. Dừng.
```

### Prompt B: ngữ cảnh hội thoại (mục 1, 2, 3)

```text
Đọc docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md trước. Không commit. Không nới các kiểm tra bằng chứng trong rag_service.py.

Đọc: museum-guide/backend/app/api/chat.py (_prepare, _record), museum-guide/backend/app/services/rag_service.py
(is_followup, _FOLLOWUP, đầu hàm answer tới chỗ tạo rq, vòng for h in history), services/visit_context.py (HERE, mentioned_zones),
services/query_plan.py (prepare_question), frontend/src/App.tsx (sessionOf, changeChatScope).

1. Trí nhớ trong cùng khu: App.tsx sessionOf hiện khoá theo `${key}|${scope}`, đổi thành một session cho mỗi khu (key);
   chat.py _prepare băm session_id theo zone_id thay vì zone+topic+item. scope hiện vật vẫn giữ để truy xuất.
   Lượt user lưu kèm nhãn nơi hỏi ngắn để model biết câu trước hỏi ở hiện vật nào. Đổi khu vẫn là phiên khác.
2. Câu nối tiếp: mở rộng _FOLLOWUP với đại từ vi/en/zh (nó, ông ấy, bà ấy, họ, người đó, lúc đó, khi ấy, hồi đó, ở đó, nơi đó,
   việc đó, điều này, phía kia, bên kia; it, he, she, they, there, at that time; 它, 他, 她, 他们, 那里, 当时).
   Với câu nối tiếp, thay vì ghép toàn văn câu trước vào rq, chỉ ghép CHỦ THỂ của câu trước (tên riêng, thuật ngữ glossary, tên khu).
3. Thêm cấu hình RAG_QUERY_REWRITE (mặc định false) và GROQ_REWRITE_MODEL (mặc định llama-3.1-8b-instant). Khi bật và là câu nối tiếp,
   gọi model nhỏ viết lại thành câu hỏi độc lập (cùng ngôn ngữ, không trả lời, timeout 1.5s); câu viết lại CHỈ dùng làm truy vấn
   truy xuất, câu gửi model chính vẫn là câu gốc. Lỗi/timeout thì dùng bước 2. Ghi rewrite_query và rewrite_ms vào trace.
4. Lịch sử gửi LLM: bỏ cặp lượt có câu trả lời là lời từ chối hoặc báo lỗi model; bỏ nhãn [S#]/[I#] trong câu trả lời cũ;
   tối đa 4 lượt, câu trả lời cắt 400 ký tự; thêm dòng CONVERSATION SUBJECT vào user message khi là câu nối tiếp.
5. Thêm test trong tests/test_rag_pipeline.py và tests/test_api.py (dùng MockTransport như test hiện có) cho: đại từ "nó",
   đổi hiện vật cùng khu vẫn thấy lịch sử, đổi khu không thấy, lịch sử không chứa lời từ chối, rewrite lỗi thì quay về bước 2.
6. Chạy chỉ các file test vừa sửa, rồi npx vitest run nếu đã sửa App.tsx. Chạy run_conversation_eval.py (tắt rồi bật RAG_QUERY_REWRITE)
   và thêm 2 cột "Sau B" vào bảng trong docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md. Dừng.
```

### Prompt C: tốc độ và chống 429 (mục 4, 5, 6)

```text
Đọc docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md trước. Không commit. Không nới các kiểm tra bằng chứng.

Đọc: services/llm_service.py (chat, _stream), services/rag_service.py (cacheable, cache_key, chỗ gọi self.llm.chat, đoạn repair),
config.py, .env.example, frontend/src/App.tsx (xử lý lỗi trong send), frontend/src/i18n.tsx (chỉ khoá liên quan lỗi/bận).

1. Cache: bỏ phụ thuộc `fast` trong cacheable; chỉ cache câu không nối tiếp, không dùng lịch sử. Khoá gồm (lang, câu chuẩn hoá,
   zone_id, topic_id, item_id). Giữ điều kiện chỉ lưu câu có nguồn và không cảnh báo.
2. CHAT_PREWARM (mặc định false): khi khởi động, task nền gửi lần lượt các câu gợi ý của từng khu (lấy từ frontend; chuyển ra
   một file JSON dùng chung nếu cần) qua rag.answer, cách nhau 4 giây, dừng nếu gặp llm_rate_limited.
3. Reasoning theo loại câu: thêm tham số reasoning_effort và max_tokens cho LLMService.chat. Câu lookup/time/architecture/followup dữ kiện
   dùng GROQ_REASONING_FACT (mặc định low) và tối đa ~900 token; cause/historical_explanation/comparison/meaning dùng
   GROQ_REASONING_EXPLAIN (mặc định medium). Ghi usage và reasoning_effort vào trace.
4. Chống 429: GROQ_FALLBACK_MODELS (danh sách, mặc định rỗng; gợi ý openai/gpt-oss-20b). Khi 429 và Retry-After > 5s hoặc không có,
   chuyển ngay sang model kế tiếp; kết quả vẫn qua mọi bước kiểm nguồn; ghi llm_model thực dùng vào trace/payload.
   Đọc x-ratelimit-remaining-tokens để chọn dự phòng sớm. Thêm asyncio.Semaphore (LLM_MAX_CONCURRENCY, mặc định 2) quanh lần gọi Groq.
5. Frontend: khi lỗi llm_rate_limited, hiện thông báo thân thiện vi/en/zh kèm đếm ngược và nút thử lại.
6. Test với MockTransport: 429 → dùng model dự phòng; cache trúng theo scope và không trúng khi khác item; reasoning_effort đúng theo intent.
   Chỉ chạy các file test liên quan + npx vitest run.
7. Chạy run_conversation_eval.py và một lượt 10 câu không delay; ghi cột "Sau C" (TTFT, tổng p50/p95, số 429, cache hit). Dừng.
```

### Prompt D: câu "vì sao" kiểm chủ thể (mục 7)

```text
Đọc docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md và docs/bao-cao/rag-chatbot/LLM_FIRST_GUIDE_REPORT.txt (chỉ phần kết luận). Không commit.
Quy tắc: LLM vẫn là người viết câu trả lời; không thay bằng câu trích ghép, không thêm FAQ; không nới kiểm tra hiện có.

Đọc: services/guide_response.py (guide_schema, render_guide_response, evidence_catalog), services/rag_service.py
(validate_guide_output, đoạn tạo sp cho groq, đoạn repair), tests/test_guide_response.py.

1. Khi answer_plan["kind"] thuộc {cause, historical_explanation, comparison}: mở rộng schema mỗi statement thành
   {text, evidence, actor, quote}. actor = chủ thể hành động chính của đoạn; quote = cụm nguyên văn ≤ 25 từ trong một đoạn evidence,
   chứa hành động hoặc mục đích đó. Thêm 2 câu hướng dẫn ngắn vào prompt Groq cho trường hợp này.
2. Kiểm bằng code (so khớp sau fold): quote phải là chuỗi con của nội dung một đoạn trong evidence; actor (hoặc bí danh trong glossary)
   phải xuất hiện trong câu chứa quote hoặc câu liền trước. Lỗi → cảnh báo actor_not_in_quote / quote_not_in_evidence,
   đưa vào vòng repair hiện có với phản hồi cụ thể (đoạn nào, actor nào). Vẫn lỗi → từ chối như failed_grounding_validation.
3. actor và quote chỉ ghi vào trace, không hiện cho khách.
4. Test: quote bịa → repair; actor sai bên → repair rồi từ chối nếu vẫn sai; câu dữ kiện (lookup) không bị ảnh hưởng.
5. Chạy run_llm_eval.py --only <các id câu nguyên nhân> và run_conversation_eval.py; xuất transcript để tôi chấm tay.
   Ghi vào docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md: số câu sai chủ thể trước/sau (chấm tay), tỉ lệ từ chối, độ trễ thêm. Dừng.
```

### Prompt E: truy xuất (mục 8)

```text
Đọc docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md. Không commit.
Đọc: services/rag_service.py (vòng for facet), services/retrieval_service.py (search, phần dense và rerank), scripts/run_retrieval_eval.py (tham số).
1. Chạy 2 lần tìm facet song song bằng asyncio.gather + run_in_threadpool. Ghi thời gian embedding câu hỏi (E5) riêng vào qp/trace.
2. Chạy run_retrieval_eval.py --mode hybrid và --mode hybrid --rerank, --out vào thư mục tạm (không ghi đè docs/retrieval_eval_results.json).
   So sánh Recall@5, MRR, NDCG@5, rerank_ms p95. Chỉ đề xuất bật RAG_RERANK_ENABLED nếu MRR hoặc Recall@5 tăng ≥ 3 điểm và rerank_ms p95 < 400 ms.
3. Ghi bảng kết quả vào docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md. Dừng.
```

---

## 5. Gợi ý trình bày trong báo cáo

Sau khi làm xong, bảng `docs/lo-trinh-nhat-ky/CHATBOT_WORKLOG.md` cho bạn sẵn một bảng "trước/sau" gồm: tỉ lệ nối tiếp đúng, từ chối đúng/nhầm, TTFT và tổng p50/p95, token mỗi lượt, số 429, số câu "vì sao" sai chủ thể (chấm tay). Nên ghi rõ chỉ số nào chấm bằng từ khoá (tự động, chỉ là ước lượng) và chỉ số nào chấm tay, giống cách `docs/bao-cao/rag-chatbot/GROQ_RUNTIME_REPORT.txt` đang làm.

Tài liệu tham khảo về hạn mức Groq: https://console.groq.com/docs/rate-limits (hạn mức có thể đổi, kiểm tra trang Limits trong console trước buổi demo).
