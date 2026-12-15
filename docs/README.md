# Mục lục tài liệu

Tài liệu dự án gom tại đây, chia theo mục đích. Ở gốc repo chỉ còn `README.md`, `README_BAN_GIAO.md` và `CLAUDE.md`. Báo cáo đánh giá do script ghi ra vẫn nằm ở `museum-guide/docs/`. Tài liệu thiết kế, mockup và ảnh tham chiếu nằm ở `tai_lieu_bo_sung/`.

Các báo cáo là bản ghi tại thời điểm viết. Số liệu cũ trong báo cáo không thay cho số đo hiện tại.

## Hướng dẫn (`huong-dan/`)

| File | Nội dung |
|---|---|
| [HANDOFF.md](huong-dan/HANDOFF.md) | Bàn giao dự án: phạm vi, trạng thái, chạy trên Ubuntu, dữ liệu cần chuyển |
| [KNOWLEDGE_IMPORT_GUIDE.md](huong-dan/KNOWLEDGE_IMPORT_GUIDE.md) | Nhập và duyệt tư liệu vào kho bằng CLI |
| [DOCKER.md](huong-dan/DOCKER.md) | Chạy toàn bộ ứng dụng bằng Docker (nginx + FastAPI + MongoDB) |
| [RAG_RUNTIME_GUIDE.txt](huong-dan/RAG_RUNTIME_GUIDE.txt) | Cấu hình và vận hành RAG |
| [HUONG_DAN_CAI_THIEN_CHATBOT.md](huong-dan/HUONG_DAN_CAI_THIEN_CHATBOT.md) | Phân tích ngữ cảnh, tốc độ, lỗi 429 và các prompt A–E |

## Đặc tả và thiết kế (`dac-ta-thiet-ke/`)

| File | Nội dung |
|---|---|
| [DAC_TA_YEU_CAU.md](dac-ta-thiet-ke/DAC_TA_YEU_CAU.md) | Đặc tả yêu cầu hệ thống |
| [MONGODB_ACCOUNT_TICKET_DESIGN.txt](dac-ta-thiet-ke/MONGODB_ACCOUNT_TICKET_DESIGN.txt) | Thiết kế MongoDB cho tài khoản và vé |
| [DE_XUAT_NANG_CAP_ADMIN.md](dac-ta-thiet-ke/DE_XUAT_NANG_CAP_ADMIN.md) | Đề xuất nâng cấp trang quản trị |
| [CODEX_TRIEN_KHAI_OFFLINE_AI_RAG.md](dac-ta-thiet-ke/CODEX_TRIEN_KHAI_OFFLINE_AI_RAG.md) | Yêu cầu triển khai trợ lý AI offline (bản đầu) |

## Lộ trình và nhật ký (`lo-trinh-nhat-ky/`)

| File | Nội dung |
|---|---|
| [LO_TRINH_CAI_THIEN_RAG.md](lo-trinh-nhat-ky/LO_TRINH_CAI_THIEN_RAG.md) | Lộ trình 8 bước cải thiện RAG, kèm prompt từng bước |
| [CHATBOT_WORKLOG.md](lo-trinh-nhat-ky/CHATBOT_WORKLOG.md) | Nhật ký và số đo của lộ trình cải thiện chatbot |
| [RAG_WORKLOG.md](lo-trinh-nhat-ky/RAG_WORKLOG.md) | Nhật ký RAG, lệnh duyệt tư liệu |
| [WORK_SESSION.md](lo-trinh-nhat-ky/WORK_SESSION.md) | Bàn giao một phiên làm việc |

## Báo cáo (`bao-cao/`)

