# Agent biết danh mục bảo tàng

Ngày cập nhật: 22/12/2026. Cấu hình: `RAG_AGENT_MODE=first` (mặc định mới).

## 1. Vấn đề của pipeline cũ

Pipeline cũ chỉ biết **5 đoạn tư liệu vừa tìm được**. Nó không có danh sách những khu, câu chuyện, hiện vật mà bảo tàng đang trưng bày. Khi lần tìm đầu lệch chủ đề, câu trả lời được viết từ đoạn sai hoặc bị từ chối, dù bảo tàng có đúng hiện vật đó.

Ví dụ: khách đứng ở **Cầu Hiền Lương** hỏi *"Học sinh Vĩnh Linh sơ tán theo kế hoạch K.8 như thế nào?"*.

- Lần tìm đầu trong phạm vi khu cầu trả về các đoạn về cột cờ và Hiệp định Paris.
- Nhà trưng bày có hiện vật *"Hành lý của học sinh sơ tán (Kế hoạch K.8)"* với 11 đoạn tư liệu, nhưng pipeline cũ không biết mục đó tồn tại.

Agent cũ (`auto`/`always`) cũng không sửa được trường hợp này. Lý do là nó chỉ chạy **sau** cổng bằng chứng và không có bản đồ bảo tàng.

## 2. Thiết kế mới

```
câu hỏi + nơi khách đứng
        │
        ▼
tìm lần đầu (BM25 + TF-IDF + E5, như cũ) ──► cổng bằng chứng (như cũ)
        │
        ▼
CÓ CẦN AGENT? (quyết định bằng code, không tốn lượt gọi LLM)
  • cổng chặn ................................ gate_failed
  • câu gọi tên một mục trong danh mục, nhưng
    lần tìm đầu không lấy được đoạn nào của mục ... catalog_miss
  • câu giải thích / so sánh / kể chuyện ...... complex
  • còn lại: ĐƯỜNG NHANH, 1 lần gọi LLM như trước
        │ cần
        ▼
AGENT (≤ 3 vòng, ≤ 3 tool mỗi vòng, ≤ 8 giây, ≤ 8 đoạn)
  prompt có BẢN ĐỒ BẢO TÀNG + gợi ý mục do code so khớp
  kết thúc bằng "DONE R4 R5" (đoạn đã chọn) hoặc "NOT_FOUND"
        │
        ▼
câu bị cổng chặn chỉ được cứu khi qua 1 trong 2 kiểm tra độc lập:
  (1) chính cổng bằng chứng cho qua trên các đoạn agent chọn
  (2) agent đã mở mục X, bộ so khớp bằng code cũng chỉ ra X,
      và đoạn được chọn là đoạn nối thẳng của X
        │
        ▼
PHA VIẾT + KIỂM NGUỒN (giữ nguyên): chỉ dùng đoạn agent chọn,
đối chiếu số, năm, mã nguồn; sai thì sửa 1 lần, vẫn sai thì từ chối
```

## 3. Bản đồ bảo tàng (`services/museum_catalog.py`)

Bản đồ được dựng tự động lúc máy chủ khởi động từ `knowledge_base/zones.json` và các phạm vi bằng chứng mà `ContextManager` đã nối sẵn. Kho thêm mục hay thêm đoạn thì bản đồ tự đổi theo, không có dữ kiện nào viết tay.

| Thành phần | Số lượng (kho published) |
|---|---|
| Khu | 6: cầu, kỳ đài, nhà trưng bày, tượng đài, nhà liên hợp, đồn công an |
| Câu chuyện ở cầu và kỳ đài | 8 |
| Chủ đề nhà trưng bày | 4, gồm 27 hiện vật, cộng gian khánh tiết |
| Đoạn tư liệu | 941, từ 62 nguồn |
| Ảnh | 87 |
| Sự kiện trên dòng thời gian | 31 (1928–1967) |

Mỗi dòng trên bản đồ có dạng `khoá · loại · tên · thời kỳ · [số đoạn tư liệu]`, ví dụ:

```
- museum/topic-2/hanh-ly · hiện vật · Hành lý của học sinh sơ tán (Kế hoạch K.8) · [11 passages]
```

Bản đồ cũng ghi rõ những gì kho **không có**: giờ mở cửa, giá vé, thời tiết, số khách, đường đi. Toàn bộ bản đồ dài khoảng 5.000 ký tự (~1.500–2.000 token).

## 4. Bộ tool: 5 tool, mỗi tool một việc

