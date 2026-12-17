# 3 prompt cho Claude Code, chạy theo thứ tự

Mẹo tiết kiệm token:
- Mỗi prompt chạy trong **một phiên mới**, hoặc gõ `/clear` trước khi dán. Các phiên nối với nhau qua file `RAG_WORKLOG.md`, nên không cần giữ lịch sử chat.
- Chạy ở thư mục gốc repo, trên máy đã có `.venv`, Ollama và model.
- Mỗi prompt đã giới hạn sẵn những file được đọc và những test được chạy. Đừng thêm "đọc toàn bộ repo".

---

## Prompt 1: đo mốc + kiểm tra đầu ra + cổng từ chối

```text
Repo: app thuyết minh bảo tàng, chatbot RAG offline (Qwen2.5 3B qua Ollama). Code RAG ở museum-guide/backend/app/services/.
Tiết kiệm token: chỉ đọc file được nêu; đọc hàm cần sửa thay vì cả file; không đọc báo cáo .md dài;
chỉ chạy lại test bị fail; trả lời ngắn.

Đọc: rag_service.py (evidence_ok, validate_llm_output, LOCAL_SYSTEM_PROMPT, _LIVE_TIME/_LIVE_DETAIL),
tests/test_rag_pipeline.py, scripts/run_bridge_rag_eval.py (chỉ phần tham số và output).

Bước 0. Chạy run_bridge_rag_eval.py một lần, lưu ra museum-guide/data/runtime/eval/baseline.jsonl.
Tạo RAG_WORKLOG.md ở gốc repo, ghi một bảng ngắn: điểm, từ chối đúng/nhầm, độ trễ p50, danh sách mã câu sai.

Bước 1. Sửa validate_llm_output:
a) Câu trả lời chứa văn bản mẫu của prompt (vd "text with [S#] citations") → coi là llm_invalid_response.
   Thay ví dụ placeholder trong LOCAL_SYSTEM_PROMPT bằng 1 ví dụ thật, ngắn.
b) Mọi con số (số thập phân với , hoặc ., ngày d/m/yyyy, số kèm m, m², km, tấn, kg, W, %) phải có trong
   đoạn [S#] được trích cùng đoạn văn. Chuẩn hoá 183,65=183.65, m=mét. Thiếu → warning ungrounded_numbers,
   xử lý như ungrounded_years.
c) Câu trả lời sai ngôn ngữ yêu cầu → hạ confidence xuống low và thêm warning.

Bước 2. Cổng từ chối:
a) Câu hỏi dữ liệu thời gian thực (số khách, lượt khách, giá vé, giờ mở cửa, thời tiết; en/zh tương ứng)
   luôn bị chặn, kể cả khi không có từ chỉ thời gian.
b) Không nới evidence_ok nếu chưa có số đo. Chỉ ghi vào worklog các câu bị chặn nhầm (vd BR-14) để xử lý ở prompt 3.

Thêm test hồi quy cho BR-13, BR-14 (số bịa) và BR-30 (văn bản mẫu, câu số khách), dùng output LLM giả lập.
Chạy pytest tests/test_rag_pipeline.py, rồi chạy eval lần 2 vào after_p1.jsonl.
Cập nhật bảng trong RAG_WORKLOG.md (trước/sau), commit, rồi dừng.
```

---

## Prompt 2: nhập 3 nguồn tài liệu ưu tiên

