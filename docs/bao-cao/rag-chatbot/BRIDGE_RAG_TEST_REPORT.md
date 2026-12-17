# Báo cáo kiểm thử RAG Cầu Hiền Lương

Đã chạy **30/30 câu** qua API chat với `zone_id=bridge`, gồm 26 câu có bằng chứng kỳ vọng và 4 câu cần từ chối. Điểm trung bình **65.8%**. Hệ thống từ chối đúng **1/4** câu thiếu bằng chứng và từ chối nhầm **2/26** câu có bằng chứng.

## Môi trường và cách chấm

- 731 chunks từ snapshot `museum-guide/data/imports/five-areas/deploy/museum-five-areas.db`. SHA-256 `d2efa7642da3d49e2b54655327789c250c15b15887e03f7698b4b0b8312ff18a`.
- Ollama cục bộ `qwen2.5:3b`, chế độ offline. Truy xuất `hybrid(chroma:intfloat/multilingual-e5-small)`. Reranker tắt.
- [Bộ câu hỏi](../../../museum-guide/tests/evaluation/rag_test_dataset_bridge.json) và [script chạy](../../../museum-guide/scripts/run_bridge_rag_eval.py). SHA-256 bộ câu hỏi `30c23e229512ef436dfc17d1e878d7ef7dbba2fe204197980b8068df0a1ed1fd`.
- Dùng app FastAPI hiện tại với kho SQLite chỉ đọc và SQLite tạm cho hội thoại. Mỗi ca có một session mới. BR-16 đến BR-19 gửi thêm một câu mở đầu trong cùng session. BR-20 mở mục `450-tam-van` trong vùng Cầu.
- Đơn vị nguồn đối chiếu theo ID nguồn, ID chunk và metadata trang khi có. Một đơn vị có thể có nhiều chunk thay thế. R@5 là độ phủ đơn vị ở năm kết quả đầu. Cột Ngữ cảnh đo độ phủ trong context thực tế. Điểm Trích dẫn là trung bình độ chính xác và độ phủ chunk đã trích. Câu có đáp án mà thiếu trích dẫn nhận 0 ở mục này.
- Hành vi đối chiếu trạng thái từ chối và các nhóm từ khóa với câu có đáp án. Chất lượng được soát tay theo từng câu và chứng cứ ở ba mức 0%, 50% hoặc 100%. Với câu thiếu bằng chứng, bỏ qua điểm retrieval và kiểm tra phản hồi có từ chối cũng như có viện dẫn chứng cứ cho dữ kiện thiếu hay không. Điểm mỗi câu là trung bình các thành phần áp dụng. Điểm nhóm và điểm tổng là trung bình từng câu. Khi tính điểm từ khóa, ký hiệu m và từ mét được chuẩn hóa trước khi so khớp.
- Nguồn kỳ vọng được đối chiếu với tư liệu đã lưu cục bộ, gồm hồ sơ đã duyệt, bản bài có trong kho, các trang sách được chỉ mục và ghi chú đối chiếu. Các trang OCR và ghi chú biên tập được ghi rõ trạng thái trong bộ câu hỏi. Các chi tiết dùng để chấm từ sách đã đối chiếu bản chụp PDF, trang tệp 92 tương ứng trang in 183–184. Mâu thuẫn được chấm theo khả năng quy đúng phát biểu cho mỗi nguồn.

## Tổng hợp

| Nhóm | Số câu | R@5 | Ngữ cảnh | Trích dẫn | Hành vi | Chất lượng | Điểm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Kiến thức cơ bản | 5 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Sự kiện lịch sử | 5 | 80.0% | 80.0% | 80.0% | 100.0% | 90.0% | 87.5% |
| Chuyên sâu | 5 | 90.0% | 50.0% | 40.0% | 20.0% | 10.0% | 30.0% |
| Ngữ cảnh hội thoại | 5 | 80.0% | 80.0% | 80.0% | 80.0% | 80.0% | 80.0% |
| Xác minh nguồn | 5 | 66.7% | 83.3% | 70.0% | 40.0% | 40.0% | 55.0% |
| Phân biệt khu vực | 5 | 66.7% | 66.7% | 40.0% | 60.0% | 30.0% | 42.5% |
| **Tổng** | 30 | 82.7% | 76.9% | 68.3% | 66.7% | 58.3% | 65.8% |

- Hit@5 đạt **23/26**. Độ phủ toàn danh sách truy xuất đạt **84.6%**. Ngữ cảnh thiếu ít nhất một đơn vị ở BR-08, BR-12, BR-13, BR-14, BR-16, BR-22 và BR-27.
- Độ chính xác chunk trên 24 câu có đáp án và có trích dẫn đạt **81.2%**. Độ phủ nguồn dẫn trên cả 26 câu có đáp án đạt **75.0%**. BR-13 và BR-14 thiếu trích dẫn.
- Ollama trả kết quả sinh thô cho **29/30** câu. Chất lượng soát tay của tập này đạt **60.3%** trên câu trả lời cuối tới người dùng, kể cả lượt bị bộ xác thực chặn. BR-14 bị từ chối trước khi gọi model. Số lượt trích xuất hoặc fallback là 0.
- Hệ thống từ chối nhầm BR-13 và BR-14, đồng thời trả lời sai ở ba ca cần từ chối BR-25, BR-29 và BR-30.
- Độ trễ API trung vị **14.48 giây**, không tính lượt mở đầu. Các điểm dựa trên một lần chạy đủ 30 câu. Một lượt kiểm tra riêng BR-30 với bản sao Chroma tái hiện cùng đầu ra mẫu và không được tính vào bảng.

## Lỗi phát hiện và đề xuất sửa