| Tool | Dùng khi | Ghi chú |
|---|---|---|
| `get_exhibit(exhibit, focus)` | Câu hỏi nói về một mục trên bản đồ, hoặc "cái này", "ở đây" | Trả các mục con và đoạn tư liệu nối thẳng của mục. Lời giới thiệu chỉ để định hướng, không được dẫn làm nguồn |
| `search_archive(query, exhibit)` | Không mục nào trên bản đồ khớp, hoặc còn thiếu một dữ kiện | Có thể giới hạn tìm trong một mục |
| `read_passage(ref)` | Đoạn trích bị cắt trước dữ kiện cần | |
| `get_timeline(period, query)` | Hỏi "khi nào", thứ tự sự kiện | |
| `find_source_disagreements(query)` | Con số hoặc ngày tháng mà các nguồn ghi khác nhau | |

Mọi tool chỉ đọc dữ liệu. Kết quả tool được đánh dấu là dữ liệu không tin cậy và không lộ `chunk_id`.

Không có tool vé hay lượt tham quan. Đó là dữ liệu vận hành nằm trong CSDL nghiệp vụ PostgreSQL, thay đổi theo ngày, và giao diện vé đã hiển thị sẵn. Đưa dữ liệu này vào agent cần thêm đường truy cập dữ liệu cá nhân của khách, nên chưa làm.

## 5. Kết quả đo (offline, không gọi LLM)

Chạy lại bằng lệnh:

```bash
cd museum-guide/backend
python ../scripts/eval_museum_agent.py --db ../data/published/museum-guide.db
```

**Bộ câu hỏi `tests/evaluation/museum_agent_cases.json`** gồm 26 câu kiểu khách tham quan: 22 câu có đáp án, 4 câu phải từ chối.

| Chỉ số | Kết quả |
|---|---|
| Pipeline cũ: top-5 có đoạn của đúng mục | 16/22 |
| Pipeline cũ: từ chối nhầm ở cổng | 2/22 |
| Bộ so khớp danh mục: đúng mục ở vị trí 1 | 20/22 |
| Bộ so khớp danh mục: đúng mục trong top 4 | 21/22 |
| Câu bị từ chối nhầm được cứu khi agent mở mục gợi ý | 2/2 |
| Câu phải từ chối mà agent bị gọi | 0/4 |

**Bộ Q200 và bộ 5 khu:** đo số câu sẽ gọi agent, tức chi phí thêm.

| Bộ | Gọi agent | Lý do |
|---|---|---|
| Q200 (194 câu, trừ 6 câu dữ liệu vận hành) | 57 (29%) | 33 câu giải thích/kể chuyện (agent cũ ở chế độ `auto` cũng đã gọi các câu này), 21 `catalog_miss`, 3 `gate_failed` |
| 5 khu (76 câu) | 18 (24%) | |

**Giới hạn của phép đo:**

- Đo trên máy không có model E5. Truy xuất chỉ dùng BM25 + TF-IDF, nên số liệu có thể khác khi chạy bản Docker có E5.
- Bộ 26 câu do nhóm phát triển tự viết khi đã biết tên các mục. Kết quả so khớp danh mục vì vậy có thể lạc quan hơn câu hỏi thật của khách.
- Chưa đo chất lượng câu trả lời có LLM thật. Cách chạy với Groq thật:

```bash
python ../scripts/eval_museum_agent.py --db ../data/published/museum-guide.db --live --out /tmp/agent_live.json
```

## 6. Chi phí và an toàn

- Mỗi lần agent chạy tốn thêm 2–4 lần gọi Groq. Đường nhanh vẫn giữ 1 lần gọi.
- Lỗi ở pha agent (hết hạn mức, hết giờ, tool lỗi) đều quay về kết quả và quyết định của pipeline cũ.
- Câu nhắc thực thể lạ ngoài kho (ví dụ "Eiffel") và câu hỏi dữ liệu vận hành (giá vé, giờ mở cửa) bị từ chối trước khi gọi agent.
- Câu có đáp án trong chủ đề nhưng kho không ghi (ví dụ "Kiến trúc sư nào thiết kế nhà trưng bày?") vẫn do pha viết và kiểm nguồn chặn, như trước.

## 7. Cấu hình

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `RAG_AGENT_MODE` | `first` | `first` = thiết kế mới; `auto`/`always` = cách cũ; `off` = tắt |
| `RAG_AGENT_MAX_ROUNDS` | 3 | Số vòng gọi tool tối đa |
| `RAG_AGENT_BUDGET_S` | 8 | Thời gian tối đa cho pha agent (giây) |
| `RAG_AGENT_MAX_PASSAGES` | 8 | Số đoạn tối đa trong sổ bằng chứng |
| `GROQ_REASONING_AGENT` | low | Mức suy luận của model trong pha agent |

## 8. Hiểu câu hỏi về bảo tàng và điều hướng khách (`services/museum_intent.py`)

