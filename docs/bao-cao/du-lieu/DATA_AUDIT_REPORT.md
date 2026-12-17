# Báo cáo kiểm toán dữ liệu Vĩ tuyến 17

**Ngày kiểm toán** 24/11/2026 · **Nhánh** `feature/offline-ai-rag` · **Mốc Git** `c8940ed` kèm thay đổi tổ chức kho hiện có trong thư mục làm việc.

Kho SQLite chính và dữ liệu JSON khớp nhau. Bản dựng độc lập tái tạo đủ **35 nguồn, 683 đoạn, 65 ảnh, 31 sự kiện và 1.586 quan hệ**. Các phát hiện cần ưu tiên là **5 vị trí thiếu đoạn làm căn cứ trực tiếp**, **7 ảnh bị điều hướng sai chủ đề** và **3 quan hệ ảnh–đoạn bị ghi lặp**. Chủ đề 4 còn có tình trạng trích dẫn cùng trang cho hai mục khác nhau, khiến phạm vi truy xuất rộng hơn nội dung thực sự được chứng minh.

## 1. Phạm vi và phương pháp

- Mở bốn SQLite cục bộ ở chế độ `mode=ro`. So theo khóa và từng trường của tám bảng tri thức với JSON xuất tương ứng, có tính đến các trường nội bộ mà bộ xuất bỏ qua. Kiểm tra các ID nhúng trong dữ liệu tuyến tham quan, câu chuyện, sự kiện và hiện vật.
- Kiểm kê tệp gốc, đường dẫn tương thích, mã nguồn, liên kết Markdown, ảnh, hồ sơ OCR và thành viên ZIP. So SHA-256 cho ảnh và bản gốc. Dò trùng nội dung đoạn sau khi chuẩn hóa Unicode NFC, chữ hoa/thường và khoảng trắng. Các đoạn chồng lấn do chia đoạn và bản dịch song ngữ được giữ trong phạm vi thiết kế hiện tại.
- Tính tập đoạn liên quan và đoạn làm căn cứ trực tiếp cho đủ 54 vị trí bằng `ContextManager`. Gọi hàm chi tiết ảnh trên dữ liệu thật để kiểm tra liên kết chủ đề. Đọc một số đoạn tiêu biểu để đối chiếu nội dung với mục trưng bày. Dùng thư mục tạm cho bản dựng và thử truy xuất hybrid trên bản sao Chroma.
- Đối chiếu hồ sơ lịch sử trong kho local. Trạng thái URL và thông tin lịch sử chưa được xác minh độc lập qua nguồn bên ngoài. Việc rà soát OCR và nội dung ảnh ở cấp ngữ nghĩa dùng các trường hợp có dấu hiệu hoặc có ảnh hưởng rõ. Dữ liệu hội thoại và thuyết minh chỉ được kiểm tra ở cấp bảng và đường dẫn.

## 2. Kiểm kê và tính nhất quán

| Thành phần | Kết quả |
| --- | --- |
| `museum-guide/data/museum.db` | `integrity_check` đạt, 0 lỗi khóa ngoại. Có 35 nguồn, 18 chương, 13 chủ đề sách, 260 bản ghi nửa trang, 683 đoạn, 65 ảnh, 31 sự kiện và 1.586 quan hệ. Tám bảng khớp toàn bộ trường được xuất trong `knowledge_base/`. Kho này chưa có nguồn do CLI nhập. |
| JSON tuyến tham quan | 5 khu, 4 chủ đề Nhà trưng bày, 19 mục trong các chủ đề, 1 gian khánh tiết, 56 hồ sơ trưng bày, 10 mẩu chuyện và 4 phần trong `story.json`. Mã nguồn, ảnh, sự kiện, ghi chú và đoạn được tham chiếu trong các tệp này đều phân giải được. Bộ đánh giá có 76 câu hỏi văn bản và 16 truy vấn ảnh. Các mã nguồn, đoạn và ảnh kỳ vọng đã kiểm tra đều tồn tại. |
| Tệp nguyên bản và ảnh | 1 PDF 130 trang, 3 TXT, 2 ZIP ảnh. Bốn tệp văn bản gốc giữ nguyên byte so với Git trước khi chuyển, cả bốn đường dẫn tương thích hoạt động. Cả 65 tệp ảnh khớp SHA-256 đã đăng ký. 110 dòng TXT có nội dung đều thuộc ít nhất một dải dòng trong đoạn đã lập chỉ mục. |
| SQLite chỉ mục Chroma | `integrity_check` đạt. 683 ID khớp kho chính, mã phiên bản từng bản ghi, mã corpus và mã phiên bản model đều khớp. Phát hiện hai vấn đề bảo trì ở mục A09. Thử truy xuất trên bản sao nạp được E5/Chroma ở chế độ hybrid và trả kết quả cho hai câu hỏi về Genève và loa 500 W. |
| SQLite phụ | `museum-guide/data/runtime/state.db` và `backend/data/knowledge.sqlite3` đều đạt kiểm tra toàn vẹn và khóa ngoại. Kho runtime phục vụ hội thoại và thuyết minh. Kho `backend/` cũ có 16 tài liệu và 16 đoạn với bộ mã khớp `seed.json`, chia thành bốn khu `bridge`, `flag`, `museum`, `monument`. Nguồn của cả 16 mục ghi nội dung minh họa chưa kiểm duyệt. Luồng FastAPI đang dùng kho `museum-guide/`. |

