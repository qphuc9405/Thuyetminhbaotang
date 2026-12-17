# Báo cáo hoàn thiện dự án Thuyetminhbaotang

**Phạm vi bàn giao** · Bản chạy offline trên Ubuntu với năm khu tham quan, tài khoản Visitor/Admin, biên tập nội dung và vé thanh toán mô phỏng.

Căn cứ là workspace local, gồm các thay đổi RAG chưa commit, SQLite đang cấu hình, README, đặc tả, tài liệu bàn giao, dữ liệu biên soạn và kết quả chạy. Đặc tả local được tái dựng từ sản phẩm. Vì chưa tìm thấy văn bản đề bài có danh sách Epic và User Story chính thức, bảng dưới đây ánh xạ đúng bảy nhóm và 15 hành vi theo yêu cầu lần này. [Đặc tả local](../../dac-ta-thiet-ke/DAC_TA_YEU_CAU.md) · [Báo cáo RAG của đợt trước](../rag-chatbot/FIVE_ZONES_RAG_REPORT.md)

## 7 Epic và 15 User Story

| Epic | User Story | Trước | Sau và bằng chứng |
|---|---|---|---|
| E1 · Kho tri thức | US01 · Khách đọc tư liệu của năm khu | 745 đoạn gắn ngữ cảnh hoặc truy xuất dùng chung | Năm API khu chạy được. Thêm một đoạn xác minh về sự kiện xây cột cờ năm 1962 vào nguồn đã có |
| | US02 · Khách truy nguyên tài liệu và trang | Có ID nguồn, mục, trang PDF và trang in | Giữ ID nguồn và ID đoạn cũ, đồng bộ Chroma. Đoạn bổ sung trỏ về bài gốc Báo Quân đội nhân dân |
| | US03 · Khách xem các chủ đề và hiện vật số | Bốn chủ đề, 19 mục. Chín mục có nhãn cần bổ sung hồ sơ | Luồng hiện vật có ảnh và nguồn được kiểm tra. Giữ nhãn chờ xác nhận cho chín mục, Admin có thể xuất bản trích đoạn hiện vật đã duyệt |
| E2 · Chatbot RAG | US04 · Khách hỏi theo khu và đổi chủ đề hoặc khu | Truy xuất hybrid theo phạm vi, có kiểm thử trước | Chạy lại 80 câu qua FastAPI, Chroma và Ollama, 16 câu mỗi khu |
| | US05 · Khách nhận câu trả lời trực tiếp kèm nguồn | Một số câu dùng năm của bản thiết kế hoặc năm mô tả chiều cao | Tách mốc xây và mốc phá hủy của cầu mẫu. Câu hỏi chiều cao 38,6 m dùng đoạn xác minh hành động xây cột cờ |
| | US06 · Khách được báo thiếu bằng chứng | Đã có cổng bằng chứng | Kiểm tra lại các câu về dữ liệu tức thời, mã hiện vật và danh tính chưa xác minh |
| E3 · Thuyết minh | US07 · Khách chọn khu và nghe lời đọc tự động | Có phát tự động. Khi chuyển giữa hai khu dùng chung component, có thể phát lại văn bản cũ trong lúc tải | Tách vòng đời màn hình theo khu. Chrome ghi nhận yêu cầu tạo giọng của đúng năm khu và không lặp văn bản khu trước |
| | US08 · Khách dùng tiếng Việt, Anh và Trung khi offline | Piper và fallback trình duyệt đã có | WAV thật ở ba ngôn ngữ qua proxy Vite. Kiểm thử chuyển ngôn ngữ và cơ chế fallback hiện có |
| E4 · Tài khoản | US09 · Khách đăng ký, đăng nhập và đăng xuất | Chưa có | Chrome đăng ký, đăng xuất, đăng nhập lại và thấy đơn cũ. API kiểm tra hạn phiên và mật khẩu sai |
| | US10 · Admin có quyền quản trị, Visitor chỉ thao tác tài khoản và vé của mình | Chưa có | API kiểm quyền qua phiên ở server, từ chối Visitor vào Admin và chặn tài khoản khác truy cập vé. CLI tạo Admin đã sẵn sàng |
| E5 · Quản trị | US11 · Admin tạo, đọc, sửa, xóa lịch sử, nguồn, hiện vật và thông tin khu | Nhập và duyệt tư liệu bằng CLI | CRUD mục bổ sung qua web cho bốn loại. Chrome xuất bản, đọc ở khu, sửa và xóa. API kiểm tra liên kết bằng chứng trước khi công khai lịch sử và hiện vật |
| | US12 · Admin xem thống kê | Chưa có | Hiển thị số tài khoản khách, đơn vé, lượt vào cửa, tổng tiền mô phỏng và số mục đã xuất bản |
| E6 · Vé demo | US13 · Visitor đặt ngày, chọn số người và thanh toán demo | Chưa có | Chrome tạo vé nhóm, mô phỏng trả tiền, tải PNG và xem lại đơn. API kiểm tra ngày, số người và hủy đơn chờ |
| | US14 · Admin xác thực và ghi nhận QR một lần | Chưa có | Chrome mở ảnh QR thật và ghi nhận vào cửa. Hai yêu cầu xác nhận đồng thời cho kết quả một thành công, một từ chối |
| E7 · Frontend | US15 · Khách tham quan trên bản đồ và mở các công cụ phù hợp với màn hình | Bản đồ, ảnh phối cảnh, năm khu và trợ lý đã có | Giữ nguyên cảnh, thêm một mục mở hộp thoại Vé và tài khoản. Kiểm tra Chrome ở 360 và 390 px, điều hướng và hai ngôn ngữ bổ sung |