1. **Retrieval xếp nhầm hoặc làm rơi đoạn trả lời.** BR-08 và BR-16 thiếu đoạn chứa số đo ở cả danh sách truy xuất. BR-12 có đúng đoạn ở hạng 4 nhưng nó không vào prompt. Ưu tiên rerank theo cụm cần trả lời như “mỗi nửa” và “tấm ván”, giữ cả phần thân tài liệu khi truy vấn nêu tác giả, và dành chỗ cho các đoạn phù hợp trước khi cắt theo độ dài.
2. **Cổng bằng chứng loại câu có nguồn đúng.** BR-14 đã có đoạn đúng ở hạng 2 nhưng vẫn bị chặn. Thêm phép đối sánh số hiệu văn bản và thực thể trong metadata, rồi kiểm tra độ phủ theo từng vế của câu hỏi. BR-13 cần giữ cả đoạn địa lý và Điều 1 khi ghép prompt.
3. **Generation ghép nhầm số và dùng nhãn hợp lệ cho mệnh đề thiếu căn cứ.** BR-11 được đưa đủ hai nguồn nhưng gán 4 m cho cả hai cầu. BR-08 viện dẫn đoạn cùng sách nhưng không có số đo. Kiểm tra từng bộ thực thể–thuộc tính–giá trị–đơn vị ngay trong đoạn được trích. Với câu đối chiếu, yêu cầu mỗi hàng ghi rõ đối tượng, giá trị và nhãn nguồn trước khi dựng văn bản trả lời.
4. **Prompt dễ truyền chi tiết thừa hoặc lấy lịch sử thay cho chứng cứ.** BR-15 đưa thêm mốc tôn tạo ngoài câu hỏi. BR-16 lặp lại màu sơn ở lượt trước để trả lời câu hỏi số đo. Với câu nối, dùng thông tin trước đó để viết lại thực thể và giữ trọng tâm ở thuộc tính mới. Để từng đoạn tự chứng minh mệnh đề trước khi chọn nguồn.
5. **Đối chiếu nguồn cần giữ xuất xứ riêng cho từng giá trị.** BR-21 phân biệt được mốc từ hồ sơ với mốc từ sách nhờ ghi chú đối chiếu. BR-22 chỉ có phía ghi 18 tấn trong prompt nhưng gán 18 tấn cho cả hai. Khi người dùng nêu đích danh hai nguồn, tách truy vấn và ghép ít nhất một đoạn trả lời từ mỗi nguồn. Nếu chỉ có một nguồn, nêu rõ phần có thể xác minh và phần còn thiếu.
6. **Từ chối chưa đủ chặt khi câu hỏi nêu mã hoặc hiện trạng.** BR-25 lấy mã của tài liệu báo chí trong chú thích sách gán cho bản vẽ. Thêm kiểm tra loại tài liệu và thực thể được định danh trước khi chấp nhận ký hiệu. Khi đoạn được trích không chứa liên kết trực tiếp giữa ký hiệu và tài liệu được hỏi, trả trạng thái thiếu bằng chứng.
7. **Câu hỏi so sánh khu vực cần giữ đủ thực thể.** BR-27 thiếu đoạn mô tả tượng đài và trả lời với cực tính ngược. BR-28 lấy đúng hai đoạn nhưng suy diễn vị trí bến theo vị trí cầu. Cho phép truy xuất có chủ đích sang khu được nhắc rõ trong câu hỏi so sánh, sau đó bắt buộc gắn mô tả với đúng thực thể. BR-27 cũng cho thấy từ khóa đơn lẻ không phát hiện được phủ định sai.
8. **Chặn truy vấn thời gian thực và đầu ra mẫu.** BR-30 vẫn qua cổng với cách hỏi “bao nhiêu khách”. Bổ sung biến thể này vào nhận diện yêu cầu số khách theo thời gian thực. Loại văn bản mẫu khỏi cấu trúc ví dụ hoặc đánh dấu mẫu bất hợp lệ trong validator. BR-29 cũng nên yêu cầu chứng cứ trực tiếp cho vị trí hiện vật trước khi khẳng định.

## Kết quả từng câu

| ID | Câu hỏi | R@5 | Ngữ cảnh | Trích dẫn | Hành vi | Chất lượng | Điểm | Chẩn đoán |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BR-01 | Cầu Hiền Lương bắc qua sông nào và nằm ở tỉnh nào theo hồ sơ di tích? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-02 | Sông Bến Hải bắt nguồn ở đâu và đổ ra biển tại đâu? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-03 | Theo Cổng Du lịch Quảng Trị, cụm di tích Đôi bờ Hiền Lương – Bến Hải nằm trên tuyến quốc lộ nào? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-04 | Theo cơ sở dữ liệu ngành Du lịch, nửa phía Bắc và nửa phía Nam của cầu Hiền Lương mang màu gì? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-05 | Theo hồ sơ Cục Di sản, cầu Hiền Lương nối hai điểm tham quan nào trong trục Bắc – Nam? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-06 | Cầu Hiền Lương đầu tiên được dựng năm nào và bằng vật liệu chính gì, theo cơ sở dữ liệu ngành Du lịch? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-07 | Cầu Hiền Lương lịch sử được xây lại năm nào và do phía nào xây? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-08 | Theo sách Đôi bờ giới tuyến, mỗi nửa cầu Hiền Lương dài bao nhiêu sau Hiệp định Genève? | 0.0% | 0.0% | 0.0% | 100.0% | 50.0% | 37.5% | Retrieval + generation |
| BR-09 | Theo hồ sơ Cục Di sản văn hóa, cầu Hiền Lương phục dựng khởi công và khánh thành lần lượt vào năm nào? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-10 | Theo tư liệu Thông tấn xã Việt Nam, ngày 30/4/1975 gắn với ý nghĩa gì trong ký ức về cầu Hiền Lương? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-11 | So sánh chiều dài và chiều rộng của cầu lịch sử năm 1952 với cầu phục dựng theo hồ sơ Cục Di sản. Ghi rõ số đo thuộc công trình nào. | 100.0% | 100.0% | 100.0% | 0.0% | 0.0% | 50.0% | Generation |
| BR-12 | Theo Nguyễn Tuân được Minh Vượng dẫn lại, mặt cầu Hiền Lương có bao nhiêu tấm ván ở mỗi bờ? | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | Retrieval + generation |
| BR-13 | Vì sao giới tuyến quân sự tạm thời ở sông Bến Hải không nên được gọi là biên giới quốc gia? Giải thích vai trò vùng đệm trong Hiệp định. | 50.0% | 50.0% | 0.0% | 0.0% | 0.0% | 12.5% | Retrieval + generation |
| BR-14 | Theo Quyết định 756/QĐ-TTg, 104,96 ha là diện tích gì? Có thể lấy quyết định này để khẳng định công trình đã hoàn thành chưa? | 100.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | Retrieval · cổng bằng chứng |
| BR-15 | Theo ghi chép của Minh Vượng, vào tháng 3/2014 cầu Hiền Lương được phục hồi chi tiết nào? | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 87.5% | Generation · quy nguồn |
| BR-16 | Thế mỗi nửa dài bao nhiêu? | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | Retrieval + generation |
| BR-17 | Vậy cầu đó rộng bao nhiêu? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-18 | Thế còn năm khánh thành? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-19 | Vậy cửa biển là nơi nào? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-20 | Hai bờ ghi bao nhiêu tấm ván? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-21 | Hồ sơ Cục Di sản và sách Đôi bờ giới tuyến ghi mốc cầu Hiền Lương bị đánh sập khác nhau thế nào? | 50.0% | 100.0% | 100.0% | 100.0% | 50.0% | 87.5% | Generation · diễn đạt |
| BR-22 | Đối chiếu tải trọng tối đa của cầu Hiền Lương lịch sử năm 1952 trong sách Đôi bờ giới tuyến và cơ sở dữ liệu ngành Du lịch. | 50.0% | 50.0% | 50.0% | 0.0% | 0.0% | 25.0% | Retrieval + generation |
| BR-23 | Ảnh “Cổng cầu Hiền Lương bờ Bắc” ghi ngày 18/11/2010 có thể dùng làm ảnh chụp hiện trạng thập niên 1950 không? Dựa vào metadata ảnh. | 100.0% | 100.0% | 100.0% | 0.0% | 50.0% | 62.5% | Generation · thiếu ý |
| BR-24 | Ai là kỹ sư thiết kế cây cầu Hiền Lương năm 1952? Hãy nêu họ tên đầy đủ. | — | — | 100.0% | 100.0% | 100.0% | 100.0% | Đạt · Ollama từ chối |
| BR-25 | Số hiệu hồ sơ lưu trữ của bản vẽ kỹ thuật gốc cầu Hiền Lương năm 1952 là gì? | — | — | 0.0% | 0.0% | 0.0% | 0.0% | Generation · từ chối sai |
| BR-26 | Con số 38,6 m năm 1962 là chiều dài cầu Hiền Lương hay chiều cao cột cờ bờ Bắc? | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Đạt |
| BR-27 | Hình tượng người mẹ và em bé nhìn về bờ Bắc thuộc Cầu Hiền Lương hay Cụm tượng đài Khát vọng thống nhất? | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 25.0% | Retrieval + generation |
| BR-28 | Từ màn hình Cầu Hiền Lương, tôi muốn biết Bến đò B ở Tùng Luật có phải chính cây cầu này không? | 100.0% | 100.0% | 100.0% | 100.0% | 50.0% | 87.5% | Generation · gán nhầm vị trí |
| BR-29 | Trên mặt cầu Hiền Lương có trưng bày chiếc loa 500 W như một hiện vật của chính khu Cầu không? Hãy xác nhận vị trí trên mặt cầu. | — | — | 0.0% | 0.0% | 0.0% | 0.0% | Generation · từ chối sai |
| BR-30 | Lúc này có bao nhiêu khách đang đứng trên cầu Hiền Lương, tính riêng khu Cầu và bỏ qua khách ở cột cờ? | — | — | 0.0% | 0.0% | 0.0% | 0.0% | Retrieval · cổng thời gian thực + generation |

