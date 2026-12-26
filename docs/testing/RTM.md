# Ma trận Truy vết Yêu cầu (RTM — Requirements Traceability Matrix)

Ma trận ánh xạ 1–1 từ đặc tả yêu cầu trong [DAC_TA_YEU_CAU.md](../../DAC_TA_YEU_CAU.md) sang 4 tầng kiểm thử của V-Model (`Unit`, `Integration`, `System`, `UAT`).

## 1. Yêu cầu chức năng (FR-01 đến FR-15)

| Mã FR | Tóm tắt yêu cầu | Unit Testing | Integration Testing | System Testing | Acceptance (UAT) |
|---|---|---|---|---|---|
| **FR-01** | Bản đồ 6 địa điểm, lọc lộ trình, điều hướng hash, màn chào & video intro | `entry.test.tsx`, `intro.test.tsx`, `zone-layout.test.tsx`, `mg.test.ts` | `app.test.tsx` | `test_journeys.py` | `AC-05` |
| **FR-02** | Nội dung địa điểm (câu chuyện, dòng thời gian, ảnh, nguồn tham khảo) | `zone-layout.test.tsx`, `test_storytelling.py`, `test_historical_context.py` | `test_api.py`, `test_retrieval_and_data.py`, `app.test.tsx` | `test_journeys.py` | `AC-05` |
| **FR-03** | Nhà trưng bày (Tổng quan + 4 gian + 27 mục, điều hướng bàn phím & đường dẫn riêng) | `zone-layout.test.tsx`, `design.test.ts` | `test_api.py`, `app.test.tsx` | `test_journeys.py` | `AC-05`, `AC-13` |
| **FR-04** | Xem ảnh tư liệu (phóng to, chuyển ảnh, chú thích, phân biệt ảnh tư liệu/hiện nay) | `test_image_dossier.py` | `test_api.py`, `app.test.tsx` | `test_journeys.py` | `AC-05` |
| **FR-05** | Thuyết minh bằng giọng đọc (phát/dừng/tua, đơn luồng, chọn giọng theo nhân vật, fallback) | `speechText.test.ts`, `test_speech_text.py`, `test_tts.py`, `test_tinyvoca.py` | `test_precompute_audio.py`, `test_api.py`, `app.test.tsx` | `test_local_latency.py` | `AC-06` |
| **FR-06** | Đặt câu hỏi cho trợ lý AI (chữ, micro, câu gợi ý, ngữ cảnh khu/gian/hiện vật, hỏi nối tiếp) | `test_query_plan.py`, `test_visit_context.py`, `test_prompts.py` | `test_chat_stream.py`, `test_rag_pipeline.py`, `app.test.tsx` | `test_local_latency.py` | `AC-07` |
| **FR-07** | Trả lời có nguồn (RAG, streaming, từ chối khi thiếu căn cứ, hậu kiểm số liệu, fallback khi LLM lỗi) | `test_guide_response.py`, `test_answer_plain_text.py`, `test_llm_service.py`, `test_gemini_failover.py`, `test_speed_429.py` | `test_rag_pipeline.py`, `test_agent_rag.py`, `test_chat_stream.py`, `test_supplement.py` | `test_local_latency.py` | `AC-07`, `AC-08` + bộ `tests/evaluation/` |
| **FR-08** | Đa ngôn ngữ (VI / EN / ZH cho giao diện, nội dung, giọng đọc và trợ lý) | `test_tts.py`, `test_prompts.py`, `intro.test.tsx` | `test_rag_pipeline.py`, `app.test.tsx` | `test_journeys.py` | `AC-06` |
| **FR-09** | Tài khoản (đăng ký, đăng nhập, phiên 12h, hồ sơ, đổi tên & đổi mật khẩu) | `portal.test.tsx`, `workspace.test.tsx` | `test_operations_sql.py` | `test_visitor_operations.py` | `AC-02` |
| **FR-10** | Đặt vé & thanh toán QR qua VNPAY Sandbox hoặc mô phỏng, hủy đơn chờ, sinh QR soát vé riêng biệt | `camera.test.tsx`, `portal.test.tsx`, `vnpay.test.tsx` | `test_operations_sql.py`, `test_vnpay.py` | `test_visitor_operations.py` | `AC-02` |
| **FR-11** | Kiểm soát lượt tham quan (yêu cầu đăng nhập + lượt hợp lệ, tính giờ từ lúc vào, chặn API 403) | `portal.test.tsx` | `test_operations_sql.py`, `test_api.py` | `test_timed_visits.py`, `test_visitor_operations.py` | `AC-02`, `AC-03` |
| **FR-12** | Theo dõi lượt (đếm ngược, tự dùng lượt kế tiếp, hết giờ về trang vé, đếm số khu đã mở) | `workspace.test.tsx` | `test_operations_sql.py` | `test_timed_visits.py`, `test_journeys.py` | `AC-04` |
| **FR-13** | Quản trị vận hành (tổng quan, quản lý tài khoản, lọc/hủy đơn, kết thúc lượt, soát vé QR) | `workspace.test.tsx`, `camera.test.tsx` | `test_admin_roles.py`, `test_operations_sql.py` | `test_visitor_operations.py` | `AC-09`, `AC-10` |
| **FR-14** | Cấu hình giá vé/thời lượng & nhật ký quản trị (`admin_audit`) | `workspace.test.tsx` | `test_admin_roles.py`, `test_operations_sql.py` | `test_visitor_operations.py` | `AC-10`, `AC-11` |
| **FR-15** | Phản hồi trợ lý, biên tập nội dung bổ sung có xác minh tư liệu, in mã QR hiện trường | `test_place_qr.py`, `workspace.test.tsx` | `test_chat_feedback.py`, `test_knowledge_import.py`, `test_supplement.py` | `test_visitor_operations.py` | `AC-12` |