## Skills và công cụ

| Công cụ | Quyết định |
|---|---|
| `skill-installer` | Dùng skill hệ thống sẵn có để đọc danh mục curated chính thức và lấy gói bảo mật vào thư mục tạm |
| `security-best-practices` | Tải gói chính thức OpenAI tại commit `49f948faa9258a0c61caceaf225e179651397431` vào thư mục tạm. Kiểm tra manifest, tài liệu FastAPI/React và tệp đi kèm trước khi chép vào thư mục skills. Không chạy mã của gói |
| FastAPI, SQLAlchemy, SQLite, Pytest | Dùng môi trường Python hiện có. Tận dụng SQLite runtime và dùng bản sao riêng cho demo/test |
| React, TypeScript, Vite, Vitest, Chrome CDP | Dùng dependency đã có trong lockfile và Chrome cục bộ. Không thêm CLI Playwright khi đã xác minh được thao tác trình duyệt bằng công cụ sẵn có |
| Ollama Qwen, E5/Chroma, Piper | Giữ model và pipeline local hiện hành. Đồng bộ đúng một đoạn vào chỉ mục ứng viên |
| PyMuPDF, Poppler và Tesseract | Kiểm tra công cụ PDF/OCR và tái sử dụng dữ liệu OCR đã đối chiếu. Đợt này chỉ bổ sung bằng chứng từ bài HTML, nên không cần OCR lại |
| OpenCV và Pillow | Dùng để tạo PNG QR và đọc ảnh đã giới hạn kích thước. Không thêm thư viện QR hoặc dịch vụ ảnh |