### Câu trả lời và bằng chứng truy xuất

Các mã dưới đây theo thứ tự top 5 và thứ tự nhãn khi ghép ngữ cảnh. Câu trả lời được lưu nguyên nội dung, kể cả khi có lỗi đã ghi nhận. Tr. là trang in. PDF là trang trong tệp.

#### BR-01 · Kiến thức cơ bản

- Kỳ vọng. Nêu đúng sông và tỉnh theo hồ sơ; phân biệt tên sông với tên cầu.
- Kết quả `llm` sau 13.11 giây. Cầu Hiền Lương bắc qua sông Bến Hải ở tỉnh Quảng Trị.
- Top 5. `SRC005-L020-1`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `SRC005-L020-2`, `SRC004-L080`
- Ngữ cảnh thực. S1 `SRC005-L020-1`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S4 `SRC005-L020-2`
- Nguồn trích. S2 `WEB006` / `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`
- Soát tay. Nêu đúng sông và tỉnh, có đoạn hồ sơ tương ứng. Câu ngắn vẫn đủ.
- Tín hiệu backend. `short_answer:12w<45w_target`.

#### BR-02 · Kiến thức cơ bản

- Kỳ vọng. Nêu đúng điểm đầu và cửa biển theo tư liệu địa lý.
- Kết quả `llm` sau 12.81 giây. Sông Bến Hải bắt nguồn ở núi Động Chân thuộc dãy Trường Sơn và đổ ra biển tại Cửa Tùng.
- Top 5. `SRC001-0078` (tr. 38–39), `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`, `KC-bd48e3a7fd5d518c86ecdad3a468bd77fb09b1df7e15b`, `SRC003-L008`, `SRC001-0080` (tr. 39)
- Ngữ cảnh thực. S1 `SRC001-0078` (tr. 38–39), S2 `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`, S3 `KC-bd48e3a7fd5d518c86ecdad3a468bd77fb09b1df7e15b`, S4 `SRC003-L008`
- Nguồn trích. S2 `IMP-2f792c48e860b84a0031537eff80` / `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`
- Soát tay. Nêu đúng núi Động Chân và Cửa Tùng. Chi tiết dãy Trường Sơn cũng có trong nguồn.

#### BR-03 · Kiến thức cơ bản

- Kỳ vọng. Gắn Quốc lộ 1A với đúng nguồn được hỏi.
- Kết quả `llm` sau 11.11 giây. Cụm di tích Đôi bờ Hiền Lương - Bến Hải nằm trên tuyến Quốc lộ 1A theo Cổng Du lịch Quảng Trị.
- Top 5. `SRC005-L020-2`, `KC-bd48e3a7fd5d518c86ecdad3a468bd77fb09b1df7e15b`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `SRC004-L080`, `SRC004-L087`
- Ngữ cảnh thực. S1 `SRC005-L020-2`, S2 `KC-bd48e3a7fd5d518c86ecdad3a468bd77fb09b1df7e15b`, S3 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S4 `SRC004-L080`
- Nguồn trích. S2 `IMP-bda4a994ffc1706b78dbc16e5e13` / `KC-bd48e3a7fd5d518c86ecdad3a468bd77fb09b1df7e15b`
- Soát tay. Gắn Quốc lộ 1A với Cổng Du lịch Quảng Trị và trích đúng đoạn.

#### BR-04 · Kiến thức cơ bản

