# Kiểm thử RAG cho năm khu tham quan Hiền Lương – Bến Hải

**Đạt ngưỡng nghiệm thu.** Đối chiếu chặt đạt 78/80 (97,5%) trên năm khu. Không có trích dẫn bịa đặt hoặc nhầm khu trong bộ kiểm thử.

Đợt hoàn thiện dự án sau đó đã xử lý Cầu 04 và Kỳ đài 08 được ghi ở đây. Kho đang phục vụ có 746 đoạn và lượt kiểm thử mới đạt 80/80. Các bảng bên dưới giữ kết quả của đợt RAG ban đầu. [Kết quả chạy và kho hiện tại](../trien-khai/PROJECT_COMPLETION_REPORT.md)

## Kho dữ liệu

Đường cơ sở là kho SQLite đang cấu hình trong workspace khi bắt đầu, cùng mã nguồn tại `b2a63e4` và chỉ mục Chroma tương ứng. Kho này đã có dữ liệu từ đợt bổ sung Cầu, Kỳ đài, Nhà trưng bày, Bến đò và Tượng đài. Bến đò vẫn thuộc `museum/topic-3`. Đợt này kiểm thử đủ năm khu tham quan, trong đó có Nhà Liên hợp.

| Khu | Nguồn gắn trực tiếp trước → sau | Đoạn gắn trực tiếp trước → sau | Đoạn truy xuất được theo ngữ cảnh trước → sau |
|---|---:|---:|---:|
| Cầu Hiền Lương – sông Bến Hải | 7 → 8 | 11 → 13 | 69 → 74 |
| Kỳ đài Hiền Lương | 5 → 6 | 7 → 8 | 42 → 43 |
| Nhà trưng bày | 10 → 10 | 24 → 25 | 169 → 170 |
| Tượng đài Khát vọng thống nhất | 5 → 5 | 6 → 7 | 6 → 7 |
| Nhà Liên hợp | 0 → 5 | 0 → 9 | 7 → 16 |
| Toàn kho | 33 → 35 nguồn có đoạn hoạt động | 731 → 745 | |

SQLite có 52 → 53 mã nguồn và giữ 66 ảnh. `WEB005` đã có ID trong kho, lần này mới có văn bản truy xuất. Hồ sơ Cục Di sản `WEB006`, Quyết định 756 và hồ sơ HB4524 được bổ sung theo mục dưới ID đang dùng. Báo Đà Nẵng là nguồn mới duy nhất. Số nguồn theo khu có thể lặp khi một tài liệu cung cấp bằng chứng cho nhiều khu.

Bản sao SQLite, JSON, Chroma và cấu hình ban đầu ở `museum-guide/data/imports/five-zones/backup/`. Import chạy qua các bản sao nối tiếp theo thứ tự cầu, kỳ đài, trưng bày, tượng đài và Nhà Liên hợp. Giới hạn đoạn là 900 ký tự và giữ ranh giới mục, trang PDF và trang in. `area_id` của các khu cũ, `topic_id` của cả bốn chủ đề và `item_id` của các tư liệu hiện vật có căn cứ đều được giữ. Nhà Liên hợp dùng `area_id=nha_lien_hop` và `zone_id=union`.

SQLite trước và sau đều qua `quick_check` và `foreign_key_check`. So từng dòng cho thấy mọi đoạn gốc, ảnh, sự kiện và quan hệ còn nguyên. Một dòng nguồn thay đổi khi bổ sung thông tin đối chiếu cho `WEB005`, ba dòng hồ sơ nhập cập nhật các mục bổ sung. Không có nội dung đoạn mới trùng chính xác. Chroma thêm 14 vector, cập nhật metadata cho 48 đoạn cũ và giữ toàn bộ ID. Đối chiếu lại 21 gói đã chuẩn bị cho kết quả 0 thay đổi. [Kiểm kê SQLite](../../../museum-guide/data/imports/five-zones/archive-audit.json) · [Kết quả đồng bộ Chroma](../../../museum-guide/data/imports/five-zones/candidate/index.json)