Việc chuẩn bị không cần quyền quản trị, API key hay tài khoản dịch vụ ngoài. Danh mục chính thức không có skill chuyên biệt cần cài thêm cho RAG và SQLite ở phạm vi triển khai này. [Danh mục kỹ năng chính thức](https://github.com/openai/skills/tree/main/skills/.curated) · [Gói bảo mật đã kiểm tra](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/security-best-practices)

## Thay đổi đã triển khai

- **Kho và RAG.** Bổ sung câu đã đối chiếu về việc đưa vật liệu từ Hà Nội vào xây cột cờ cao 38,6 m năm 1962. Tái sử dụng nguồn và giữ nguyên đoạn mô tả các mốc trước đây. Câu hỏi về mẫu cầu chọn cùng chứng cứ về năm xây 1952 và năm phá hủy 1967. [Mục nguồn nhập](../../../museum-guide/knowledge_base/tai_lieu_5_khu_vuc/verified/five_zones_additions.json) · [Pipeline](../../../museum-guide/backend/app/services/rag_service.py) · [Bài của Ngô Minh](https://www.qdnd.vn/ho-so-su-kien/dai-tuong-vo-nguyen-giap/doi-bo-hien-luong-chuyen-xua-con-nho-260570)
- **Tài khoản.** Bảng tài khoản và phiên trong SQLite runtime, mật khẩu băm scrypt với salt, cookie HttpOnly và SameSite, phiên có thời hạn và thu hồi khi đăng xuất. Tạo Admin từ terminal và kiểm quyền phía server. [API tài khoản](../../../museum-guide/backend/app/api/accounts.py) · [Lệnh tạo Admin](../../../museum-guide/backend/app/account_admin.py)
- **Vé và QR.** Giá được tính ở server, thanh toán mô phỏng, đặt trong 90 ngày, nhập mã hoặc quét ảnh và kiểm tra đúng ngày. Cập nhật trạng thái có điều kiện để tránh ghi nhận hai lần. [API vé](../../../museum-guide/backend/app/api/tickets.py)
- **Quản trị.** CRUD mục bổ sung theo năm khu, bản nháp và xuất bản, kiểm tra đoạn đã duyệt cho nội dung lịch sử và hiện vật. Bản ghi nguồn bổ sung hiển thị dưới dạng liên kết tham khảo. Bảng thống kê tổng hợp từ dữ liệu local. [API biên tập](../../../museum-guide/backend/app/api/editorial.py) · [Bảng runtime](../../../museum-guide/backend/app/database/visitor_models.py)
- **Frontend.** Thêm hộp thoại Vé và tài khoản dùng chung thiết kế đã có, màn hình Admin và mục bổ sung bên trong cảnh tham quan. Cụm điều khiển bản đồ và tài sản phối cảnh được giữ. Sửa việc đổi khu dùng chung màn hình để giọng đọc và trạng thái tải thuộc khu hiện tại. [Ứng dụng chính](../../../frontend/src/App.tsx) · [Vé và tài khoản](../../../frontend/src/VisitPortal.tsx) · [Admin](../../../frontend/src/AdminPanel.tsx)

## Bằng chứng chạy và kiểm thử

| Khu | Câu đạt | Trích dẫn đúng | Từ chối đúng | Recall@5 | Hit@5 | MRR | Trung vị HTTP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cầu Hiền Lương – sông Bến Hải | 16/16 | 15/15 | 1/1 | 100% | 100% | 0,883 | 718 ms |
| Kỳ đài Hiền Lương | 16/16 | 15/15 | 1/1 | 100% | 100% | 0,911 | 486 ms |
| Nhà trưng bày | 16/16 | 15/15 | 1/1 | 100% | 100% | 0,880 | 721 ms |
| Tượng đài Khát vọng thống nhất | 16/16 | 15/15 | 1/1 | 100% | 100% | 0,922 | 662 ms |
| Nhà Liên hợp | 16/16 | 14/14 | 2/2 | 100% | 100% | 0,798 | 666 ms |
| **Tổng** | **80/80** | **74/74** | **6/6** | **100%** | **100%** | **0,880** | **644 ms** |

Tập 80 câu chạy lần lượt theo năm khu qua FastAPI TestClient với SQLite, Chroma/E5 và Ollama `qwen2.5:3b` thực. Mỗi bản ghi có câu hỏi, câu trả lời, đoạn truy xuất và thứ hạng, nguồn, thời gian và kết quả. Đã đọc đối chiếu cả 80 lời đáp với câu hỏi. Trong tập này, câu trả lời có căn cứ đúng khu xuất hiện trong hai câu đầu, các câu thiếu chứng cứ đều từ chối và các lượt đổi khu hoặc so sánh dùng đúng đối tượng. Một số câu như Kỳ đài 09 và Nhà trưng bày 05 vẫn kèm câu thứ hai thừa. Kiểm 88 lượt trích dẫn theo ID nguồn, ID đoạn, trang/mục và URL trong SQLite. Cả 105 câu trích đều khớp văn bản nguồn trong kho và không có nhãn bịa đặt. Ngưỡng 90% đạt trên bộ câu tiếng Việt đã chạy. [Tổng hợp](../../../museum-guide/data/imports/project-completion/rag-final/summary.json) · [Đối chiếu trích dẫn](../../../museum-guide/data/imports/project-completion/citations-audit.json) · [Cầu](../../../museum-guide/data/imports/project-completion/rag-final/bridge.jsonl) · [Kỳ đài](../../../museum-guide/data/imports/project-completion/rag-final/flag.jsonl) · [Nhà trưng bày](../../../museum-guide/data/imports/project-completion/rag-final/museum.jsonl) · [Tượng đài](../../../museum-guide/data/imports/project-completion/rag-final/monument.jsonl) · [Nhà Liên hợp](../../../museum-guide/data/imports/project-completion/rag-final/union.jsonl)

Đợt RAG trước đạt 80/80 theo chấm tự động và 78/80 khi đọc kỹ loại sự kiện. Hai ca đó đã sửa. Cầu 04 nay dẫn trực tiếp câu ghi năm xây cầu mẫu 1952 và câu ghi cầu bị phá hủy năm 1967. Kỳ đài 08 dẫn đoạn mới ghi hành động xây cột cao 38,6 m năm 1962. Khi vừa nhập đoạn mới, Kỳ đài 06 chọn nhầm câu về 1962 dù tư liệu năm 1954 đứng hạng đầu. Bước chọn câu nay đối chiếu đúng năm, vật liệu và nguồn khi khách nêu rõ. Lượt cuối trích câu về cột phi lao cao 12 m năm 1954. Recall@5 và Hit@5 giữ 100%, MRR giảm từ 0,884 xuống 0,880. Mục bằng chứng chấm Kỳ đài 08 được cập nhật để yêu cầu đúng sự kiện xây dựng. [Báo cáo trước](../rag-chatbot/FIVE_ZONES_RAG_REPORT.md) · [Lượt phát hiện lỗi](../../../museum-guide/data/imports/project-completion/rag-chronology/flag.jsonl) · [Quy tắc chọn câu](../../../museum-guide/backend/app/services/rag_service.py)

SQLite tăng từ 745 lên 746 đoạn, Chroma thêm đúng một vector. 53 mã nguồn, 66 ảnh và các dòng đoạn, trang, sự kiện, quan hệ gốc giữ nguyên. Một hồ sơ nhập cập nhật dấu vết để ghi thêm đoạn mới. `quick_check` đạt và `foreign_key_check` không trả lỗi. [Kiểm kê SQLite](../../../museum-guide/data/imports/project-completion/archive-audit.json) · [Đồng bộ Chroma](../../../museum-guide/data/imports/project-completion/knowledge-update.log)

- **Bộ kiểm thử và build.** 147 kiểm thử FastAPI, 17 kiểm thử React và 10 kiểm thử backend cũ đều đạt. TypeScript và Vite build thành công. API kiểm thử phân quyền, hết hạn phiên, đơn riêng của khách, bốn loại mục quản trị, PNG QR và hai lượt ghi nhận đồng thời. [FastAPI](../../../museum-guide/data/imports/project-completion/final-backend.log) · [React](../../../museum-guide/data/imports/project-completion/final-tests.log) · [Backend cũ](../../../museum-guide/data/imports/project-completion/legacy-tests.log) · [Build](../../../museum-guide/data/imports/project-completion/final-build.log)
- **Demo Chrome.** 16 bước đã đạt trên FastAPI và Vite với SQLite demo riêng. Đăng ký, đăng nhập lại, đặt vé hai người, thanh toán demo, tải QR, quét ảnh, vào cửa và từ chối lần quét lại. Admin xuất bản, kiểm tra mục xuất hiện ở Cầu, sửa và xóa. Bản đồ và hộp thoại vừa màn hình 390 px. Giao diện tiếng Anh và tiếng Trung đã chạy. [Nhật ký demo](../../../museum-guide/data/imports/project-completion/browser-demo.json)
- **Thuyết minh offline.** Chrome cỡ 360 px gửi yêu cầu tự động riêng cho đúng năm khu. Piper trả WAV 22.050 Hz thật qua Vite với tiếng Việt, Anh, Trung, lần lượt khoảng 2,93 s, 3,22 s và 3,65 s. Khi mô phỏng lỗi HTTP 503 trong Chrome không có giọng Việt cục bộ, giao diện hiện nút thử lại. Khôi phục kết nối và bấm thử lại lấy được giọng Piper. [Năm khu](../../../museum-guide/data/imports/project-completion/automatic-narration.json) · [Ba WAV](../../../museum-guide/data/imports/project-completion/offline-tts.json) · [Lỗi và thử lại](../../../museum-guide/data/imports/project-completion/browser-tts-fallback.json)
- **Cấu hình vận hành.** `./run.sh` đã khởi động lại trên cổng chuẩn. Qua proxy Vite, năm API khu đều trả HTTP 200, trạng thái báo 746 đoạn với Chroma sẵn sàng và hai câu Kỳ đài dẫn đúng đoạn 1954 và 1962. Phiên ẩn danh bị từ chối, SQLite runtime qua kiểm tra toàn vẹn và giữ các dòng cũ. [Kiểm tra cấu hình chính](../../../museum-guide/data/imports/project-completion/runtime-smoke.json)

## Hạn chế và phạm vi nghiệm thu

- Báo cáo xác nhận **ứng dụng demo offline trên máy local**. Phiên chạy dài dưới tải cao, TLS, sao lưu vận hành định kỳ và cấu hình reverse proxy production cần một đợt nghiệm thu riêng. Chế độ cookie bảo mật qua HTTPS có tùy chọn `ACCOUNT_SECURE_COOKIES`.
- Thiếu hồ sơ xác nhận cho chín mục trưng bày đã được đánh dấu trong dữ liệu. Các điểm chưa thống nhất về vị trí hiện trạng Nhà trưng bày, kích thước đo thực tế và một số mốc phục dựng vẫn cần tài liệu từ cơ quan quản lý. [Hồ sơ đối chiếu trước](../rag-chatbot/FIVE_ZONES_RAG_REPORT.md)
- Quản trị web đóng vai trò biên tập nội dung bổ sung cho năm cảnh. Phê duyệt tài liệu mới, sửa dữ liệu danh mục gốc và xây chỉ mục vẫn dùng quy trình duyệt kho đã có. Thêm cảnh bản đồ mới cần thiết kế tài sản riêng. [Hướng dẫn nhập kho](../../huong-dan/KNOWLEDGE_IMPORT_GUIDE.md)
- Thanh toán sử dụng mô phỏng local. QR hỗ trợ nhập mã và đọc ảnh. Phiên demo không có xác minh email hoặc khôi phục mật khẩu qua nhà cung cấp ngoài. Màn hình quản trị dùng tiếng Việt.
- Trình duyệt có thể chặn phát âm thanh khi mở trực tiếp bằng URL. Nút phát vẫn có thể dùng để bắt đầu sau thao tác của người dùng. Nếu Piper không khả dụng, frontend thử giọng cục bộ do trình duyệt hoặc hệ điều hành cung cấp.

## Chạy toàn bộ hệ thống trên Ubuntu

1. Chuẩn bị Python có `venv`, Node.js/npm và Ollama theo [README](../../../README.md). Nếu các tài nguyên còn thiếu và máy được phép kết nối mạng, chạy `./run.sh setup-online` để chuẩn bị dependency và model.
2. Giữ cấu hình SQLite/Chroma của kho đã triển khai. Workspace này dùng các bản sao trong `museum-guide/data/imports/project-completion/knowledge/`. SQLite runtime dùng chung cho hội thoại, tài khoản, vé và mục biên tập. Bản sao trước đợt làm việc ở [thư mục bằng chứng](../../../museum-guide/data/imports/project-completion/).
3. Chạy kiểm tra và khởi động từ gốc dự án.

   ```bash
   ./run.sh check
   ./run.sh
   ```

   Mở `http://127.0.0.1:5173`. Vite chuyển `/mg/*` tới FastAPI cổng 8077, còn Ollama chạy trên loopback cổng 11434. Xem trạng thái tại `http://127.0.0.1:5173/mg/api/health`.
4. Khi cần cấp quyền quản trị, dùng email được chọn và nhập mật khẩu trong terminal. Admin kiểm thử được tạo ở runtime demo riêng. Cấu hình chính không có tài khoản mặc định.

   ```bash
   cd museum-guide/backend
   ../../.venv/bin/python -m app.account_admin admin@example.invalid
   ```

5. Đăng nhập ở **Vé và tài khoản**. Khách tạo đơn, chọn **Thanh toán demo** và mở QR. Admin mở **Quản trị**, tải ảnh QR để kiểm tra và xác nhận vào cửa. Có thể chạy lại kiểm thử qua `./run.sh run-tests`. Trình đánh giá RAG ở [eval_five_zones.py](../../../museum-guide/scripts/eval_five_zones.py).

Lịch sử Git được giữ nguyên. Bản sao SQLite trước thay đổi và bộ hiện vật gốc vẫn dùng được độc lập.