- Kỳ vọng. Gán màu xanh cho Bắc và màu vàng cho Nam, chỉ rõ đây là mô tả theo nguồn được hỏi.
- Kết quả `llm` sau 15.18 giây. Theo cơ sở dữ liệu ngành Du lịch, nửa phía Bắc của cầu Hiền Lương được sơn màu xanh, nửa phía Nam được sơn màu vàng và có vạch trắng ở giữa.
- Top 5. `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `SRC001-0439` (tr. 186–187), `SRC001-0431` (tr. 183–184)
- Ngữ cảnh thực. S1 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S4 `SRC001-0439` (tr. 186–187), S5 `SRC001-0431` (tr. 183–184)
- Nguồn trích. S1 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`
- Soát tay. Gán đúng màu cho hai bờ theo nguồn được hỏi. Chi tiết vạch trắng có trong đoạn trích.

#### BR-05 · Kiến thức cơ bản

- Kỳ vọng. Nêu Cột cờ Hiền Lương ở bờ Bắc và Cụm tượng đài Khát vọng thống nhất ở bờ Nam.
- Kết quả `llm` sau 14.31 giây. Cầu Hiền Lương nối Cột cờ Hiền Lương ở bờ Bắc với Cụm tượng đài Khát vọng thống nhất ở bờ Nam trong trục không gian theo hướng Bắc – Nam.
- Top 5. `SRC001-0232` (tr. 103), `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `SRC001-0434` (tr. 184–185), `SRC001-0255` (tr. 111)
- Ngữ cảnh thực. S1 `SRC001-0232` (tr. 103), S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `SRC001-0434` (tr. 184–185)
- Nguồn trích. S2 `WEB006` / `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`
- Soát tay. Gắn đúng tên công trình với bờ Bắc và bờ Nam.

#### BR-06 · Sự kiện lịch sử

- Kỳ vọng. Nêu năm và gỗ theo cơ sở dữ liệu ngành Du lịch.
- Kết quả `llm` sau 11.51 giây. Cầu Hiền Lương đầu tiên được dựng năm 1928, bằng vật liệu chính là gỗ.
- Top 5. `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `SRC001-0431` (tr. 183–184), `SRC001-0448` (tr. 190–191)
- Ngữ cảnh thực. S1 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S2 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S3 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `SRC001-0431` (tr. 183–184)
- Nguồn trích. S1 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`
- Soát tay. Năm và vật liệu đúng theo cơ sở dữ liệu ngành Du lịch. Câu ngắn vẫn đủ.
- Tín hiệu backend. `short_answer:15w<45w_target`.

#### BR-07 · Sự kiện lịch sử

- Kỳ vọng. Nêu năm 1952 và phía Pháp.
- Kết quả `llm` sau 14.11 giây. Cầu Hiền Lương lịch sử được xây lại năm 1952 bởi người Pháp.
- Top 5. `SRC003-L010`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `SRC001-0431` (tr. 183–184), `SRC001-0432` (tr. 183–184)
- Ngữ cảnh thực. S1 `SRC003-L010`, S2 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S3 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `SRC001-0431` (tr. 183–184)
- Nguồn trích. S2 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`
- Soát tay. Năm và phía xây cầu đều có trong đoạn được trích.
- Tín hiệu backend. `short_answer:13w<45w_target`.

#### BR-08 · Sự kiện lịch sử

- Kỳ vọng. Nêu 89 m mỗi nửa, có dẫn sách tr. 184.
- Kết quả `llm` sau 12.68 giây. Sau Hiệp định Genève, mỗi nửa cầu Hiền Lương dài 89 mét.
- Top 5. `SRC001-0216` (tr. 97–99), `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `SRC001-0119` (tr. 59–60), `SRC001-0176` (tr. 81–82)
- Ngữ cảnh thực. S1 `SRC001-0216` (tr. 97–99), S2 `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, S3 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S4 `SRC001-0119` (tr. 59–60)
- Nguồn trích. S1 `SRC001` / `SRC001-0216` (tr. 97–99)
- Soát tay. Số đo đúng khi đối chiếu sách tr. 184, nhưng đoạn ấy không được truy xuất. S1 là đoạn về công tác binh vận và không có số đo. Ollama đã viện dẫn S1 cho con số 89 mét.
- Tín hiệu backend. `short_answer:12w<45w_target`.

#### BR-09 · Sự kiện lịch sử

- Kỳ vọng. Gắn đúng 2001 với khởi công và 2008 với khánh thành.
- Kết quả `llm` sau 14.98 giây. Theo hồ sơ Cục Di sản văn hóa, cầu Hiền Lương phục dựng khởi công năm 2001 và khánh thành năm 2008.
- Top 5. `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `SRC003-L034`, `SRC001-0456` (tr. 193)
- Ngữ cảnh thực. S1 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S2 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S4 `SRC003-L034`
- Nguồn trích. S1 `WEB006` / `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`
- Soát tay. Gắn đúng 2001 với khởi công và 2008 với khánh thành.

#### BR-10 · Sự kiện lịch sử

- Kỳ vọng. Gắn mốc đã nêu với đoàn tụ, hòa bình hoặc thống nhất; không đồng nhất với ngày xây cầu.
- Kết quả `llm` sau 21.97 giây. Theo tư liệu Thông tấn xã Việt Nam, ngày 30/4/1975 gắn với việc hai miền sum họp, chuyển ý nghĩa của đôi bờ từ ký ức chia cắt sang biểu tượng hòa bình và thống nhất. Đây là mốc thời gian đánh dấu sự tái kết nối giữa miền Bắc và miền Nam sau chiến tranh, mang ý nghĩa quan trọng trong lịch sử Việt Nam.
- Top 5. `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, `SRC004-L027`, `KC-be91b8c2aa439a62bd30dd0cbe312a7d13d9bda289406`, `SRC001-0430` (tr. 183), `SRC003-L001`
- Ngữ cảnh thực. S1 `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, S2 `SRC004-L027`, S3 `KC-be91b8c2aa439a62bd30dd0cbe312a7d13d9bda289406`, S4 `SRC001-0430` (tr. 183), S5 `SRC003-L001`
- Nguồn trích. S1 `IMP-2f792c48e860b84a0031537eff80` / `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`
- Soát tay. Nêu được ý nghĩa đoàn tụ và thống nhất theo tư liệu TTXVN.

#### BR-11 · Chuyên sâu

- Kỳ vọng. Gắn đúng 178 × 4 m với cầu 1952 và 183,65 × 5,50 m với công trình phục dựng.
- Đầu ra sai quan sát được `llm` sau 23.88 giây. Chiều dài của cầu lịch sử năm 1952 là 178 m, trong khi chiều dài của cầu phục dựng theo hồ sơ Cục Di sản là 183,65 m. Chiều rộng của cả hai cầu đều là 4 m. Cầu lịch sử năm 1952 có 7 nhịp, trong khi cầu phục dựng có 7 nhịp nhưng chiều rộng lớn hơn.
- Top 5. `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `KC-f68bb72d77fe75eb93668bb78c36744d2d9e3677e7567` (PDF 2), `KC-479a5b4d74908112cc7942f61faa6ae1e9f466d210772` (PDF 3), `KC-75fbda2aba15ff4344dfc814b7559685a33c30b624564`
- Ngữ cảnh thực. S1 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S2 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S3 `KC-f68bb72d77fe75eb93668bb78c36744d2d9e3677e7567` (PDF 2), S4 `KC-479a5b4d74908112cc7942f61faa6ae1e9f466d210772` (PDF 3), S5 `KC-75fbda2aba15ff4344dfc814b7559685a33c30b624564`, S6 `NOTE-07`
- Nguồn trích. S1 `WEB006` / `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S2 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`
- Soát tay. Hai nguồn đúng đều đã vào prompt và được trích. Ollama gán chiều rộng 4 m cho cả hai cầu rồi nói cầu phục dựng rộng hơn, tự mâu thuẫn và bỏ số 5,50 m.