| Nhóm | File |
|---|---|
| RAG và chatbot (`rag-chatbot/`) | [GROQ_RUNTIME_REPORT.txt](bao-cao/rag-chatbot/GROQ_RUNTIME_REPORT.txt) (cấu hình Groq đang dùng, hạn mức Free), [LLM_FIRST_GUIDE_REPORT.txt](bao-cao/rag-chatbot/LLM_FIRST_GUIDE_REPORT.txt), [CLOUD_RUNTIME_REPORT.txt](bao-cao/rag-chatbot/CLOUD_RUNTIME_REPORT.txt), [RAG_RECOVERY_REPORT.txt](bao-cao/rag-chatbot/RAG_RECOVERY_REPORT.txt), [FIVE_ZONES_RAG_REPORT.md](bao-cao/rag-chatbot/FIVE_ZONES_RAG_REPORT.md), [BRIDGE_RAG_TEST_REPORT.md](bao-cao/rag-chatbot/BRIDGE_RAG_TEST_REPORT.md) |
| Dữ liệu (`du-lieu/`) | [DATA_AUDIT_REPORT.md](bao-cao/du-lieu/DATA_AUDIT_REPORT.md), [EXHIBIT_VERIFICATION_REPORT.md](bao-cao/du-lieu/EXHIBIT_VERIFICATION_REPORT.md), [BAO_CAO_BO_SUNG_KNOWLEDGE_BASE.md](bao-cao/du-lieu/BAO_CAO_BO_SUNG_KNOWLEDGE_BASE.md) |
| Vé và tài khoản (`ve-tai-khoan/`) | [WORKSPACE_FIVE_MINUTE_REPORT.txt](bao-cao/ve-tai-khoan/WORKSPACE_FIVE_MINUTE_REPORT.txt) (luồng vé 5 phút hiện hành), [MUSEUM_INTRO_AND_JOURNEYS_REPORT.txt](bao-cao/ve-tai-khoan/MUSEUM_INTRO_AND_JOURNEYS_REPORT.txt), [TICKET_DEMO_FLOW_REPORT.txt](bao-cao/ve-tai-khoan/TICKET_DEMO_FLOW_REPORT.txt), [TICKET_INTEGRATION_REPORT.md](bao-cao/ve-tai-khoan/TICKET_INTEGRATION_REPORT.md) |
| Triển khai (`trien-khai/`) | [GITHUB_BEGINNER_INSTALL_REPORT.txt](bao-cao/trien-khai/GITHUB_BEGINNER_INSTALL_REPORT.txt), [GIONG_DOC_THEO_NHAN_VAT_REPORT.txt](bao-cao/trien-khai/GIONG_DOC_THEO_NHAN_VAT_REPORT.txt) (giọng nam/nữ theo nhân vật, Edge TTS), [PROJECT_COMPLETION_REPORT.md](bao-cao/trien-khai/PROJECT_COMPLETION_REPORT.md) |

## Prompt (`prompt/`)

| File | Nội dung |
|---|---|
| [RAG_NGUON_PROMPT_TOOL.md](prompt/RAG_NGUON_PROMPT_TOOL.md) | Thêm nguồn, system prompt v2, agentic RAG (prompt F–H) |
| [PROMPT_CLAUDE_CODE_FRONTEND.md](prompt/PROMPT_CLAUDE_CODE_FRONTEND.md) | Nhiệm vụ nâng cấp frontend thành trợ lý ảo |

## Frontend (`frontend/`)

| File | Nội dung |
|---|---|
| [NOI_DUNG_TONG_QUAN_5_KHU_VUC.md](frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md) | Nội dung chuẩn năm khu. `frontend/src/i18n.tsx` và `suggestedQuestions.ts` chép nguyên văn từ file này |
| [BAO_CAO_NANG_CAP_FRONTEND.md](frontend/BAO_CAO_NANG_CAP_FRONTEND.md) | Báo cáo nâng cấp frontend, ảnh trước/sau trong `frontend/screenshots-ui/` |
| [BAO_CAO_I18N_TAI_KHOAN_VE.md](frontend/BAO_CAO_I18N_TAI_KHOAN_VE.md) | Đa ngôn ngữ vi/en/zh cho trang đăng nhập, vé, hồ sơ, thanh toán demo và quản trị (10/12/2026) |