Log dùng thử ngày 22/12/2026 có 15 câu. Câu lịch sử trả lời tốt, nhưng 7/11 câu về **bảo tàng** sai hoặc bị từ chối. Ví dụ "Chủ đề 2 trưng bày những hiện vật gì?" nhận câu trả lời "không nêu rõ hiện vật cụ thể". Lý do: sách không có câu nào liệt kê hiện vật đang trưng bày; thông tin đó nằm trong danh mục trưng bày của chính ứng dụng (`zones.json`).

Trước khi tìm tư liệu, code phân loại câu hỏi (không gọi LLM):

| Loại | Ví dụ | Trả lời |
|---|---|---|
| Tổng quan | "Khu di tích có gì nổi bật?" | 6 khu + nút đi tới |
| Lộ trình | "Nên bắt đầu từ đâu?", "Đi đâu tiếp?" | Theo thứ tự hành trình trên trang chủ, tính từ khu khách đang đứng |
| Có gì / có X không | "Chủ đề 2 có những hiện vật gì?", "Có hiện vật nào về loa không?" | Liệt kê từ danh mục + nút |
| Ở đâu trong bảo tàng | "Chuyện chọi loa xem ở đâu?" | Khu › chủ đề › hiện vật, nơi khác kể cùng câu chuyện, + nút |
| Lịch sử (mặc định) | "Loa dùng để làm gì?", "Cột mốc cắm ở đâu?" | Pipeline tư liệu như cũ, kèm nút tới hiện vật có đoạn được dẫn |

Câu nêu tên nguồn, năm, tin tức, quy hoạch, tu bổ ("theo Cục Di sản", "phóng sự VOV5 năm 2025") luôn đi luồng lịch sử.

Câu trả lời nào cũng có trường `navigation`:

```json
[{"key": "museum/topic-2/choi-loa", "kind": "item", "label": "Cuộc chiến “chọi loa” – loa 500W",
  "where": "Nhà trưng bày Vĩ tuyến 17 › Chủ đề 2 – Đầu cầu Vĩnh Linh", "href": "#museum/topic-2/choi-loa"}]
```

Frontend hiện thành nút dưới câu trả lời. Bấm vào là mở đúng hiện vật (`#museum/topic-2/choi-loa`) hoặc đúng câu chuyện (`#bridge/doi-bo`, địa chỉ mới). Frontend chỉ chấp nhận địa chỉ nội bộ của 6 khu.

**Xử lý dữ liệu gây rối** (chỉ trong code, không sửa kho gốc):

- **Mục kể cùng câu chuyện ở hai nơi:** nhận ra khi dùng chung phần lớn đoạn tư liệu (Jaccard ≥ 0,6). Ví dụ "Mẹ Diệm…" ở Kỳ đài và "Mẹ Vĩnh Linh vá cờ" ở Nhà trưng bày chung 7/7 đoạn, nên câu trả lời có nút tới cả hai nơi.
- **Tên gọi khác:** "Nguyễn Thị Diệm" khớp "Mẹ Diệm". Sách ghi "Ngô Thị Diệm" và chú thích rằng các công trình trước viết "Nguyễn Thị Diệm".
- **Lỗi OCR chắc chắn** được sửa trước khi đưa đoạn cho phần viết: "Hiển Lương" (120/604 đoạn sách), "cẩu Hiền Lương", "Tour DA1Z".

**Kết quả:**

| Phép đo | Kết quả |
|---|---|
| 15 câu trong log được phân loại đúng và có nút đúng | 15/15 |
| Câu lịch sử bị nhận nhầm là câu danh mục | 0/14 |
| Câu của bộ Q200 và bộ 5 khu bị chuyển nhầm sang danh mục | 0/280 |

Test: `backend/tests/test_museum_agent.py` (14 test), `backend/tests/test_museum_navigation.py` (24 test), `frontend/src/__tests__/mg.test.ts` (`safeNavHref`).

## 9. Hiểu câu hỏi bằng LLM (`MUSEUM_ROUTER=on`)

**Vấn đề.** Luật ở mục 8 chỉ bắt được những cách hỏi đã biết trước. Đo với câu diễn đạt khác:

| Bộ câu | Chỉ dùng luật |
|---|---|
| `museum_router_dev.json`: 35 câu, dùng khi viết prompt | 10/35 (29%) |
| `museum_router_heldout.json`: 30 câu, soạn trước khi viết prompt, không dùng để chỉnh | 11/30 (37%) |

**Cách làm.** Khi câu hỏi có dấu hiệu hỏi về tham quan ("ở đâu", "dẫn tôi", "có gì", "nên xem", "thích"…), code gọi model chính (Ollama qwen3:4b hoặc Groq) **một lần**:

- Đầu vào: bản đồ bảo tàng, mỗi mục kèm mô tả một dòng (prompt khoảng 4.100 token).
- Đầu ra: chỉ được trả JSON gồm 3 trường: loại câu, khu/chủ đề, và mã mục.
- JSON schema giới hạn mã mục bằng `enum`, nên Ollama không thể sinh ra mã không có thật.
- Câu trả lời vẫn ghép từ danh mục bằng code, nên LLM không bịa được tên hay vị trí hiện vật.

Có thêm loại câu **"gợi ý theo sở thích"** ("thích chuyện phụ nữ thời chiến", "tôi là cựu chiến binh"). LLM chọn mục dựa trên mô tả; câu giới thiệu từng mục lấy từ lời giới thiệu có sẵn.

**Các lớp an toàn:**

- **Câu hỏi dữ kiện** ("năm nào", "vì sao", "bao nhiêu mét", "theo hồ sơ…") luôn đi luồng tư liệu, dù LLM trả lời thế nào.
- **LLM gặp sự cố** (trả linh tinh, mã bịa, Ollama lỗi, quá `MUSEUM_ROUTER_TIMEOUT_S`): quay về luật như cũ. Test bằng LLM giả lập cho thấy khi đó độ chính xác bằng đúng mức chỉ dùng luật, và không câu lịch sử nào bị trả lời bằng danh mục.
- **Câu lịch sử thông thường** không gọi bước này. Chỉ 13% câu của bộ Q200 và 8% câu của bộ 5 khu có gọi.

**Kết quả đã đo** (với LLM giả lập trả đúng ý, tức là chỉ kiểm tra phần code):

| Bộ câu | Kết quả |
|---|---|
| Bộ phát triển | 35/35 |
| Bộ giữ kín | 29/30. Câu H01 "có tất cả bao nhiêu khu" không được gửi cho LLM vì thiếu dấu hiệu; cố ý không sửa để bộ giữ kín vẫn trung thực |

**Chưa đo:** độ chính xác thật của qwen3:4b. Cách đo trên máy có Ollama:

```bash
cd museum-guide/backend
LLM_PROVIDER=ollama OLLAMA_HOST=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:4b-instruct-2507-q4_K_M OFFLINE_MODE=true \
  ../../.venv/bin/python ../scripts/eval_museum_router.py --db ../data/published/museum-guide.db --out /tmp/router.json
```

Test: `backend/tests/test_museum_router.py` (14 test).

### 9.1. Lần đo 1 với qwen3:4b thật (22/12/2026, laptop RTX 3050 4 GB)

| Bộ câu | Chỉ dùng luật | qwen3:4b, prompt lần 1 |
|---|---|---|
| Bộ phát triển (35 câu) | 29% | 74% |
| Bộ giữ kín 1 (30 câu) | 37% | 80% |
| Câu lịch sử bị trả lời nhầm bằng danh mục | 0 | 1 (D33 "Loa ngày xưa đặt ở đâu") |
| Thời gian bước hiểu câu hỏi | — | trung vị 1,5–2,2 s, chậm nhất 6 s |

**Sửa lần 2, chỉ dựa trên câu sai của bộ phát triển:**

- Thêm trường `subject` ("khách đang tìm gì") đứng đầu JSON. Nếu trống mà model vẫn chọn mục, code chuyển câu thành tổng quan, hoặc lộ trình khi câu có nhắc thời gian. Lỗi gốc: D01, D02, D07, D30.
- Đưa vào prompt 5 gợi ý từ bộ so khớp bằng code. Bộ so khớp giờ đọc cả các đoạn sau của mục, nhưng tính nhẹ hơn. Lỗi gốc: D24, D26.
- Định nghĩa câu liệt kê rõ hơn: "có mấy phần", "gồm những gì". Lỗi gốc: D08.
- Câu có "ngày xưa / hồi đó" mà model trả "tìm hiện vật" thì đưa về luồng lịch sử. Lỗi gốc: D33.

Bộ giữ kín 1 đã bị xem kết quả nên không còn sạch. **Bộ giữ kín 2** (`museum_router_heldout2.json`) được soạn sau lần đo 1 và trước lần sửa 2.

Kiểm tra khung code với LLM giả lập trả đúng ý: bộ giữ kín 2 chỉ đạt 25/30. Năm câu sai không tới được LLM vì bước lọc trước khi gọi:
- 4 câu không khớp dấu hiệu điều hướng nào;
- 1 câu có năm "1967" trong tên câu chuyện.

Đây là giới hạn đã biết. Lọc rộng hơn thì độ phủ tăng nhưng câu lịch sử phải gọi thêm LLM nhiều hơn: mỗi lần khoảng 1,5–2 giây trên laptop.