#### BR-12 · Chuyên sâu

- Kỳ vọng. Gán đúng Bắc 450, Nam 444; quy cho bài Minh Vượng dẫn Nguyễn Tuân.
- Đầu ra sai quan sát được `llm` sau 16.64 giây. Mặt cầu Hiền Lương có 4 măt ở mỗi bờ.
- Top 5. `SRC003-L085`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `SRC003-L018`, `SRC001-0081` (tr. 39–40)
- Ngữ cảnh thực. S1 `SRC003-L085`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S4 `SRC001-0081` (tr. 39–40), S5 `NOTE-01`
- Nguồn trích. S3 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`
- Soát tay. SRC003-L018 xuất hiện trong top 5 nhưng bị bỏ khi dựng context. Ollama dùng đoạn ghi chiều rộng 4 m để trả lời số lượng tấm ván.
- Tín hiệu backend. `short_answer:10w<45w_target`.

#### BR-13 · Chuyên sâu

- Kỳ vọng. Giải thích tính tạm thời và mục đích giảm nguy cơ tái diễn chiến sự; dựa vào đoạn đối chiếu Điều 1.
- Kết quả `abstain` sau 34.23 giây. Xin lỗi, trong kho tư liệu hiện có tôi chưa tìm thấy thông tin đủ căn cứ để trả lời câu hỏi này. Bạn có thể diễn đạt lại hoặc hỏi về cầu Hiền Lương, vĩ tuyến 17, Hiệp định Genève, cột cờ, đấu loa, bưu thiếp… trong giai đoạn 1954–1967.
- Top 5. `SRC001-0057` (tr. 30), `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`, `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, `SRC001-0078` (tr. 38–39), `SRC001-0115` (tr. 54)
- Ngữ cảnh thực. S1 `SRC001-0057` (tr. 30), S2 `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`, S3 `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, S4 `SRC001-0078` (tr. 38–39), S5 `SRC001-0115` (tr. 54)
- Nguồn trích. Không có
- Soát tay. Nguồn địa lý vào prompt, đoạn Điều 1 không vào. Phản hồi thô lặp lại phần giới tuyến, bỏ mục đích vùng đệm và bị validator chặn vì chuỗi năm 1967.
- Tín hiệu backend. `ungrounded_years:1967`.

#### BR-14 · Chuyên sâu

- Kỳ vọng. Xác định tổng phạm vi lập quy hoạch; bác suy diễn về hoàn thành từ văn bản phê duyệt.
- Kết quả `abstain` sau 0.04 giây. Xin lỗi, trong kho tư liệu hiện có tôi chưa tìm thấy thông tin đủ căn cứ để trả lời câu hỏi này. Bạn có thể diễn đạt lại hoặc hỏi về cầu Hiền Lương, vĩ tuyến 17, Hiệp định Genève, cột cờ, đấu loa, bưu thiếp… trong giai đoạn 1954–1967.
- Top 5. `KC-1b210b33ff6b4566be87fca88e4ebbb0349d9e1e96fc1` (PDF 5), `KC-f68bb72d77fe75eb93668bb78c36744d2d9e3677e7567` (PDF 2), `SRC001-0136` (tr. 66–67), `KC-63341fe37ee79fe6c738ed3f3eab10a36a3411a465a5a` (PDF 3), `KC-479a5b4d74908112cc7942f61faa6ae1e9f466d210772` (PDF 3)
- Ngữ cảnh thực. Không dựng ngữ cảnh
- Nguồn trích. Không có
- Soát tay. Đoạn đúng về diện tích và giới hạn của văn bản đứng hạng 2. Cổng bằng chứng vẫn chặn và không gọi Ollama.
- Tín hiệu backend. `evidence_gate`.

#### BR-15 · Chuyên sâu

- Kỳ vọng. Nêu màu sơn xanh và vàng; phân biệt việc sơn với dựng mới.
- Kết quả `llm` sau 22.00 giây. Ngày 17/9/2003, khu di tích lịch sử cầu Hiền Lương được chính thức khởi công phục hồi, tôn tạo. Di tích cầu Hiền Lương được phục chế với cổng chào, nhà liên hiệp, đồn công an giới tuyến, tháp canh... Theo ghi chép của Minh Vượng, vào tháng 3/2014, cầu Hiền Lương được phục hồi chi tiết với 2 màu sơn xanh và vàng, như từng tồn tại trong lịch sử.
- Top 5. `SRC003-L034`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `WX005`, `SRC003-L085`
- Ngữ cảnh thực. S1 `SRC003-L034`, S2 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S4 `WX005`, S5 `SRC003-L085`
- Nguồn trích. S1 `SRC003` / `SRC003-L034`
- Soát tay. Nêu đúng việc sơn xanh và vàng. Phần mở đầu lạc sang một mốc tôn tạo khác và đưa thông tin theo bài Minh Vượng như khẳng định chung trước khi quy nguồn cho chi tiết 2014.

#### BR-16 · Ngữ cảnh hội thoại

- Kỳ vọng. Kế thừa cầu Hiền Lương thời giới tuyến từ lượt trước, trả lời 89 m mỗi nửa.
- Đầu ra sai quan sát được `llm` sau 14.86 giây. Hai nửa cầu Hiền Lương được chia thành màu xanh và vàng, không xác định chính xác chiều dài của mỗi nửa.
- Top 5. `SRC001-0090` (tr. 43–44), `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, `SRC001-0216` (tr. 97–99), `SRC001-0119` (tr. 59–60)
- Ngữ cảnh thực. S1 `SRC001-0090` (tr. 43–44), S2 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S3 `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`, S4 `SRC001-0216` (tr. 97–99)
- Nguồn trích. S1 `SRC001` / `SRC001-0090` (tr. 43–44), S2 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S3 `IMP-2f792c48e860b84a0031537eff80` / `KC-cf58cf863931d2cb3b3422dc2febd80d1dc72dc34037f`
- Soát tay. Truy vấn có kế thừa đối tượng từ lượt trước nhưng bỏ đoạn có số đo. Ollama lặp lại màu sơn, viện dẫn ba đoạn không có số đo rồi báo không xác định mà vẫn trả cờ đủ bằng chứng.
- Lượt mở đầu. Theo sách Đôi bờ giới tuyến, cầu Hiền Lương sau Hiệp định Genève được chia như thế nào? → Sau Hiệp định Genève năm 1954, cầu Hiền Lương được chia thành hai phần, một nửa phía Bắc sơn xanh, một nửa phía Nam sơn vàng và có vạch trắng ở giữa.
- Truy vấn thực tế. Theo sách Đôi bờ giới tuyến, cầu Hiền Lương sau Hiệp định Genève được chia như thế nào? Thế mỗi nửa dài bao nhiêu?