Các số liệu được đối chiếu với [JSON tri thức](../../../museum-guide/knowledge_base/), [mục lục nguồn](../../../museum-guide/research_sources/SOURCES.md), [cấu hình và trạng thái bàn giao](../../lo-trinh-nhat-ky/WORK_SESSION.md) và [bộ câu hỏi đánh giá](../../../museum-guide/tests/evaluation/).

## 3. Phát hiện

| Mã | Mức độ | Phát hiện và tác động |
| --- | --- | --- |
| A01 | Cao | **5 vị trí có 0 đoạn làm căn cứ trực tiếp và 0 đoạn hỗ trợ.** `monument` chỉ trỏ WEB007/WEB008. `museum/topic-2/dia-dao` chỉ trỏ WEB011. `museum/topic-4/hoang-thi-cham` trỏ WEB013/WEB015/WEB016. `museum/topic-4/tai-thiet` trỏ WEB017/WEB019. `museum/topic-4/nhat-ky` chưa có nguồn và được đánh dấu `documented=false`. Các mục hiện vật này không đáp ứng yêu cầu có đoạn căn cứ khi khách hỏi theo kiểu “hiện vật này”. Ảnh tham khảo của Tượng đài và Nhà liên hợp cũng chưa có xuất xứ cụ thể trong hồ sơ. [Dữ liệu khu vực](../../../museum-guide/knowledge_base/zones.json) · [Điều kiện trả lời có căn cứ](../../../museum-guide/backend/app/services/rag_service.py#L215) |
| A02 | Cao | **Hai mục của Chủ đề 4 nhận cùng ba đoạn vì cùng dẫn trang in 193.** `doc-mieu` và `sum-hop` đều nhận `SRC001-0454` đến `SRC001-0456`. `0455` có tư liệu về cầu phao năm 1972 và cầu năm 1974, phù hợp với một phần nội dung. `0454` kể về Mẹ Diệm và bảo vệ cờ. `0456` nói về phục chế cầu, cột cờ và lễ hội. Không đoạn nào trong ba đoạn chứng minh mốc chiếm căn cứ Dốc Miếu. Hai mục này chiếm toàn bộ ba đoạn căn cứ của Chủ đề 4. [Đoạn SQLite xuất JSON](../../../museum-guide/knowledge_base/chunks.json) · [Mục lục Chủ đề 4](../../../museum-guide/research_sources/museum/topic-4/README.md) · [Quy tắc khớp theo trang](../../../museum-guide/backend/app/services/visit_context.py#L38) |
| A03 | Cao | **7 ảnh bị gắn mã điều hướng `police` cho chủ đề khác.** Hàm chi tiết ảnh trả `IMG035` với nhãn Hội nghị Genève nhưng mã `police`. Tương tự, nhãn di tích ngày nay của `IMG040`, `IMG045`–`IMG049` cũng nhận `police`. Màn hình chi tiết ảnh dùng mã trả về để xây đường dẫn chủ đề. [Ánh xạ chi tiết ảnh](../../../museum-guide/backend/app/api/images.py#L75) · [Đường dẫn trên giao diện thư viện](../../../museum-guide/frontend/src/pages/ImageDetail.tsx#L49) |
| A04 | Trung bình | **Ba quan hệ trùng hoàn toàn ngoài khóa dòng.** Các cặp ID `632/711`, `633/712`, `634/713` nối `IMG030` với `SRC001-0256`, `SRC001-0257`, `SRC001-0258` theo cùng loại quan hệ, căn cứ và độ tin cậy thấp. Các bản lặp có mặt trong cả SQLite lẫn JSON. [Quan hệ đã xuất](../../../museum-guide/knowledge_base/relations.json) |
| A05 | Trung bình | **Mã chủ đề đang dùng lẫn hai hệ phân loại.** 80 quan hệ ảnh–chủ đề trỏ tới 9 nhãn ảnh nằm ngoài bảng `topics` gồm `bridge`, `flagpoles`, `loudspeakers`, `banner_diem`, `gate`, `slogan_wall`, `memorial_site`, `demarcation`, `geneva_conf`. Các nhãn có từ điển riêng trong API. Ngoài ra, 6 chương có `chapter.topic_id` là nhãn chuyên biệt nằm ngoài bảng `topics`. Tra theo `topics.chapter_ids` cho thấy `C07` thuộc `police` và `C13`–`C17` thuộc `late`. Phép nối trực tiếp các nhãn này với mã trong bảng `topics` sẽ bỏ sót bản ghi. [Từ điển nhãn ảnh](../../../museum-guide/backend/app/api/images.py#L14) · [Khai báo chương và chủ đề](../../../museum-guide/scripts/curation_kb.py#L66) |
| A06 | Trung bình | **Trích dẫn DOC002 có vị trí không khớp chuỗi chính xác.** `story.json` dẫn “Đoạn 6” và đánh dấu `verified_anchor=true`. `KX005` có nội dung đoạn 6 trong trường “Đoạn 6, 7, 8”. Kiểm tra nội dung xác nhận đoạn tồn tại, còn phép nối theo chuỗi điều khoản không khớp. Mục lục Chủ đề 1 có liên kết tham khảo tới DOC002, nhưng phạm vi hiện vật `hiep-dinh` chỉ có đoạn từ DOC001 và SRC001. Hai văn kiện cần giữ mã riêng khi bổ sung liên kết. [Trích dẫn câu chuyện](../../../museum-guide/knowledge_base/story.json) · [Đoạn DOC002](../../../museum-guide/knowledge_base/chunks.json) |
| A07 | Trung bình | **19 nguồn văn bản đã đăng ký có 0 đoạn.** Gồm DOC003–DOC005 và WEB005–WEB020. Một số là bản đối chiếu của DOC001/DOC002, số còn lại có thể mới ở mức hồ sơ nguồn hoặc liên kết tham khảo. SRC002 và SRC006 là hai bộ ảnh đã đăng ký riêng. DOC001/DOC002 có đoạn diễn giải cục bộ, còn hồ sơ xuất xứ ghi kho chỉ có trích đoạn hoặc kết quả tìm kiếm. Các TXT SRC003–SRC005 có đủ dòng văn bản nhưng thiếu URL hoặc thông tin xuất bản ban đầu theo hồ sơ. [Danh mục nguồn và số đoạn](../../../museum-guide/research_sources/SOURCES.md) · [Hồ sơ xuất xứ](../../../museum-guide/knowledge_base/sources.json) |
| A08 | Trung bình | **Chống trùng theo đường dẫn và kiểm tra ID đã có, vẫn có hai tình huống lọt khi nạp mới.** Chạy `plan` trên SQLite chỉ đọc đã xác nhận bản gốc SRC003 bị chặn ở đường dẫn chuẩn. Bản sao giống từng byte nằm ngoài thư mục chuẩn được báo `add`, vì bảng băm đối chiếu hiện lấy từ hồ sơ đã qua importer. Một hồ sơ có bộ ID hợp lệ `museum/topic-1/hiep-dinh` đặt ở đường dẫn thư mục mô phỏng `museum/topic-2` cũng được báo `add`. CLI kiểm tra ID theo tuyến, còn đường dẫn lưu và việc tài liệu có thực sự chứng minh nội dung đó cần đối chiếu ở khâu biên soạn. Không tạo bản ghi từ hai phép thử này. [Lập kế hoạch nạp](../../../museum-guide/backend/app/database/import_store.py#L116) · [Hướng dẫn tổ chức hồ sơ](../../../museum-guide/research_sources/README.md) |
| A09 | Trung bình | **Chroma có hai vấn đề tương thích lưu trữ.** `foreign_key_check` báo hai bản ghi `segments` trỏ vào tên bảng `collection` của schema cũ, trong khi hai giá trị `collection` đều tìm thấy trong bảng `collections` thực tế. Không phát hiện thiếu ID tri thức. Cả 683 bản ghi embedding thiếu `text_hash` mà bộ ghi hiện tại dùng để nhận ra cập nhật chỉ đổi metadata. `revision` vẫn khớp, nên đây là điểm cần lưu ý khi bảo trì và đồng bộ, chưa thấy làm hỏng hai truy vấn hybrid đã thử. [Đọc phiên bản chỉ mục và cập nhật tăng dần](../../../museum-guide/backend/app/services/embedding_service.py#L87) |
| A10 | Thấp | **Thiếu ảnh trung gian và có OCR cần rà lại.** Cả 260 bản ghi nửa trang trỏ tới 130 đường dẫn PNG thuộc `data/processed/pages/` hiện không có trong workspace. PDF và đủ 130 JSON OCR đều có. Kho gắn `needs_review` cho 12 bản ghi trang và 6 đoạn OCR, đồng thời ghi 10 trường hợp số trang phát hiện lệch số trang ánh xạ. Sáu đoạn là `SRC001-0256`–`0258` và `SRC001-0358`–`0360`, hiện vẫn đủ điều kiện nạp vào chỉ mục. [Hồ sơ trang](../../../museum-guide/knowledge_base/pages.json) · [Các tệp OCR](../../../museum-guide/data/processed/ocr/) · [Điều kiện nạp đoạn](../../../museum-guide/backend/app/database/repository.py#L14) |
| A11 | Thấp | **Có đường dẫn thiếu trong các cách đóng gói cũ.** `zones.museum.hall.background` trỏ `/museum-hall.webp` mà workspace không có. Giao diện chính dùng `museum.topics` với nền `/museum-room.webp` có sẵn. Dockerfile trong `museum-guide/` chép `archive2` và ảnh sách nhưng bỏ `archive4`; 16 ảnh bổ sung sẽ thiếu nếu chạy image chỉ với những gì Dockerfile chép. Nhận định Docker dựa trên cấu hình đóng gói, chưa chạy container. [Cấu hình cảnh](../../../museum-guide/knowledge_base/zones.json) · [Dockerfile](../../../museum-guide/Dockerfile#L13) |

### Bản trùng và khác biệt cần giữ ngữ cảnh

- Không phát hiện ID nguồn hoặc đoạn trùng, tiêu đề nguồn hoặc URL đăng ký trùng sau chuẩn hóa, hay nội dung toàn đoạn trùng sau chuẩn hóa. Không có cặp ảnh đăng ký nào trùng SHA-256. Có **8 nhóm ảnh biến thể đã gắn nhãn**, ví dụ IMG024/IMG036. IMG030/IMG042 mới ở mức có khả năng là cùng ảnh. Các cặp cùng cảnh nhưng khác khung hình là trường hợp riêng. [Hồ sơ ảnh](../../../museum-guide/knowledge_base/images.json) · [Đối chiếu ảnh theo phương pháp SIFT và pHash](../../../museum-guide/docs/SUPPLEMENT_INTEGRATION_REPORT.md)
- Hai ZIP là bản lưu nguồn. 34 ảnh ở cấp ngoài của Archive_2 và 16 ảnh ở cấp ngoài của Archive_4 khớp các thư mục giải nén. **10 ảnh trong ZIP lồng của Archive_4** trùng byte với ảnh cấp ngoài và đã được loại khỏi đợt tạo bản ghi. DOC003 là ấn bản đối chiếu DOC001. DOC004/DOC005 đối chiếu DOC002. [Kho ảnh gốc](../../../museum-guide/data/raw/) · [Đối chiếu văn kiện Genève](../../../museum-guide/research_sources/museum/topic-1/README.md)
- Kho có 11 ghi chú đối chiếu nguồn. Ví dụ NOTE-01 ghi các nguồn khác nhau về năm cầu bị đánh sập. NOTE-06 ghi các lời kể khác nhau về cuộc sơn cầu. NOTE-09 ghi các mô tả khác nhau về nơi lưu giữ loa 500 W. Đây là các điểm cần đối chiếu nguồn gốc trước khi chọn cách trình bày lịch sử. [Ghi chú trong tập đoạn](../../../museum-guide/knowledge_base/chunks.json) · [Báo cáo bổ sung](../../../museum-guide/docs/SUPPLEMENT_INTEGRATION_REPORT.md)

### Độ phủ theo vị trí

Số đoạn căn cứ là số ID duy nhất mà RAG có thể dùng cho vị trí đó. Cùng một đoạn có thể xuất hiện ở nhiều vị trí.

| Khu vực | Đoạn căn cứ cấp khu | Chi tiết |
| --- | ---: | --- |
| Cầu Hiền Lương | 44 | 4 câu chuyện và 10 sự kiện đều có đoạn căn cứ riêng. |
| Kỳ đài Hiền Lương | 21 | 4 câu chuyện và 7 sự kiện đều có đoạn căn cứ riêng. |
| Nhà trưng bày | 110 | Gian khánh tiết có 18 đoạn. Chủ đề 1–4 lần lượt có 34, 42, 41 và 3 đoạn. 15/19 mục có đoạn căn cứ. |
| Tượng đài | 0 | Hai nguồn web có hồ sơ nhưng chưa có đoạn trong kho. |
| Nhà liên hợp | 7 | Các đoạn đến từ SRC001, trang in 49 hoặc 90. |

## 4. Đối chiếu công việc đã hoàn thành

| Công việc | Kết quả đối chiếu trong phiên này |
| --- | --- |
| Tổ chức theo 5 khu, 4 chủ đề và tư liệu chung | Đủ thư mục. Cả 35 mã trong bảng nguồn đều được tham chiếu từ mục lục khu vực, chủ đề hoặc mục chung. Liên kết nội bộ tới tệp và mã nguồn mở được. Bốn tệp gốc được chuyển một lần, đường dẫn cũ là liên kết tượng trưng. |
| Duy trì SQLite/JSON và khả năng dựng lại | Tám bảng tri thức của bản dựng tạm bằng kho chính khi so từng dòng và từng cột theo hai chiều. **12/12 JSON** bằng nhau theo nội dung. Bản dựng tái tạo cả các lỗi dữ liệu đã liệt kê trên. |
| Nối tài liệu với ngữ cảnh RAG | Đã xác nhận câu chuyện `bridge/cau-hai-mau` nhận các đoạn `SRC004-L011` và `SRC004-L020` theo dải dòng. `bridge/EV-X01` nhận 4 đoạn DOC001 qua quan hệ sự kiện. `museum/topic-2/choi-loa` nhận 25 đoạn căn cứ. Nhà trưng bày cấp khu có 110 đoạn căn cứ sau khi gộp các mục con. 17/31 sự kiện xuất hiện trực tiếp trong tuyến; 14 sự kiện còn lại chỉ nằm ở dòng thời gian, gồm EV29 và EV-S01 về loa. Đây là khác biệt về phạm vi hiển thị, không phải mã sự kiện bị mất. |
| Kiểm thử và vận hành | Lần triển khai trước ghi nhận 139 bài kiểm thử backend đạt. Phiên kiểm toán này chạy kiểm tra dữ liệu, dựng lại kho và thử hai truy vấn hybrid trên bản sao. Không dùng kết quả đó để suy rộng thành độ chính xác của toàn bộ câu trả lời LLM. |

## 5. Thứ tự xử lý đề xuất

1. Ưu tiên bổ sung bằng chứng cục bộ cho A01 và thay trích dẫn theo trang rộng bằng đoạn đúng nội dung cho A02. Kiểm tra lại bằng câu hỏi chỉ định khu hoặc hiện vật.
2. Rà ánh xạ nhãn ảnh và chủ đề ở A03/A05, ba quan hệ lặp ở A04 và liên kết vị trí điều khoản ở A06. Giữ mã nguồn riêng cho các ấn bản và lưu vai trò đối chiếu.
3. Mở rộng kiểm tra nạp tài liệu để đối chiếu được bản sao của nguồn đã biên soạn và phát hiện thư mục lệch metadata. Đối chiếu OCR, ảnh trung gian và Chroma trên bản làm việc riêng trước khi đồng bộ kho đang dùng.

Trong phiên này chỉ tạo báo cáo. SQLite, JSON, tài liệu nguồn, chỉ mục Chroma và các liên kết hiện có được giữ nguyên.
