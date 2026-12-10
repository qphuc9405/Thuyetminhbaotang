# Thử nghiệm cải thiện chunking cho kho Vĩ tuyến 17

**Ngày thử nghiệm** 24/11/2026 · **Mốc** workspace local ở nhánh `feature/offline-ai-rag`, gồm các thay đổi chưa commit.

**Quyết định** Giữ cấu hình 900/150. Recursive xếp hạng tốt hơn trên bộ câu hỏi hybrid chung, nhưng cả hai ứng viên giảm độ phủ sparse và mất hai ca truy xuất đúng đoạn sự kiện. Phần đánh giá câu trả lời bên dưới cho thấy những gì mức tăng xếp hạng chuyển được thành chất lượng đầu ra.

## 1. Mã và dữ liệu làm mốc

Mốc trước là **683 đoạn đang có trong SQLite**, gồm 604 đoạn sách SRC001 từ cấu hình 900 ký tự và overlap 150, cùng 79 đoạn từ các nguồn khác. Tiếp tục dùng OCR, mục lục, nguồn và logic RAG của workspace hiện tại. Báo cáo này bổ sung hai chiến lược tách đoạn và phép thử LLM thật, bên cạnh [đánh giá cũ về kích thước và overlap](CHUNKING_EVALUATION.md).

`build_paragraphs()` làm sạch OCR và nối phần câu bị ngắt qua trang. `make_chunks()` đóng gói theo chương, tách đoạn dài theo câu và thêm phần đuôi của đoạn trước. Trần 900 có thể bị vượt khi một câu OCR quá dài, khi phần đuôi khiến đoạn tiếp theo vượt ngân sách, hoặc khi gộp đoạn ngắn sau cùng. Đo được **160/604 đoạn sách vượt 900**, dài nhất 1.669 ký tự. Đường nhập hồ sơ PDF/DOCX/TXT/Markdown/JSON dùng bộ tách riêng và ghép metadata vị trí từ hồ sơ nguồn khi đọc SQLite. [Chunker sách](../backend/app/services/chunker.py) · [Bộ tách tài liệu nhập](../backend/app/services/document_import.py) · [Metadata khi nạp đoạn](../backend/app/database/repository.py)

## 2. Đánh giá thư viện