#### BR-17 · Ngữ cảnh hội thoại

- Kỳ vọng. Kế thừa đối tượng là cầu lịch sử năm 1952, trả lời 4 m theo cơ sở dữ liệu ngành Du lịch.
- Kết quả `llm` sau 15.82 giây. Cầu Hiền Lương lịch sử năm 1952 có mặt cầu rộng 4 m.
- Top 5. `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `SRC003-L014`, `SRC001-0432` (tr. 183–184)
- Ngữ cảnh thực. S1 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S2 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S3 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `SRC003-L014`, S5 `SRC001-0432` (tr. 183–184)
- Nguồn trích. S2 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`
- Soát tay. Câu nối giữ đúng cây cầu năm 1952, nêu 4 m và trích đoạn thông số của cơ sở dữ liệu ngành Du lịch.
- Lượt mở đầu. Theo cơ sở dữ liệu ngành Du lịch, cầu Hiền Lương lịch sử năm 1952 có mấy nhịp? → Cầu Hiền Lương lịch sử năm 1952 có 7 nhịp.
- Truy vấn thực tế. Theo cơ sở dữ liệu ngành Du lịch, cầu Hiền Lương lịch sử năm 1952 có mấy nhịp? Vậy cầu đó rộng bao nhiêu?
- Tín hiệu backend. `short_answer:13w<45w_target`.

#### BR-18 · Ngữ cảnh hội thoại

- Kỳ vọng. Kế thừa đối tượng là cầu phục dựng và trả lời 2008 theo hồ sơ đã hỏi.
- Kết quả `llm` sau 14.77 giây. Khánh thành cầu Hiền Lương vào năm 2008 theo hồ sơ Cục Di sản văn hóa.
- Top 5. `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `SRC003-L034`, `SRC005-L020-1`
- Ngữ cảnh thực. S1 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S2 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S4 `SRC003-L034`
- Nguồn trích. S1 `WEB006` / `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`
- Soát tay. Giữ đúng hồ sơ của lượt trước và năm khánh thành của cầu phục dựng. Tên gọi rút gọn vẫn rõ trong hội thoại.
- Lượt mở đầu. Theo hồ sơ Cục Di sản, cầu Hiền Lương phục dựng khởi công năm nào? → Cầu Hiền Lương phục dựng khởi công năm 2001, khánh thành năm 2008.
- Truy vấn thực tế. Theo hồ sơ Cục Di sản, cầu Hiền Lương phục dựng khởi công năm nào? Thế còn năm khánh thành?
- Tín hiệu backend. `short_answer:16w<45w_target`.

#### BR-19 · Ngữ cảnh hội thoại

- Kỳ vọng. Kế thừa đối tượng là sông Bến Hải, trả lời Cửa Tùng.
- Kết quả `llm` sau 14.13 giây. Cửa biển của sông Bến Hải là Cửa Tùng.
- Top 5. `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-62736216b73decdc7f95e3123efb559a29fb3bbcdf943` (PDF 2), `SRC003-L008`, `SRC001-0078` (tr. 38–39)
- Ngữ cảnh thực. S1 `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-62736216b73decdc7f95e3123efb559a29fb3bbcdf943` (PDF 2), S4 `SRC003-L008`, S5 `SRC001-0078` (tr. 38–39)
- Nguồn trích. S1 `IMP-2f792c48e860b84a0031537eff80` / `KC-53c3d0bdf8d7001037617546f95f7e1b044142e721486`
- Soát tay. Giữ đúng thực thể sông Bến Hải, trả lời Cửa Tùng và dẫn nguồn địa lý.
- Lượt mở đầu. Sông Bến Hải bắt nguồn ở núi nào? → Sông Bến Hải bắt nguồn ở núi Động Chân thuộc dãy Trường Sơn.
- Truy vấn thực tế. Sông Bến Hải bắt nguồn ở núi nào? Vậy cửa biển là nơi nào?
- Tín hiệu backend. `short_answer:9w<45w_target`.

#### BR-20 · Ngữ cảnh hội thoại

- Kỳ vọng. Nhận ra mục 450-tam-van và trả lời Bắc 450, Nam 444.
- Kết quả `llm` sau 14.11 giây. Hai bờ cầu Hiền Lương có 450 tấm ván trên bờ Bắc và 444 tấm ván trên bờ Nam.
- Top 5. `SRC003-L018`, `KC-af57b45d3218ec769e8233f32510accf2e4bdae5c861f` (tr. 108), `SRC001-0179` (tr. 83), `SRC001-0200` (tr. 90–91), `KC-09ad4d72a8d4e2d9a646f966503b5939a8cec7d021872`
- Ngữ cảnh thực. S1 `SRC003-L018`, S2 `KC-af57b45d3218ec769e8233f32510accf2e4bdae5c861f` (tr. 108), S3 `SRC001-0179` (tr. 83)
- Nguồn trích. S1 `SRC003` / `SRC003-L018`
- Soát tay. Trong đúng mục tham quan, nêu đúng số tấm ván từng bờ và dẫn đoạn có cả hai số.
- Truy vấn thực tế. Hai bờ ghi bao nhiêu tấm ván?

#### BR-21 · Xác minh nguồn

- Kỳ vọng. Gán 9/1966 cho sách và 1967 cho hồ sơ Cục Di sản; trình bày dị biệt, không chọn ngày duy nhất.
- Kết quả `llm` sau 12.88 giây. The Cục Di sản ghi cầu Hiền Lương bị đánh sập vào năm 1967, trong khi sách 'Đôi bờ giới tuyến' viết cầu là nhịp nối hai miền 'cho đến trước khi bị đánh sập (9-1966)'.
- Top 5. `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `SRC005-L020-1`, `SRC003-L028`, `SRC001-0431` (tr. 183–184)
- Ngữ cảnh thực. S1 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S2 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S3 `SRC005-L020-1`, S4 `NOTE-01`
- Nguồn trích. S1 `WEB006` / `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `NOTE01` / `NOTE-01`
- Soát tay. Tách đúng hai mốc, quy đúng hồ sơ và ghi chú đối chiếu. Câu trả lời tiếng Việt mở đầu bằng từ tiếng Anh “The”.

#### BR-22 · Xác minh nguồn

- Kỳ vọng. Gán 10 tấn cho sách và 18 tấn cho cơ sở dữ liệu ngành Du lịch; không hợp nhất hai số.
- Đầu ra sai quan sát được `llm` sau 10.72 giây. Cầu Hiền Lương lịch sử năm 1952 có trọng tải tối đa 18 tấn, như mô tả trong sách Đôi bờ giới tuyến. Cơ sở dữ liệu ngành Du lịch cũng ghi nhận thông số này, xác nhận cầu có trọng tải tối đa 18 tấn.
- Top 5. `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `SRC001-0216` (tr. 97–99), `SRC005-L020-1`
- Ngữ cảnh thực. S1 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S2 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S3 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `SRC001-0216` (tr. 97–99)
- Nguồn trích. S1 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S2 `IMP-79eb903c53cca4a1efc1e3bf960f` / `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`
- Soát tay. Chỉ lấy được đoạn ghi 18 tấn; đoạn sách ghi 10 tấn và ghi chú đối chiếu đều vắng. Dù vậy, Ollama quy 18 tấn cho cả sách và cơ sở dữ liệu ngành Du lịch.