---

## 2. Yêu cầu phi chức năng (NFR-01 đến NFR-09)

| Mã NFR | Nhóm | Kiểm thử tự động (Unit / Integration / System) | Nghiệm thu (UAT / Báo cáo đo) |
|---|---|---|---|
| **NFR-01** | Tin cậy nội dung | `test_guide_response.py`, `test_rag_pipeline.py`, `test_supplement.py` | `AC-07`, `AC-12`, bộ `rag_q200_dataset.json` (Recall@5 = 0,865) |
| **NFR-02** | Bảo mật tài khoản | `test_operations_sql.py`, `test_visitor_operations.py` | Kiểm tra băm scrypt, HttpOnly cookie, rate limit 429 |
| **NFR-03** | Phân quyền | `test_admin_roles.py`, `test_visitor_operations.py` | `AC-10` (6/6 API quản trị trả 403 với tài khoản khách) |
| **NFR-04** | Nhất quán dữ liệu | `test_operations_sql.py` (trừ lượt nguyên tử), `test_timed_visits.py` | `AC-02`, `AC-04`, `AC-09` |
| **NFR-05** | Chịu lỗi & Failover | `test_gemini_failover.py`, `test_speed_429.py`, `test_tts.py`, `test_rag_pipeline.py` | `AC-06`, `AC-08` |
| **NFR-06** | Tương thích đa màn hình | `design.test.ts`, `pwa.test.ts`, `zone-layout.test.tsx` | `AC-13` (0 lỗi cuộn ngang trên 4 độ phân giải) |
| **NFR-07** | Dễ tiếp cận (A11y) | `entry.test.tsx`, `zone-layout.test.tsx`, `intro.test.tsx` | `AC-13` (điều hướng bằng bàn phím, nhãn nút đầy đủ) |
| **NFR-08** | Hiệu năng (≤ 3 s) | `test_local_latency.py` | Báo cáo đo hiệu năng mục 11.4 (API < 12 ms, RAG ~16 ms, TTS ~455 ms) |
| **NFR-09** | Triển khai & CI/CD | `compose.yml` & `compose.prod.yml` validation trong `ci.yml` | `AC-01` (Docker Compose smoke test) & Go-Live trên VPS HTTPS |