| Thư viện | Khả năng áp dụng tại đây |
| --- | --- |
| **Chonkie** | Recursive cho phép cấu hình cấp dấu phân cách. Semantic có ngưỡng tương đồng và nhận embedding model tùy chỉnh. Có thể dùng E5 cục bộ qua adapter để giữ luồng offline. Gộp các đoạn cách quãng dễ làm mất thứ tự diễn biến và làm rộng phạm vi trang, nên thử nghiệm chỉ xét đơn vị liền nhau. Offset và token budget vẫn cần ánh xạ về trang in và hồ sơ vị trí riêng của bảo tàng. [Recursive](https://docs.chonkie.ai/oss/chunkers/recursive-chunker) · [Semantic](https://docs.chonkie.ai/oss/chunkers/semantic-chunker) · [Custom embeddings](https://docs.chonkie.ai/oss/embeddings/custom-embeddings) |
| **Docling** | `HierarchicalChunker` dựa trên phần tử tài liệu. `HybridChunker` tách/gộp theo token và có thể thêm đề mục hoặc ngữ cảnh bảng. Mô hình tài liệu có provenance với số trang vật lý. Hữu ích để nghiên cứu khâu OCR bố cục, bảng và chú thích ở một lượt riêng. Bản quét của bảo tàng có hai trang in mỗi trang PDF, nên cần kiểm tra cách đọc hai nửa và ánh xạ số trang in ngay cả khi có provenance từ Docling. [Chunking](https://docling-project.github.io/docling/concepts/chunking/) · [Mô hình tài liệu](https://docling-project.github.io/docling/reference/docling_document/) |
| **LangChain Text Splitters** | `RecursiveCharacterTextSplitter` thử lần lượt các dấu phân cách và cho cấu hình cách đếm độ dài. Có thể chuyển metadata khi tạo document, nhưng cần truyền đúng nguồn và phạm vi ở đầu vào. Cần bổ sung quy tắc mở đầu sự kiện theo ngày, ranh giới mục sách và kiểm tra provenance nếu dùng cho OCR tiếng Việt. [Hướng dẫn recursive](https://docs.langchain.com/oss/python/integrations/splitters/recursive_text_splitter) · [Tham chiếu lớp](https://reference.langchain.com/python/langchain-text-splitters/character/RecursiveCharacterTextSplitter) |

Các phép đo bên dưới dùng **nguyên mẫu cục bộ của hai thuật toán**, không cài ba thư viện và không dùng Docling để OCR lại PDF. Cách này giữ văn bản đầu vào cố định để đo ảnh hưởng của việc tách đoạn. Kết quả không phải benchmark so sánh hiệu năng package.

## 3. Thiết kế thử nghiệm

- **Recursive** giữ nguyên tiền xử lý OCR. Chặn gộp qua chương, đề mục hoặc câu bắt đầu bằng ngày đầy đủ như `Ngày 8-10-1954`. Trong đơn vị quá dài, tách lần lượt theo câu, dấu phân cách mệnh đề, khoảng trắng và ký tự. Gộp theo trần 900, mang tối đa 150 ký tự từ các đơn vị cuối nếu còn ngân sách và không qua ranh giới vừa nêu.
- **Semantic** dùng cùng giới hạn và ranh giới, thêm điểm cosine giữa hai đơn vị kề nhau bằng E5 đa ngữ cục bộ. Tách khi đoạn đã tích lũy ít nhất 300 ký tự và cosine dưới 0,78. Không áp overlap qua điểm ngắt semantic.
- Chỉ thay tách đoạn của **SRC001** trên hai bản dựng trong thư mục tạm. 79 đoạn nguồn khác giữ nguyên từng bản ghi. Mốc dùng SQLite và bản sao Chroma cục bộ. Ứng viên được dựng lại cùng bộ tạo liên kết để đo cả hệ quả lên quan hệ sự kiện. So sparse (BM25 + char-TF-IDF) và hybrid (sparse + E5, cosine chính xác trong bộ nhớ, hợp nhất RRF), tắt BGE ở cả ba cấu hình. Các số liệu xếp hạng làm tròn, thời gian truy vấn không so vì thể hiện cache embedding ở trạng thái khác nhau.
- **76 câu truy xuất** từ hai bộ hiện có, gồm 65 câu có đáp án và 11 câu không có đáp án. Đánh giá theo trang in hoặc mã đoạn kỳ vọng đối với nguồn ngoài sách. Độ phủ từ khóa chỉ tính trên đoạn top 5 đã khớp nhãn liên quan. Tập 38 câu lịch sử được lọc theo nhóm cầu, cờ, loa, khu phi quân sự, bưu thiếp, tống triệt, tổng hợp, mẩu chuyện, giai đoạn và đối chiếu nguồn. [Bộ chính](../tests/evaluation/rag_test_dataset.json) · [Bộ bổ sung](../tests/evaluation/rag_test_dataset_supplement.json) · [Cách tính chỉ số](../scripts/run_retrieval_eval.py)

## 4. Kết quả truy xuất và tách sự kiện

| Chế độ | Cấu hình | Recall@5 | Precision@5 | Hit@5 | MRR | nDCG@5 | Độ phủ từ khóa |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hybrid | 900/150 | 78,7% | 29,2% | 86,2% | 0,636 | 0,594 | 70,8% |
| Hybrid | Recursive | **84,1%** | **29,8%** | **92,3%** | 0,671 | **0,651** | **77,5%** |
| Hybrid | Semantic | 82,1% | 29,5% | 90,8% | **0,673** | 0,642 | **77,5%** |
| Sparse | 900/150 | **79,5%** | **28,3%** | **86,2%** | 0,625 | **0,606** | 68,6% |
| Sparse | Recursive | 74,4% | 24,6% | 83,1% | 0,646 | 0,585 | **70,9%** |
| Sparse | Semantic | 74,4% | 24,6% | 83,1% | **0,647** | 0,584 | **70,9%** |

- Hybrid recursive tăng **5,4 điểm % Recall@5**. Bootstrap theo cặp 10.000 lượt trên 65 câu cho khoảng 95% từ **+0,8 đến +10,8 điểm %**. Mức tăng đến từ 4 câu, 61 câu giữ nguyên. Khoảng bootstrap cho semantic là **−0,5 đến +8,5 điểm %**. Đây là độ bất định trên tập hiện có, gồm các câu có liên quan và từng dùng phát triển hệ thống.
- Trong nhóm 38 câu lịch sử, Recall@5 hybrid lần lượt là **80,5% / 83,1% / 82,2%**. Ở sparse, hai thử nghiệm đều giảm từ **79,2% xuống 73,0%**. Cả hai mất hit top 5 ở RAG-013 (bưu thiếp), RAG-026 (cột cờ 1954, tiếng Anh) và RAG-035 (đối chiếu tên Mẹ Diệm), đồng thời thêm hit ở RAG-051 (tống triệt, tiếng Trung).
- Cổng bằng chứng hybrid phân loại đúng **7/11** câu thiếu đáp án ở cả ba phương án. Tỷ lệ câu có đáp án đi qua cổng tăng từ **63/65** lên **64/65**. Đây là chỉ số của truy xuất, tách biệt với quyết định từ chối thực tế của LLM.

| Chỉ số cấu trúc sách SRC001 | 900/150 | Recursive | Semantic |
| --- | ---: | ---: | ---: |
| Số đoạn sách | 604 | 561 | 565 |
| Độ dài trung bình / dài nhất | 772 / 1.669 | 638 / 900 | 633 / 900 |
| Số đoạn qua nhiều trang in | 307 | 205 | 202 |
| Sự kiện có ít nhất một đoạn chứa chuỗi đối chiếu tại đúng trang in | 29/29 | 29/29 | 29/29 |
| Số đoạn chứa chuỗi đối chiếu của nhiều sự kiện | 7 | 3 | 3 |
| Sự kiện được gắn quan hệ tới đoạn chứa đúng chuỗi đối chiếu | 27/29 | 27/29 | 27/29 |

Cả hai ứng viên giữ đủ **77.742 đơn vị văn bản theo khoảng trắng** của OCR đã làm sạch, theo thứ tự trong từng chương. Phạm vi trang PDF/trang in phù hợp với ánh xạ hai trang in trên một trang PDF, còn vị trí bên trong đoạn OCR đã nối qua trang vẫn mang phạm vi của cả đoạn gốc. Ít sự kiện cùng nằm trong một đoạn hơn là tín hiệu tách tốt hơn. Kiểm tra này dùng chuỗi được biên soạn cho 29 sự kiện sách, chưa đánh giá mọi phát biểu lịch sử trong mỗi đoạn.

Một phép thử riêng lấy tiêu đề và ngày của 29 sự kiện làm truy vấn, chỉ chấm đúng khi top 5 có đoạn SRC001 vừa khớp trang in vừa chứa chuỗi đối chiếu. Hybrid **900/150 đạt 27/29**, recursive **25/29**, semantic **25/29**. Số câu có đoạn đúng ở hạng 1 lần lượt là **19, 17, 18**. Cả hai ứng viên mất hit của **EV21** (trụ cờ 38,6 m) và **EV29** (loa 500 W), dù văn bản còn trong kho. Đây là bài dò dựa trên sự kiện đã biên soạn, không phải tập giữ kín.

Chất lượng nối bằng chứng phụ thuộc cả bộ dựng quan hệ, vốn ưu tiên khớp năm trên trang rồi lấy tối đa hai đoạn đầu. Hai ứng viên tìm được đoạn đúng cho **EV21** nhưng mất quan hệ tới đoạn đúng của **EV19**. **EV29** vẫn thiếu quan hệ đúng chuỗi ở cả ba cấu hình, dù chuỗi có trong ít nhất một đoạn trên trang. Năm vị trí thiếu đoạn làm căn cứ trong [kiểm toán dữ liệu](../../docs/bao-cao/du-lieu/DATA_AUDIT_REPORT.md) vẫn thiếu, vì thử nghiệm chỉ chia lại dữ liệu hiện có. [Dựng quan hệ sự kiện](../scripts/build_knowledge_base.py#L166)

### Metadata và khả năng tương thích

Nạp và duyệt cùng một hồ sơ mô phỏng hai trang trên **ba bản sao SQLite riêng**. Hai ID đoạn, mã nguồn, trang in 17/18, đề mục và bộ `museum/topic-2/choi-loa` khớp ở cả ba. Đoạn xuất hiện trong phạm vi hiện vật và hai cấp cha, đồng thời không lọt vào mục cùng chủ đề `choi-son`. Luồng nhập vẫn dùng metadata của hồ sơ nguồn. Phép thử không gán giả một vị trí duy nhất cho sách SRC001 dùng chung nhiều khu.

Tái dựng tạo lại quan hệ cùng kho, nhưng lần lượt có **560** và **564** mã đoạn sách đang tồn tại được dùng lại cho nội dung khác. Nếu phát hành một biến thể, cần version hóa ID hoặc lưu ánh xạ từ ID cũ để citation đã phát hành không trỏ nhầm. Cần cập nhật quan hệ, tập đánh giá dùng ID và chỉ mục cùng một đợt phát hành trên bản làm việc riêng.

## 5. Chất lượng câu trả lời

Chạy **24 lượt** qua `RagService` và Ollama loopback với **Qwen2.5:3b**, mỗi cấu hình trả lời cùng tám câu ở chế độ hybrid. Có sáu câu có đáp án và hai câu kiểm tra từ chối. Bốn câu gắn ngữ cảnh tham quan thật từ dữ liệu đã dựng. Thứ tự chạy ba cấu hình được luân phiên theo câu. Đọc câu trả lời cùng trích dẫn, rồi đối chiếu với nhãn kỳ vọng và các chi tiết cần có. Các chỉ số tự động dưới đây đo cụm từ và vị trí nguồn, nên một ngày được nhắc đúng dạng nhưng gán sai sự kiện vẫn có thể tăng điểm cụm từ.

| Chỉ số trên cùng tám câu | 900/150 | Recursive | Semantic |
| --- | ---: | ---: | ---: |
| Điểm chi tiết theo mẫu ngày, số liệu và nơi trưng bày | 9/13 | 9/13 | 9/13 |
| Câu có đủ mọi chi tiết được chấm tự động | 3/6 | 3/6 | 3/6 |
| Trích dẫn khớp nguồn, đoạn hoặc trang kỳ vọng trên các câu có đáp án | 6/9 | 6/9 | 6/9 |
| Từ chối đúng khi kho thiếu đáp án | **2/2** | 1/2 | 1/2 |

- **RAG-001, RAG-004, RAG-018** cho cùng nội dung đúng về cầu năm 1928, cột cờ 12 m và đội sơn cầu 337 trên cả ba cấu hình. Với RAG-004, hai ứng viên trích đoạn bắt đầu và kết thúc ở trang in 188. Mốc trích đoạn trải từ 187 đến 188.
- **RAG-019** cho thấy hạn chế khi xử lý nguồn khác nhau. Cả ba chọn ngày 2/8/1967 theo SRC003, không nêu tháng 9/1966 theo sách SRC001 và không nói rõ bất đồng giữa hai nguồn. Bài viết có căn cứ cho mốc nó nêu, song không đạt nhãn của câu hỏi hướng đến sách.
- **RAG-034** cho thấy cải thiện cục bộ. Hai ứng viên nêu đúng 3/8/1954 là ngày thành lập Ủy ban Liên hiệp, còn mốc gán nhầm 13/8/1954. Cả ba vẫn bỏ Quyết định số 11/QĐ; hai ứng viên cũng bỏ ngày của Quyết định số 01.
- **RAG-048** hỏi tên kỹ sư thiết kế cầu năm 1952. Mốc từ chối đúng vì tài liệu không nêu tên. Hai ứng viên trả lời rằng người Pháp xây cầu, một thông tin liên quan nhưng không trả lời câu hỏi. Cả ba từ chối đúng câu hỏi ngoài phạm vi RAG-U02.
- **SUP-02** cho thấy cả ba nêu đường kính 1,7 m và trả lời về xe lưu động. Không cấu hình nào giải thích được khác biệt giữa vị trí bố trí ban đầu và nơi lưu giữ hoặc trưng bày về sau. Chi tiết nơi trưng bày trong thang chấm là phép thử bổ sung cho câu hỏi có thể được hiểu theo hai cách.

Mẫu sinh đáp án nhỏ, dùng một model và một lượt mỗi cấu hình. Kết quả đủ để phát hiện các trường hợp trên, chưa đủ để ước lượng mức cải thiện tổng quát hay thay thế thẩm định của người biên soạn. [Bộ câu hỏi](../tests/evaluation/) · [Luồng sinh câu trả lời và kiểm tra dẫn nguồn](../backend/app/services/rag_service.py)

## 6. Quyết định và thay đổi cần chuẩn bị

**Giữ mốc 900/150.** Recursive là ứng viên đáng thử tiếp vì tăng Recall@5 hybrid và giảm số đoạn lẫn nhiều sự kiện. Hiện cả hai ứng viên vẫn kém mốc ở phép dò đúng đoạn sự kiện, giảm Recall@5 khi hệ thống dùng sparse, và trả lời sai loại thông tin ở ca thiếu bằng chứng gần chủ đề. Semantic chưa cho thêm lợi ích đủ rõ so với recursive trên bộ này. Không áp dụng nguyên mẫu vào `chunker.py` hoặc thêm dependency.

1. **Siết liên kết sự kiện trước.** Đối chiếu cả nguồn, trang in và chuỗi bằng chứng đã biên soạn. Thử trước với EV19, EV21 và EV29, đồng thời bảo toàn ngữ cảnh của các ngày liên quan. Chấm cả việc đoạn được gắn đúng và đoạn đó thực sự lên top 5.
2. **Giữ provenance tới đơn vị văn bản trước khi cắt.** Lưu phạm vi từng phần OCR trước khi nối qua trang, rồi suy lại trang từ phần thực sự vào đoạn, kể cả overlap. Dùng metadata của hồ sơ nguồn và liên kết tham quan đã duyệt. Khi tạo bộ đoạn mới, cần mã cấu hình riêng và ID hoặc ánh xạ tránh dùng lại mã cũ cho nội dung khác.
3. **Mở rộng bộ câu hỏi giữ kín trước khi phát hành.** Bổ sung câu về nhiều mốc trên cùng trang, nguồn mâu thuẫn, câu chỉ định hiện vật và câu gần chủ đề nhưng thiếu tên hoặc số liệu. Chỉ chuyển sang bộ đoạn mới khi lợi ích hybrid vẫn còn và phép thử sự kiện, sparse fallback, dẫn nguồn cùng khả năng từ chối đều đạt yêu cầu. Dựng và lập chỉ mục trên bản làm việc riêng để có đường quay về phiên bản cũ.

Phép thử và bản sao nằm ở `/tmp/museum_chunk_bench/` trong phiên local, gồm `experiment.py`, `check_events.py`, `check_metadata.py`, `check_provenance.py`, sáu tệp kết quả truy xuất, `event-retrieval.json` và `qa.jsonl`. Chỉ báo cáo này được thêm vào workspace. Đã so SHA-256 và đích liên kết trước/sau cho SQLite, JSON, Chroma và tài liệu local. Nội dung và cấu hình giao diện giữ nguyên.