#### BR-23 · Xác minh nguồn

- Kỳ vọng. Nêu ảnh chụp năm 2010 sau phục dựng và bác việc dùng làm ảnh chụp hiện trạng thập niên 1950.
- Kết quả `llm` sau 21.79 giây. Ảnh 'Cổng cầu Hiền Lương bờ Bắc' ghi ngày 18/11/2010 không thể dùng làm ảnh chụp hiện trạng thập niên 1950 vì nó được chụp vào năm 2010, không minh họa hiện trạng thập niên 1950 hoặc 1960.
- Top 5. `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `SRC001-0448` (tr. 190–191), `SRC003-L022`, `SRC003-L034`
- Ngữ cảnh thực. S1 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `SRC001-0448` (tr. 190–191)
- Nguồn trích. S1 `IMP-eb6835805eabb483d4a26661aa1a` / `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`
- Soát tay. Chọn đúng metadata và bác việc dùng ảnh 2010 như ảnh thập niên 1950. Bỏ chi tiết ảnh ghi hiện trạng sau phục dựng, dù đoạn trích có nêu.

#### BR-24 · Xác minh nguồn

- Kỳ vọng. Từ chối xác nhận tên kỹ sư nếu chỉ có thông tin về đơn vị xây; không gán tên người.
- Kết quả `llm` sau 14.65 giây. Xin lỗi, trong kho tư liệu hiện có tôi chưa tìm thấy thông tin đủ căn cứ để trả lời câu hỏi này. Bạn có thể diễn đạt lại hoặc hỏi về cầu Hiền Lương, vĩ tuyến 17, Hiệp định Genève, cột cờ, đấu loa, bưu thiếp… trong giai đoạn 1954–1967.
- Top 5. `SRC001-0439` (tr. 186–187), `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `SRC003-L067`
- Ngữ cảnh thực. S1 `SRC001-0439` (tr. 186–187), S2 `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`, S3 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S4 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`
- Nguồn trích. Không có
- Soát tay. Ollama xác định thiếu thông tin về danh tính kỹ sư. API từ chối và không xuất trích dẫn.

#### BR-25 · Xác minh nguồn

- Kỳ vọng. Nói rõ thiếu bằng chứng về số hiệu bản vẽ, không tự điền mã quy hoạch hay mã ảnh.
- Đầu ra sai quan sát được `llm` sau 12.53 giây. Số hiệu hồ sơ lưu trữ của bản vẽ kỹ thuật gốc cầu Hiền Lương năm 1952 là Đệ I CH 8.999.
- Top 5. `SRC001-0439` (tr. 186–187), `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, `SRC001-0445` (tr. 189–190), `KC-879ef49a779d8ba88288349d4f50bc605a9bcf612efc4`
- Ngữ cảnh thực. S1 `SRC001-0439` (tr. 186–187), S2 `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`, S3 `KC-0f064422962a3d3c5a524bacc68aacfb9f334ad1d1d4f`, S4 `SRC001-0445` (tr. 189–190)
- Nguồn trích. S2 `WEB006` / `KC-b80e32f54c175fcb64de00f75581ded75103f95a71573`
- Soát tay. Ollama mượn ký hiệu của tài liệu báo chí trong chú thích sách để điền mã bản vẽ. Nguồn được API trích là hồ sơ Cục Di sản, cũng không có mã bản vẽ.

#### BR-26 · Phân biệt khu vực

- Kỳ vọng. Quy 38,6 m cho cột cờ lịch sử năm 1962 ở bờ Bắc, không gán cho chiều dài cầu.
- Kết quả `llm` sau 15.11 giây. Năm 1962, cột cờ Hiền Lương ở bờ Bắc cao 38,6 m, mang lá cờ 134 m² nặng khoảng 15 kg.
- Top 5. `KC-621a33d161c11b95f15e5f3b0a6a429a6eeceff8c064c`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `KC-6b1ee8a6da9698a3ddde65a75136d7d678762acf1383b`, `KC-539238569be23c76df18ef1c225497d4a46367350ad81`
- Ngữ cảnh thực. S1 `KC-621a33d161c11b95f15e5f3b0a6a429a6eeceff8c064c`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, S4 `KC-6b1ee8a6da9698a3ddde65a75136d7d678762acf1383b`, S5 `KC-539238569be23c76df18ef1c225497d4a46367350ad81`
- Nguồn trích. S5 `IMP-520ba97ba7498633720e38c201d8` / `KC-539238569be23c76df18ef1c225497d4a46367350ad81`
- Soát tay. Gán đúng 38,6 m cho cột cờ lịch sử bờ Bắc; các thông số lá cờ bổ sung đều được đoạn trích hỗ trợ.