### Bằng chứng được bổ sung

- **Cầu.** Quyết định 756, trang PDF 7, ghi phương án lộ trình tham quan Bắc – Nam. Bài Nhân Dân tháng 9/2025 ghi đợt tu bổ ván cầu và việc tận dụng cấu kiện có thể tiếp tục sử dụng. Hai tài liệu mô tả phạm vi và tiến độ tại thời điểm ban hành hoặc đăng bài. [Quyết định 756](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/4/756-ttg.signed.pdf) · [Báo Nhân Dân](https://nhandan.vn/dau-tu-bao-ton-cong-vien-thong-nhat-o-doi-bo-hien-luong-ben-hai-post909599.html)
- **Kỳ đài.** Bài Nhân Dân mô tả các hạng mục tu bổ năm 2025, gồm hệ thống kéo cờ, đường tiếp cận và công năng tầng hầm. Đoạn bổ sung tách khỏi các tư liệu chiều cao theo thời kỳ và tái sử dụng đúng mã nguồn đã có. [Báo Nhân Dân](https://nhandan.vn/dau-tu-bao-ton-cong-vien-thong-nhat-o-doi-bo-hien-luong-ben-hai-post909599.html)
- **Nhà trưng bày.** Quyết định 756, trang PDF 4, ghi định hướng xây dựng mới trong cụm bờ Bắc. Căn cứ này được giữ cùng hồ sơ về gian khánh tiết, bốn chủ đề và phóng sự ảnh đã có. Vị trí công trình ở thời điểm hiện tại vẫn cần xác nhận từ đơn vị quản lý. [Quyết định 756](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/4/756-ttg.signed.pdf) · [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974)
- **Tượng đài.** Hồ sơ Cục Di sản đặt tượng đài trong dự án tôn tạo bờ Nam năm 2005. Mốc này bổ sung lịch sử xây dựng bên cạnh dữ kiện về kiến trúc và bảo vệ di tích. Ngày khánh thành riêng chưa được xác nhận. [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974)
- **Nhà Liên hợp.** Hồ sơ Cục Di sản ghi công trình phục dựng, phòng giao ban và cảnh tái hiện. Quyết định 756, PDF 3, ghi phạm vi bảo vệ. Bản ký HB4524, PDF 49–51, có các Điều 30–36 về vai trò của Ủy ban Liên hợp và Ủy ban Quốc tế. Bài Thái Mỹ bổ sung nhiệm vụ của Tổ 76 và phân biệt cảnh giao ban của hai đồn với cảnh trưng bày ở Nhà Liên hợp. Bài Nhân Dân ghi hoạt động tu bổ cấu kiện năm 2025. [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974) · [Quyết định 756](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/4/756-ttg.signed.pdf) · [Hồ sơ HB4524](https://treaty.mofa.gov.vn/content/api/files/attachment/ca144995-d8b5-4cbd-a7f0-b452b8aa5726) · [Báo Đà Nẵng](https://baodanang.vn/nhung-buc-tuong-ben-bo-hien-luong-3357852.html) · [Báo Nhân Dân](https://nhandan.vn/dau-tu-bao-ton-cong-vien-thong-nhat-o-doi-bo-hien-luong-ben-hai-post909599.html)

Đã đọc lại các trang PDF scan liên quan qua bản raster và OCR cục bộ. Với HB4524, đối chiếu phần tiếng Pháp ở các trang PDF 49–51 với bản văn lưu trữ. Với Quyết định 756, đọc lại trang 3, 4 và 7. Nội dung nhập là diễn giải các dữ kiện có mốc tham chiếu. Hai mục HB4524 đang gắn cho hiện vật ở Nhà trưng bày được liên kết sang phạm vi Cầu để trả lời về đi lại qua giới tuyến. Không nhập lại các mục này. Các ảnh báo chí và bản chép toàn văn không được nhập. [Bản văn đối chiếu tại Đại học Yale](https://avalon.law.yale.edu/20th_century/inch001.asp) · [Danh mục đoạn nhập](../../../museum-guide/knowledge_base/tai_lieu_5_khu_vuc/verified/five_zones_additions.json)

## Thay đổi pipeline

- Frontend truyền `zone_id`, `topic_id` và `item_id` theo điểm đang xem, giữ lịch sử trong điểm đó và khởi tạo phiên khi rời điểm. Dòng nguồn hiển thị thêm mốc mục, điều và trang PDF khi có.
- API dùng phạm vi đã xác thực để truy xuất. Bộ xếp hạng ưu tiên tư liệu trong khu hoặc chủ đề, tăng hạng cho số điều, năm và cơ quan được hỏi. Khi câu nhắc rõ khu khác, đích truy xuất đổi theo câu hỏi. Câu so sánh dành ứng viên cho từng khu được nhắc. Hội thoại trước chỉ giúp xác định đối tượng của câu hỏi nối tiếp.
- Với câu tra cứu tiếng Việt theo khu, Ollama chọn tối đa hai câu từ các đoạn đã đối chiếu. API lấy nguyên câu và trích dẫn từ bản ghi đã đưa cho mô hình. Câu tra vị trí bờ, đếm không gian và liệt kê chủ đề có thể lấy câu trực tiếp. Khi cần mô hình chọn câu, định dạng JSON giới hạn mã câu trong danh sách có sẵn. Các câu kể chuyện, lựa chọn ngôn ngữ khác và trường hợp không có đoạn đã đối chiếu dùng luồng sinh hiện có với yêu cầu trả lời trực tiếp và kiểm tra nguồn. [Tài liệu định dạng đầu ra Ollama](https://docs.ollama.com/capabilities/structured-outputs)
- `/api/search` nhận thêm bộ lọc khu và hiện vật. Bộ chỉ mục lưu `source_id`, `area_id`, `zone_id`, `topic_id` và `item_id` khi có giá trị.

## Phương pháp kiểm thử

Bộ câu gồm 80 truy vấn tiếng Việt, 16 câu mỗi khu. Bài chạy gửi từng câu qua `POST /api/chat` của ứng dụng FastAPI thật, truy xuất Chroma/E5 và chạy Ollama cục bộ với `qwen2.5:3b`. Câu hỏi nối tiếp có lượt hỏi trước qua cùng session. Các tệp từng khu giữ nguyên câu trả lời, đoạn truy xuất và điểm/hạng, đoạn được đưa vào context, trích dẫn, phản hồi thô của mô hình và thời gian HTTP. [Bộ câu hỏi](../../../museum-guide/tests/evaluation/five_zones_cases.json) · [Mã chạy kiểm thử](../../../museum-guide/scripts/eval_five_zones.py)

`Recall@5` đo tỷ lệ mục bằng chứng dự kiến có trong năm đoạn đầu. Các mục tương đương được tính như một nhóm, các câu so sánh có hai mục bắt buộc được chấm riêng từng mục. `Hit@5` đo có ít nhất một mục dự kiến trong năm đoạn đầu. MRR dùng hạng mục đúng đầu tiên trong danh sách truy xuất ghi lại. Câu yêu cầu từ chối không đưa vào mẫu số retrieval. Độ đúng trọng tâm được đối chiếu với dữ kiện kỳ vọng. Độ chính xác trích dẫn xét cả mốc của nguồn trả về và việc gắn nhãn trực tiếp vào lời đáp.

## Kết quả trước và sau

| Khu | Recall@5 | Hit@5 | MRR | Đúng trọng tâm tự động | Trích dẫn đúng kèm nhãn trong câu | Từ chối đúng | Trung vị HTTP, giây |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cầu | 100,0% → 100,0% | 100,0% → 100,0% | 0,656 → 0,883 | 14/16 → 16/16 | 0/15 → 15/15 | 1/1 → 1/1 | 24,67 → 4,02 |
| Kỳ đài | 93,3% → 100,0% | 93,3% → 100,0% | 0,867 → 0,933 | 14/16 → 16/16 | 0/15 → 15/15 | 1/1 → 1/1 | 35,57 → 5,03 |
| Nhà trưng bày | 93,3% → 100,0% | 93,3% → 100,0% | 0,622 → 0,880 | 14/16 → 16/16 | 0/15 → 15/15 | 1/1 → 1/1 | 39,47 → 3,13 |
| Tượng đài | 100,0% → 100,0% | 100,0% → 100,0% | 0,817 → 0,922 | 13/16 → 16/16 | 0/15 → 15/15 | 1/1 → 1/1 | 32,39 → 5,40 |
| Nhà Liên hợp | 3,6% → 100,0% | 7,1% → 100,0% | 0,036 → 0,798 | 3/16 → 16/16 | 0/14 → 14/14 | 2/2 → 2/2 | 0,04 → 3,54 |
| **Toàn bộ** | 79,1% → 100,0% | 79,7% → 100,0% | 0,607 → 0,884 | 58/80 → 80/80 | 0/74 → 74/74 | 6/6 → 6/6 | 27,08 → 4,19 |

Chấm tự động đạt **80/80**. Khi đọc lại theo yêu cầu về sự kiện và mốc thời gian, hai câu dưới đây trả lời gián tiếp hoặc thiếu căn cứ cho đúng hành động được hỏi. Đối chiếu chặt đạt **78/80 (97,5%)**, vượt ngưỡng 90%. Bộ câu kiểm tra chuyển khu và câu hỏi nối tiếp không phát hiện nhầm khu. [Số liệu trước/sau](../../../museum-guide/data/imports/five-zones/metrics.json)

Ở bản trước, **48/74** câu có nguồn trả về khớp mục bằng chứng kỳ vọng, nhưng chưa có câu nào đồng thời gắn nhãn ngay trong lời đáp theo tiêu chí này. Ở bản sau, **74/74** câu có dữ kiện đều đạt cả hai tiêu chí. Đã đối chiếu **90 mục trích dẫn** theo ID nguồn, ID đoạn và mốc trang hoặc mục trong SQLite. **105 câu trích** đều có nguyên văn trong đoạn tương ứng, với **0 nhãn hoặc nguồn bịa đặt** trong bộ kiểm thử. [Đối chiếu trích dẫn](../../../museum-guide/data/imports/five-zones/citations-audit.json)

Mỗi khu có 16 bản ghi gồm câu hỏi, câu trả lời, đoạn truy xuất, thứ hạng và điểm, trích dẫn, thời gian HTTP và kết quả. Bản trước chạy hai yêu cầu đồng thời trong một khu, bản sau chạy tuần tự. Thời gian có gồm thời gian đợi Ollama và tải máy thay đổi giữa các lượt.

- Cầu · [Trước](../../../museum-guide/data/imports/five-zones/before-scored/bridge.jsonl) · [Sau](../../../museum-guide/data/imports/five-zones/after-scored/bridge.jsonl)
- Kỳ đài · [Trước](../../../museum-guide/data/imports/five-zones/before-scored/flag.jsonl) · [Sau](../../../museum-guide/data/imports/five-zones/after-scored/flag.jsonl)
- Nhà trưng bày · [Trước](../../../museum-guide/data/imports/five-zones/before-scored/museum.jsonl) · [Sau](../../../museum-guide/data/imports/five-zones/after-scored/museum.jsonl)
- Tượng đài · [Trước](../../../museum-guide/data/imports/five-zones/before-scored/monument.jsonl) · [Sau](../../../museum-guide/data/imports/five-zones/after-scored/monument.jsonl)
- Nhà Liên hợp · [Trước](../../../museum-guide/data/imports/five-zones/before-scored/union.jsonl) · [Sau](../../../museum-guide/data/imports/five-zones/after-scored/union.jsonl)

### Lỗi phát hiện và cách xử lý

| Ca | Nguyên nhân | Kết quả xử lý |
|---|---|---|
| Cầu 02 và 07 | LLM lấy nhầm bề rộng toàn cầu khi đã có đúng đoạn. Câu về hai màu từng ưu tiên mô tả màu hơn mục đích phục dựng. | Xếp hạng theo câu và lấy nguyên câu từ bằng chứng. Lượt chốt trả đúng 3,20 m cho phần lưu thông và nêu ý nghĩa tái hiện chia cắt. |
| Kỳ đài 10 và 11 | LLM chọn câu về công việc vá cờ khi câu hỏi đòi tên người hoặc ý nghĩa. | Chọn ứng viên có tên người hoặc nội dung biểu trưng theo ý định. Lượt chốt nêu đúng hai người và ý nghĩa đoàn kết, thống nhất. |
| Nhà trưng bày 01–04 | Các câu về số không gian, số chủ đề và nội dung chủ đề có từ chung nên bị xếp cạnh dữ kiện về vị trí hoặc một chủ đề riêng lẻ. | Phân biệt câu đếm và câu liệt kê, lấy bằng chứng của gian trưng bày. Lượt chốt trả đúng hai không gian và danh sách bốn chủ đề. |
| Tượng đài 04, Nhà Liên hợp 01 và 16 | Câu có nhiều bờ hoặc chủ thể phụ dễ làm sai phạm vi. Có lượt lấy vị trí Tổ 76 để trả cho vị trí tòa nhà. | Trả riêng từng công trình từ câu có chính tên công trình và vị trí xác nhận. Đã chạy lại cả hỏi ngắn và đối chiếu hai bờ. |
| Nhà Liên hợp 07–10 | Câu hỏi về cơ quan giám sát lấy bài khác cơ quan được yêu cầu hoặc nội dung điều khoản lân cận. | Lọc đoạn theo cơ quan xuất bản khi khách nêu rõ nguồn, lọc đúng điều khi khách hỏi Điều 34 hoặc 36, và giữ riêng tư liệu về Tổ 76. |
| Nhà Liên hợp 15 | Tư liệu nói về phòng giao ban, nhưng không có mã của chiếc đồng hồ. | Cổng bằng chứng yêu cầu mã kiểm kê đã xác minh. Lượt chốt trả thiếu căn cứ. |
| Một số ca cuối ở Tượng đài và Nhà Liên hợp | Hệ điều hành dừng tiến trình mô hình vì hết RAM. Lượt đầu trả bản trích dẫn dự phòng. | Dịch vụ tự khởi động lại. Đã chạy lại các lượt bị gián đoạn và dùng kết quả khỏe mạnh để chấm. |

Hai câu còn cần câu trả lời trực tiếp hơn.

- **Cầu 04.** Câu trả lời nêu thiết kế năm 1952 và bị phá hủy năm 1967. Cần chọn câu ghi trực tiếp chiếc cầu mẫu được xây năm 1952, tránh mở đầu bằng mốc 2001/2008 của cầu phục dựng.
- **Kỳ đài 08.** Câu trả lời dẫn đúng số đo 38,6 m gắn với năm 1962. Đoạn được trích mô tả chiều cao ở mốc đó. Câu hỏi về lúc dựng cần một câu hoặc hồ sơ công trình xác nhận hành động dựng cột.

## Kiểm tra tích hợp

Cấu hình chạy thông thường trỏ tới bản SQLite và Chroma mới. Chrome đã gửi yêu cầu từ Nhà Liên hợp qua proxy Vite, hiển thị đúng PDF 3 và đổi session khi sang Tượng đài. Câu ngắn “Ở bờ nào?” ở điểm đến mới trả bờ Nam ngay câu đầu. API tìm kiếm đã kiểm tra bộ lọc cả năm khu và hai hiện vật có `item_id` trong Nhà trưng bày. [Phiên Chrome](../../../museum-guide/data/imports/five-zones/frontend-browser-check.json) · [Kết quả tìm kiếm](../../../museum-guide/data/imports/five-zones/frontend-search-validation.json)

Các lượt kiểm tra riêng qua proxy xác nhận nội dung mới được truy xuất ở cả năm khu. Lượt kiểm tra đầu của Điều 34 đã lấy sai điều và được kiểm lại trên ứng dụng đang chạy. Điều 6 dùng cách gọi “Ban Liên hợp” theo bản HB4524. Hai lượt mẫu tiếng Anh và tiếng Trung cùng trả lời có nguồn. Tập nghiệm thu 80 câu được chấm bằng tiếng Việt. 144 kiểm thử backend và 16 kiểm thử frontend đều đạt. Build TypeScript/Vite chạy thành công. [Kiểm tra nguồn mới và đa ngôn ngữ](../../../museum-guide/data/imports/five-zones/supplement-smoke.jsonl) · [Kiểm tra cấu hình chạy chính](../../../museum-guide/data/imports/five-zones/runtime-knowledge.json)

Lượt đầy đủ được lưu trong `before/` và `after-ranked/`. Các lượt chạy lại sau sửa được lưu riêng và kết quả chấm cuối giữ đầu ra thực của các ca đã kiểm thử. Các kết quả truy xuất được so cùng bộ câu, cùng tiêu chí xác định mục bằng chứng. [Mã chạy](../../../museum-guide/scripts/eval_five_zones.py) · [Log lượt chạy lại](../../../museum-guide/data/imports/five-zones/acceptance-retest.log)

## Những điểm cần thêm bằng chứng

- Chưa đủ hồ sơ kỹ thuật để hòa giải số tải trọng và một số mốc phục dựng cầu. Cần tách dữ kiện cầu lịch sử, cầu phục dựng và cầu giao thông khi hỏi các thông số này.
- Một số hồ sơ mô tả Kỳ đài ghi kích thước theo thời kỳ khác nhau. Kích thước hiện trạng cần tài liệu đo đạc hoặc hồ sơ nghiệm thu.
- Nhà trưng bày cần hồ sơ đơn vị quản lý về vị trí, thời điểm hoạt động, mã kiểm kê và quyền tái sử dụng ảnh. Các hiện vật số đã có giữ nguyên ID và nguồn được quy cho hiện trạng mà tư liệu mô tả.
- Tượng đài cần hồ sơ dự án và biên bản bàn giao để xác định ngày khánh thành. Hồ sơ hiện có cũng chưa xác nhận danh tính nguyên mẫu của các nhân vật.
- Tổ Quốc tế 76, Ủy ban Quốc tế và Ủy ban Liên hợp có chức năng và cấp độ hoạt động khác nhau. Tư liệu về từng phiên họp hoặc hiện vật trong phòng giao ban vẫn cần hồ sơ gốc để xác nhận chi tiết.
- Lượt tải cao đã gặp sự cố Ollama hết RAM. Lượt chạy lại sau khởi động dịch vụ có đủ kết quả, còn độ ổn định của phiên chạy dài với nhiều yêu cầu song song chưa được kiểm chứng.

## Chạy lại trong workspace

Bản kho của đợt RAG ban đầu ở `museum-guide/data/imports/five-zones/candidate/`. Bản SQLite đang dùng trước đợt này và bản `.env` ban đầu còn trong `museum-guide/data/imports/five-zones/backup/`. Khởi động kho mới nhất bằng `./run.sh`. Dựng lại kho trên bản sao bằng `museum-guide/scripts/import_five_zones.py`, với đường dẫn SQLite và Chroma của đường cơ sở qua `--baseline` và `--baseline-vector`. Chấm lại theo `museum-guide/scripts/eval_five_zones.py` với `--db`, `--vector` và `--output`. Có thể giới hạn một khu qua `--zone` hoặc một ca bằng `--case`.

Git giữ nguyên lịch sử tại chỗ. Dữ liệu gốc và bản kho trước vẫn dùng được độc lập. Các artifact quan sát thực tế nằm trong cây dữ liệu local được Git bỏ qua.