```text
Đọc RAG_WORKLOG.md và KNOWLEDGE_IMPORT_GUIDE.md (chỉ mục 2 và 3). Không đọc file khác nếu không cần.

Nhập 3 nguồn vào kho đang cấu hình bằng CLI `python -m app.knowledge_import` (chạy trong museum-guide/backend):
1. Tài liệu tuyên truyền 70 năm truyền thống Vĩnh Linh, Ban Tuyên giáo Huyện uỷ Vĩnh Linh, 07/02/2024 (PDF):
   https://vinhlinh.quangtri.gov.vn/documents/39955/0/T%C3%A0i+li%E1%BB%87u+tuy%C3%AAn+truy%E1%BB%81n+k%E1%BB%B7+ni%E1%BB%87m+70+n%C4%83m+truy%E1%BB%81n+th%E1%BB%91ng+V%C4%A9nh+Linh.pdf/1f83627d-4762-c864-3a49-cbda14862b47?t=1707985170660
2. Nguyễn Chí Hiếu, "Vai trò của hậu phương Vĩnh Linh… 1965–1975", Tạp chí Khoa học ĐH Huế 133(6D), 2024:
   https://jos.hueuni.edu.vn/index.php/hujos-ssh/article/download/7356/2064/33587
3. Google Arts & Culture, "Hien Luong Bridge: The Connection of Love" (tiếng Anh):
   https://artsandculture.google.com/story/hien-luong-bridge-the-connection-of-love/ywLS1KkQXWeQLQ

Quy tắc:
- Nguồn 1 và 2: tải PDF về museum-guide/research_sources/shared/originals/. Chỉ nhập các mục nói về
  giới tuyến, cầu, sông, cột cờ, Vĩnh Linh 1954–1975.
- Nguồn 3 có bản quyền: chỉ nhập bản tóm tắt dữ kiện do bạn viết, kèm URL, không chép nguyên văn.
- Chạy `check` trước, rồi `import --apply`. Để trạng thái pending. KHÔNG tự `review --status approved`,
  mà in ra các chunk để người dùng duyệt.
- Viết ghi chú đối chiếu (CURATOR_NOTE) cho các điểm vênh, nêu cả hai số kèm nguồn, không chọn bên nào:
  cột cờ 38,6 m năm 1962 (kho ghi cờ 134 m², nguồn 1 ghi 108 m²);
  cột cờ hiện nay 28 m (nguồn 3) khác cột 1962;
  cầu phục dựng 182,97 m (nguồn 3) và 183,65 m (Cục Di sản).
Ghi vào RAG_WORKLOG.md: source_id, số chunk, lệnh duyệt và reindex người dùng cần chạy. Dừng.
```

> Sau prompt 2, bạn tự đọc và duyệt các chunk, rồi chạy `kb review … --status approved --apply` và `kb reindex --apply` như worklog ghi.

---

## Prompt 3: truy xuất, sinh câu trả lời, đa ngôn ngữ

```text
Đọc RAG_WORKLOG.md trước. Code: museum-guide/backend/app/services/{rag_service,retrieval_service,
context_builder,answer_profiles,llm_service}.py. Chỉ đọc hàm cần sửa. Chỉ chạy lại test bị fail.

Mỗi mục dưới đây là một commit. Sau mỗi mục chạy eval và ghi 1 dòng vào bảng worklog. Mục nào làm giảm
điểm hoặc làm p50 tăng hơn 3 s thì hoàn tác và ghi lý do.
1. Context: local_profile giữ 4–5 đoạn thay vì 3; luôn giữ đoạn hạng 1; cắt theo câu chứa từ khoá câu hỏi
   thay vì cắt 900 ký tự đầu; đoạn tốt nhất đặt đầu context. Kiểm tra BR-12.
2. evidence_ok: thêm điểm dense hoặc rerank. Chọn ngưỡng bằng grid search trên tests/evaluation/*.json,
   ngưỡng để trong config.py. Kiểm tra BR-14 qua cổng, BR-30 vẫn bị chặn.
3. Bật thử reranker bge-reranker-v2-m3 (đã có adapter), chỉ rerank top 12. Giữ nếu chất lượng tăng
   và p95 thêm dưới 1,5 s.
4. llm_service: truyền JSON Schema vào "format" của Ollama thay cho "json"; used_sources là enum các nhãn
   có trong context; đặt temperature=0 cho chế độ local.
5. Câu hỏi số liệu ("simple"): bắt model trích nguyên văn kèm [S#] trước; backend kiểm tra câu trích có thật
   trong đoạn; không có câu trích hợp lệ thì từ chối.
6. Câu hỏi en/zh: thêm truy vấn tiếng Việt (glossary trước, LLM dịch ngắn nếu thiếu), hợp nhất bằng RRF.
7. Cache: khoá cache gồm cả zone_id/topic_id/item_id, để chat trong trang khu cũng dùng được cache.
Cuối cùng, so sánh qwen2.5:3b và qwen2.5:7b trên 30 câu Cầu (điểm, RAM, p50) và ghi đề xuất vào worklog.
```