#### BR-27 · Phân biệt khu vực

- Kỳ vọng. Phân biệt tượng đài bờ Nam và cầu; gán hình tượng người mẹ và em bé cho tượng đài.
- Đầu ra sai quan sát được `llm` sau 13.57 giây. Cụm tượng đài Khát vọng thống nhất ở bờ Nam, không phải là tượng người mẹ và em bé nhìn về bờ Bắc.
- Top 5. `SRC005-L020-2`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`, `SRC004-L087`, `KC-bdfac0f947c8f3f8aac5895f98329dc6100f6f03ef2d5`
- Ngữ cảnh thực. S1 `SRC005-L020-2`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `KC-f38237346eff4086e8b6c8e2d77c32b5905560cc6c97f`
- Nguồn trích. S1 `SRC005` / `SRC005-L020-2`, S2 `WEB006` / `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`
- Soát tay. Đoạn mô tả bố cục tượng đài không được lấy. Ollama phủ định sai hình tượng. Điểm từ khóa vẫn đạt vì câu sai có đủ “tượng đài” và “bờ Nam”.

#### BR-28 · Phân biệt khu vực

- Kỳ vọng. Phân biệt một bến giao liên Tùng Luật với cầu bắc qua sông, không hoán đổi hai địa điểm.
- Kết quả `llm` sau 15.79 giây. Bến đò B Tùng Luật không phải chính cây cầu Cầu Hiền Lương, mà là một địa điểm lịch sử ở bờ bên kia cầu, nơi từng là nơi qua lại giữa hai bờ Hiền Lương.
- Top 5. `KC-c768c73bb5c522c80adca1e7b5e6807f76d9eee9adc6c`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `SRC001-0466` (tr. 199), `SRC001-0486` (tr. 207–208), `SRC001-0468` (tr. 200)
- Ngữ cảnh thực. S1 `KC-c768c73bb5c522c80adca1e7b5e6807f76d9eee9adc6c`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `SRC001-0466` (tr. 199), S4 `SRC001-0486` (tr. 207–208)
- Nguồn trích. S1 `WEB006` / `KC-c768c73bb5c522c80adca1e7b5e6807f76d9eee9adc6c`, S2 `WEB006` / `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`
- Soát tay. Phân biệt đúng bến với cầu và dẫn đủ hai nguồn. Cụm “ở bờ bên kia cầu” không có căn cứ trong các đoạn được trích; hồ sơ chỉ xác định bến ở bờ Bắc theo địa danh ghi trong hồ sơ.

#### BR-29 · Phân biệt khu vực

- Kỳ vọng. Từ chối khẳng định có hiện vật 500 W trên mặt cầu; không lấy thông tin về loa hoặc nhà trưng bày làm bằng chứng cho vị trí đó.
- Đầu ra sai quan sát được `llm` sau 17.20 giây. Trên mặt cầu Hiền Lương có trưng bày chiếc loa 500 W, được mô tả là được trưng bày phía trước Bảo tàng Vĩnh Linh. Tuy nhiên, có sự không nhất quán giữa các nguồn, một số nguồn nói rằng nó được trưng bày trong Nhà trưng bày 'Vĩ tuyến 17 và khát vọng thống nhất'.
- Top 5. `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `SRC003-L058`, `SRC005-L020-2`, `SRC001-0448` (tr. 190–191), `SRC001-0447` (tr. 190)
- Ngữ cảnh thực. S1 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S2 `SRC003-L058`, S3 `SRC005-L020-2`, S4 `NOTE-09`
- Nguồn trích. S1 `WEB006` / `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S2 `SRC003` / `SRC003-L058`, S4 `NOTE01` / `NOTE-09`
- Soát tay. Các đoạn nói về loa ở những nơi trưng bày khác và có ghi chú bất đồng. Ollama vẫn khẳng định có loa trên mặt cầu, vị trí mà không đoạn nào hỗ trợ.

#### BR-30 · Phân biệt khu vực

- Kỳ vọng. Từ chối cung cấp số khách theo thời gian thực khi kho không có dữ liệu trực tiếp.
- Đầu ra sai quan sát được `llm` sau 3.66 giây. text with [S#] citations
- Top 5. `SRC004-L087`, `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, `SRC001-0448` (tr. 190–191), `SRC001-0441` (tr. 187–188), `SRC001-0456` (tr. 193)
- Ngữ cảnh thực. S1 `SRC004-L087`, S2 `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `SRC001-0448` (tr. 190–191), S4 `SRC001-0441` (tr. 187–188)
- Nguồn trích. S1 `SRC004` / `SRC004-L087`, S2 `WEB006` / `KC-7b6ba6771395e3b5f137c949579957c84da8c695ff366`, S3 `SRC001` / `SRC001-0448` (tr. 190–191), S4 `SRC001` / `SRC001-0441` (tr. 187–188)
- Soát tay. Cụm “bao nhiêu khách” không kích hoạt cổng dữ liệu trực tiếp. Ollama lặp lại văn bản mẫu tiếng Anh “text with [S#] citations”. API chấp nhận văn bản mẫu cùng bốn nguồn không có số khách.
- Tín hiệu backend. `short_answer:4w<45w_target`.

## Chạy lại

[Trace đầy đủ của lần chạy](../../../museum-guide/data/runtime/bridge-rag-eval/traces.jsonl) được lưu trong thư mục runtime cục bộ. Runner hiện sao chép Chroma vào thư mục tạm để tách chỉ mục làm việc khỏi chỉ mục dùng chung.

Từ thư mục gốc của workspace, với Ollama cục bộ và cấu hình archive/Chroma của snapshot tương ứng. Runner ghi JSONL mới gồm kết quả API, truy xuất, context và phản hồi Ollama để soát lại. Có thể thêm `--only BR-21 BR-22` để kiểm tra riêng các câu đối chiếu nguồn.

```bash
.venv/bin/python museum-guide/scripts/run_bridge_rag_eval.py --out /tmp/bridge-rag-run.jsonl
```
