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
