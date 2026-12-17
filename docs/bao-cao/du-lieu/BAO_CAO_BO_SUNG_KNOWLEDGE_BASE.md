# Bổ sung Knowledge Base di tích Đôi bờ Hiền Lương – Bến Hải

Khảo sát và triển khai local ngày 24/11/2026. Kho chạy bằng SQLite, BM25 và TF-IDF ký tự, embedding multilingual E5 qua ONNX, và Chroma. Chat sử dụng Qwen2.5 3B cục bộ với các lựa chọn tiếng Việt, tiếng Anh và tiếng Trung giản thể. Dữ liệu sách và cấu hình tách đoạn hiện hành được tái sử dụng.

## Kết quả triển khai

| Dữ liệu | Trước | Sau | Tăng |
|---|---:|---:|---:|
| Nguồn trong SQLite | 35 | 52 | 17 |
| Đoạn truy xuất trong SQLite và Chroma | 683 | 731 | 48 |
| Ảnh trong SQLite | 65 | 66 | 1 |

Hai nguồn có mã sẵn được bổ sung đoạn truy xuất dưới chính mã cũ, `WEB006` và `WEB014`. Chroma hiện có 731 vector. Bản gốc `museum-guide/data/museum.db` và các JSON xuất bản được bảo toàn. Cấu hình local chọn SQLite và Chroma riêng trong `museum-guide/data/imports/five-areas/deploy/`.

## Khu 1 · Cầu Hiền Lương và sông Bến Hải

- Bản gốc có 35 nguồn, 683 đoạn truy xuất và 65 ảnh. Sau khu 1, bản SQLite triển khai có 41 nguồn, 694 đoạn và 66 ảnh. (+11) đoạn gồm cả dữ liệu bổ sung cho mã hồ sơ `WEB006` đã có. Ảnh cổng cầu năm 2010 của ChieuTimViet có giấy phép CC BY 3.0 và đã được liên kết với nguồn ảnh trong SQLite. [Hồ sơ Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [ảnh gốc và giấy phép](https://commons.wikimedia.org/wiki/File:C%E1%BB%95ng_c%E1%BA%A7u_Hi%E1%BB%81n_L%C6%B0%C6%A1ng_b%E1%BB%9D_b%E1%BA%AFc_-_panoramio_(1).jpg)
- Kiểm thử lần nạp thử đầu gồm 30 truy vấn và 30 lượt sinh. Có 8/28 câu có đáp án lấy được mục tài liệu kỳ vọng trong top 5, 17/30 đáp án và 9/30 trích dẫn đạt tiêu chí tự động. Lần chạy sau có 27/28 mục kỳ vọng trong top 5 của chat và 28/28 khi lọc cứng khu vực. Qwen đạt 7/8 đáp án, 7/8 trích dẫn và 2/2 ca từ chối trong mẫu chạy lại. Một câu tiếng Anh nhầm ngày khánh thành dù đoạn hồ sơ đúng đã xuất hiện. Xem log lần đầu tại `museum-guide/data/imports/five-areas/stage-01.json` và bản triển khai tại `museum-guide/data/imports/five-areas/deploy/stage-01.json`.
- Hồ sơ Cục Di sản ghi công trình phục dựng khởi công năm 2001, khánh thành năm 2008 và dài 183,65 m. Cây cầu lịch sử năm 1952 dài 178 m theo Cơ sở dữ liệu ngành Du lịch. Tài liệu cũ `SRC003` đưa số 182,97 m, nói đến khởi công tôn tạo cả khu năm 2003 và tái hiện hai màu sơn năm 2014. Cần giữ đối tượng và giai đoạn đi cùng số liệu khi trả lời. [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [Cơ sở dữ liệu ngành Du lịch](https://csdl.vietnamtourism.gov.vn/dest/?item=272)

## Khu 2 · Kỳ đài Hiền Lương

- Nạp 7 đoạn, SQLite đạt 43 nguồn và 701 đoạn. Hồ sơ Cục Di sản ghi phần cột 28 m. Bài của Ngô Minh ghi cột lịch sử bờ Bắc năm 1954 cao 12 m, cột tháng 7/1957 cao 34,5 m và cột năm 1962 cao 38,6 m. Mỗi số đi kèm nguồn và đối tượng. [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [Báo Quân đội nhân dân](https://www.qdnd.vn/ho-so-su-kien/dai-tuong-vo-nguyen-giap/doi-bo-hien-luong-chuyen-xua-con-nho-260570)
- Kiểm thử 30 truy vấn. Top 5 chat đạt 28/28, lọc khu đạt 28/28. Qwen đạt 7/9 đáp án, 8/9 trích dẫn và 2/2 từ chối. Log `deploy/stage-02.json`. Câu hỏi phủ nhận việc gộp số 28 m cho cột năm 1962 và một lượt hỏi vị trí bằng tiếng Anh còn lỗi.

## Khu 3 · Nhà trưng bày Vĩ tuyến 17 và khát vọng thống nhất

- Nạp 14 đoạn vào bốn chủ đề hiện có và phần chung Nhà trưng bày. Các mục về văn kiện gắn `topic-1/hiep-dinh`. Mô tả chương trình phát thanh gắn `topic-2/choi-loa`. Không gán mã hiện vật cho ảnh báo chí thiếu số kiểm kê. [Bộ Ngoại giao, hồ sơ HB4524](https://treaty.mofa.gov.vn/content/api/files/attachment/ca144995-d8b5-4cbd-a7f0-b452b8aa5726), [Phan Tuấn Dũng, Bảo tàng Lịch sử Quốc gia](https://baotanglichsuquocgia.vn/DataFiles/2020/10/News/thong%20bao%20khoa%20hoc/Phan%20Tuan%20Dung%20-%20Cuoc%20chien%20am%20thanh....pdf)
- Nhà trưng bày thuộc phân vùng bờ Bắc trong Quyết định 756 và được VOV5 mô tả ở bờ Bắc. Hồ sơ xếp hạng trên trang Cục Di sản ghi bờ Nam. Dữ liệu mới trình bày sự khác nhau theo nguồn và ghi vị trí hiện trạng cần xác nhận. Con số 53 trong hồ sơ có giá trị mô tả tại thời điểm lập hồ sơ. [Quyết định 756, PDF trang 3](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/4/756-ttg.signed.pdf#page=3), [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [VOV5](https://vovworld.vn/vi-VN/media/nha-trung-bay-vi-tuyen-17-va-khat-vong-thong-nhat-tri-an-qua-khu-gin-giu-hoa-binh-hom-nay-2236290.vov5)
- Kiểm thử 30 truy vấn. Top 5 chat đạt 27/28, lọc khu/chủ đề đạt 28/28. Qwen đạt 9/10 đáp án, 8/10 trích dẫn và 1/2 từ chối. Câu hỏi kiểm kê trong tuần này bị trả lời quá chắc từ số liệu lịch sử. Log `deploy/stage-03.json`.

## Khu 4 · Bến đò trên sông Bến Hải

- Nạp 8 đoạn. Bổ sung hồ sơ Cục Di sản và phóng sự gốc Báo Nhân Dân vào hai mã nguồn đã có, không lập thêm mã cho trang dẫn lại. Khu nghiên cứu `ben_do` ánh xạ đến phạm vi nội dung `museum/topic-3`. Các đoạn về nhiều bến mang metadata chủ đề và không gán làm bằng chứng định danh hiện vật `do-du-kich`.
- Hồ sơ phân biệt A là Cửa Tùng, B là Tùng Luật, C là Lũy, cùng các bến Thượng Đông và Dục Đức. Hồi ức đăng trên Nhân Dân là lời kể nhân chứng về bến C và các dấu tích từng thay đổi. Tọa độ bến lịch sử và điểm trên bản đồ ứng dụng cần xác nhận riêng. [Hồ sơ Cục Di sản](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [phóng sự gốc Báo Nhân Dân](https://special.nhandan.vn/di-tim-ben-do-liet-si-ben-ven-bo-Hien-Luong/index.html)
- Kiểm thử 30 truy vấn. Sau bổ sung thuật ngữ A/B/C, top 5 chat tăng từ 23/28 lên 25/28, lọc khu/chủ đề đạt 27/28. Qwen tăng từ 4/9 lên 6/9 đáp án, đạt 6/9 trích dẫn và 2/2 từ chối. Vẫn có câu Qwen gán nhầm bến A là bến C dù đã lấy được đoạn đúng, và câu tiếng Trung về bến B bị từ chối. Log `deploy/stage-04-before-ferry-aliases.json` và `deploy/stage-04.json`.

## Khu 5 · Cụm tượng đài Khát vọng thống nhất

- Nạp 6 đoạn về vị trí bờ Nam, chất liệu và bố cục nghệ thuật. Cục Di sản ghi khuôn viên 2.700 m², tượng mẹ 7,70 m, tượng con 5,50 m và chất liệu đá xanh Thanh Hóa. Cổng Du lịch và các bài ảnh giải thích hướng nhìn về bờ Bắc và hình tượng lá dừa nước. Không gán danh tính cho nhân vật biểu trưng. [Cục Di sản văn hóa](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [Cục Du lịch Quốc gia](https://csdl.vietnamtourism.gov.vn/dest/?item=272), [VOV](https://vov.vn/di-san/tham-cau-hien-luong-va-on-lai-khat-vong-thong-nhat-non-song-1043230.vov)
- Kiểm thử 30 truy vấn. Top 5 chat đạt 27/28, lọc khu đạt 27/28. Qwen đạt 8/9 đáp án, 9/9 trích dẫn và 2/2 từ chối. Log `deploy/stage-05.json`.


## Danh mục tài liệu tải và đối chiếu

Đã truy cập **21 URL duy nhất** từ 29 lượt dẫn trong tệp Markdown và theo dõi thêm 4 URL dẫn tới bản gốc hoặc ảnh được cấp phép. Hai URL Cổng Du lịch Quảng Trị thiếu chứng thư trung gian của máy chủ ở lần đầu. Đã tải thành công sau khi kiểm tra chứng thư trung gian với kho CA hệ thống. Trong 25 URL theo dõi, 24 URL lấy được nội dung, kể cả ảnh gốc. URL đính kèm Quyết định 1949 trên tên miền `www` vẫn mang trạng thái `pending_download` vì HTTP 404. Bản PDF ký số của chính quyết định đã tải được từ tên miền `www1` và được nạp.

| Tài liệu hoặc trang nguồn | Kết quả |
|---|---|
| [Di tích lịch sử Đôi bờ Hiền Lương - Bến Hải](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974) | Đã đối chiếu, có nội dung trong kho. `originals/ho-so-cuc-di-san.html` |
| [Hồ sơ Quyết định 756 trên Cổng Chính phủ](https://chinhphu.vn/?classid=2&docid=213363&pageid=27160) | Danh mục/hồ sơ dẫn đến bản gốc. `captures/quyet-dinh-756-ho-so.html` |
| [Quyết định 756/QĐ-TTg về quy hoạch Di tích Đôi bờ Hiền Lương - Bến Hải](https://datafiles.chinhphu.vn/cpp/files/vbpq/2025/4/756-ttg.signed.pdf) | Đã đối chiếu, có nội dung trong kho. `originals/756-ttg.signed.pdf` |
| [Cụm di tích Đôi bờ trên Cổng Du lịch Quốc gia](https://vietnamtourism.vn/index.php/tourism/items/2135) | Trùng nội dung, dùng bản CSDL ngành Du lịch |
| [Di tích Quốc gia đặc biệt Đôi bờ Hiền Lương - Bến Hải](https://dulich.quangtri.gov.vn/vi/ditichdoibohienluongbenhai) | Đã đối chiếu, có nội dung trong kho |
| [Bảo quản, tu bổ Di tích lịch sử quốc gia đặc biệt Đôi bờ Hiền Lương - Bến Hải](https://baochinhphu.vn/bao-quan-tu-bo-di-tich-lich-su-quoc-gia-dac-biet-doi-bo-hien-luong-ben-hai-102250414163448921.htm) | Đã đối chiếu, có nội dung trong kho. `originals/bao-dien-tu-chinh-phu-756.html` |
| [Cụm di tích lịch sử Đôi bờ cầu Hiền Lương - Bến Hải](https://csdl.vietnamtourism.gov.vn/dest/?item=272) | Đã đối chiếu, có nội dung trong kho |
| [Cầu Hiền Lương - biểu tượng cho khát vọng thống nhất non sông](https://nvsk.vnanet.vn/print/cau-hien-luong-bieu-tuong-cho-khat-vong-thong-nhat-non-song-163434.vna) | Đã đối chiếu, có nội dung trong kho |
| [Đôi bờ Hiền Lương chuyện xưa còn nhớ](https://www.qdnd.vn/ho-so-su-kien/dai-tuong-vo-nguyen-giap/doi-bo-hien-luong-chuyen-xua-con-nho-260570) | Đã đối chiếu, có nội dung trong kho |
| [Lễ thượng cờ đầu cầu Hiền Lương](https://nhandan.vn/le-thuong-co-dau-cau-hien-luong-post537024.html) | Đã đối chiếu, có nội dung trong kho |
| [Nhà trưng bày “Vĩ tuyến 17 và khát vọng thống nhất”: Tri ân quá khứ, gìn giữ hòa bình hôm nay](https://vovworld.vn/vi-VN/media/nha-trung-bay-vi-tuyen-17-va-khat-vong-thong-nhat-tri-an-qua-khu-gin-giu-hoa-binh-hom-nay-2236290.vov5) | Đã đối chiếu, có nội dung trong kho |
| [Danh mục Điều ước quốc tế, trang 191](https://treaty.mofa.gov.vn/vi-vn/tim-kiem/?page=191) | Danh mục/hồ sơ dẫn đến bản gốc |
| [Hiệp định đình chỉ chiến sự ở Việt Nam · Hồ sơ HB4524](https://treaty.mofa.gov.vn/content/api/files/attachment/ca144995-d8b5-4cbd-a7f0-b452b8aa5726) | Đã đối chiếu, có nội dung trong kho. `originals/treaty-mofa-HB4524.pdf` |
| [Bản PDF hồ sơ NB837 của Bộ Ngoại giao](https://treaty.mofa.gov.vn/content/api/files/attachment/b9015f50-2bfd-44d8-a931-999d42d52bd0) | Đối chiếu ấn bản, ngoài chỉ mục |
| [Khai mạc Triển lãm Hiệp định Giơ-ne-vơ về đình chỉ chiến sự ở Việt Nam](https://baotanglichsuquocgia.vn/vi/Articles/3090/74799/khai-mac-trien-lam-hiep-djinh-gio-ne-vo-ve-djinh-chi-chien-su-o-viet-nam-moc-son-lich-su-cua-nen-ngoai-giao-cach-mang-viet-nam.html) | Đã đối chiếu, có nội dung trong kho |
| [Cuộc chiến âm thanh bên cầu Hiền Lương lịch sử](https://baotanglichsuquocgia.vn/DataFiles/2020/10/News/thong%20bao%20khoa%20hoc/Phan%20Tuan%20Dung%20-%20Cuoc%20chien%20am%20thanh....pdf) | Đã đối chiếu, có nội dung trong kho |
| [Bến đò B Tùng Luật](https://dulich.quangtri.gov.vn/vi/tungluat) | Đã đối chiếu, có nội dung trong kho |
| [Phê duyệt dự án tu bổ, tôn tạo, chống xuống cấp Bến đò Tùng Luật](https://www.quangtri.gov.vn/tin-tuc/phe-duyet-du-an-tu-bo-ton-tao-chong-xuong-cap-di-tich-quoc-gia-dac-biet-ben-do-tung-luat-ben-do-b-xa-cua-tung) | Đã đối chiếu, có nội dung trong kho. `originals/quang-tri-ben-do-tung-luat.html` |
| [Đi tìm bến đò liệt sĩ trên Cổng Vĩnh Linh](https://vinhlinh.quangtri.gov.vn/chi-tiet/-/view-article/1/1647698331609/1742443981048) | Dẫn lại, dùng bản gốc Nhân Dân. `captures/vinh-linh-ben-do.html` |
| [Thăm cầu Hiền Lương và ôn lại khát vọng thống nhất non sông](https://vov.vn/di-san/tham-cau-hien-luong-va-on-lai-khat-vong-thong-nhat-non-song-1043230.vov) | Đã đối chiếu, có nội dung trong kho |
| [Bên cầu Hiền Lương](https://scov.gov.vn/dat-nuoc-con-nguoi/dat-nuoc-viet-nam/ben-cau-hien-luong.html) | Đã đối chiếu, có nội dung trong kho |
| [Đi tìm bến đò liệt sĩ bên ven bờ Hiền Lương](https://special.nhandan.vn/di-tim-ben-do-liet-si-ben-ven-bo-Hien-Luong/index.html) | Đã đối chiếu, có nội dung trong kho |
| [Quyết định 1949 trên máy chủ www](https://www.quangtri.gov.vn/documents/39955/0/Q%C4%90+s%E1%BB%91+1949.pdf/6b290f2b-b04e-90cd-fe61-53fb06f2be53?t=1761182635311) | HTTP 404, dùng bản ký số trên máy chủ www1 |
| [Quyết định 1949/QĐ-UBND phê duyệt tu bổ Bến đò Tùng Luật](https://www1.quangtri.gov.vn/documents/39955/0/Q%C4%90+s%E1%BB%91+1949.pdf/6b290f2b-b04e-90cd-fe61-53fb06f2be53?t=1761182635311) | Đã đối chiếu, có nội dung trong kho. `originals/qd-1949-ben-do-tung-luat.pdf` |
| [Cổng cầu Hiền Lương bờ Bắc, ảnh của ChieuTimViet](https://commons.wikimedia.org/wiki/File:C%E1%BB%95ng_c%E1%BA%A7u_Hi%E1%BB%81n_L%C6%B0%C6%A1ng_b%E1%BB%9D_b%E1%BA%AFc_-_panoramio_(1).jpg) | Đã đối chiếu, có nội dung trong kho. `originals/cong-cau-2010.jpg` |

Tệp [source_audit.json](../../../museum-guide/knowledge_base/tai_lieu_5_khu_vuc/verified/source_audit.json) lưu URL, các lượt dẫn từ Markdown, thời điểm truy cập, SHA-256, đường dẫn hồ sơ local và các mục `needs_review`. Các đường dẫn bản tải trong bảng được tính từ `museum-guide/data/imports/five-areas/`. Các bản toàn văn HTML báo chí hoặc nghiên cứu thiếu căn cứ phát hành lại được dùng để đối chiếu. Kho giữ dữ kiện diễn giải, nguồn và mốc trang thực tế. Ảnh không rõ quyền tái sử dụng được giữ ngoài chỉ mục ảnh.

### Trích xuất và chống trùng lặp

- Đã đọc toàn văn bài HTML từ bản tải, bỏ menu, footer, nội dung đăng nhập và các khối không liên quan. PDF bài Phan Tuấn Dũng có lớp văn bản. OCR Tesseract xử lý 117 trang từ bốn PDF scan, gồm 16 trang Quyết định 756, 66 trang HB4524, 29 trang NB837 và 6 trang Quyết định 1949. Đã đối chiếu trang dùng để trích dẫn với văn bản và hồ sơ phát hành. Hai PDF quyết định có chữ ký kiểm tra toàn vẹn thành công bằng `pdfsig`. Máy local chưa có chứng thư của cơ quan phát hành để xác minh chuỗi chứng thư.
- Gộp 8 lượt dẫn URL lặp trong danh mục Markdown. Hai trang ngành du lịch trùng 28 đoạn nội dung, chỉ dùng một ấn bản cho RAG. Trang Vĩnh Linh là lời dẫn tới bài Nhân Dân, dùng bài gốc dưới `WEB014`. Hai trang danh mục hồ sơ được liên kết với văn bản tương ứng. NB837 có nhiều trang OCR rất giống phần tiếng Pháp của HB4524 và được giữ ở hàng chờ đối chiếu ấn bản. Các bản hiện hữu chỉ được liên kết lại hoặc bổ sung dưới mã cũ.
- Dùng importer SQLite hiện hành ở giới hạn 900 ký tự và giữ điểm ngắt theo mục. Từng mục được gắn `area_id` và các ID tham quan hiện có trong metadata nhập. `source_id` là định danh tài liệu, `chunk_id` là định danh đoạn. URL, tác giả, cơ quan, ngày văn bản, ngày truy cập và ngôn ngữ lấy từ nguồn. `pdf_page` và `printed_page` được lưu riêng. Trường chưa xác nhận được để trống. SQLite dùng các bảng hiện có của importer và trường JSON `details` để lưu phạm vi từng mục. Một tài liệu như hồ sơ Cục Di sản có đúng một mã nguồn và có các mục thuộc nhiều khu.

### Số đoạn mới theo phạm vi

| Phạm vi nghiên cứu | Ngữ cảnh tham quan | Đoạn mới |
|---|---|---:|
| `cau_hien_luong_song_ben_hai` | `bridge` | 11 |
| `ky_dai_hien_luong` | `flag` | 7 |
| `nha_trung_bay` | `museum`, bốn chủ đề hiện có | 14 |
| `ben_do` | `museum/topic-3`; lọc riêng bằng `area_id=ben_do` | 10 |
| `tuong_dai_khat_vong_thong_nhat` | `monument` | 6 |

Bản gốc Quyết định 1949 được tìm thấy trong đợt kiểm tra URL cuối. Nạp thêm hai đoạn từ PDF trang 2 và 5 vào Bến đò và đồng bộ Chroma. Bản tin cổng tỉnh có mục riêng về thông báo và nguồn vốn. Nội dung PDF bổ sung loại dự án và lịch thực hiện theo quyết định, không dùng làm bằng chứng đã nghiệm thu. [PDF Quyết định 1949](https://www1.quangtri.gov.vn/documents/39955/0/Q%C4%90+s%E1%BB%91+1949.pdf/6b290f2b-b04e-90cd-fe61-53fb06f2be53?t=1761182635311)

## Đánh giá RAG

- Có **150 câu kiểm thử** trong `verified/01.json` đến `verified/05.json`, mỗi khu 30. Các câu bao gồm lịch sử, mốc thời gian, công trình hoặc hiện vật, ý nghĩa, liên hệ sự kiện, ngoài phạm vi và tiền đề sai. Đã chạy truy xuất cả 150 câu và lưu từng thứ hạng, nguồn, câu trả lời của mẫu tại `deploy/stage-01.json` đến `deploy/stage-05.json`. Mốc trước bổ sung dùng bản sao SQLite cũ và chỉ mục tương ứng. Chỉ số top 5 đo việc lấy trúng mục nguồn dự kiến cho câu có đáp án.
- Các báo cáo tuần tự ghi top 5 có bằng chứng **134/140** khi dùng ngữ cảnh chat và **138/140** khi lọc theo khu/chủ đề. Với **45 lượt Qwen** trong các mẫu kiểm tra sau nạp từng khu, có **37/45** đáp án, **38/45** trích dẫn và **9/10** ca ngoài phạm vi đạt tiêu chí tự động. Các chỉ số đáp án dựa trên cụm từ kỳ vọng, cần đọc câu trả lời để đánh giá chi tiết nghĩa và cách quy nguồn. Qwen được chạy đủ 30 câu ở lần nạp thử Cầu Hiền Lương; ở các lượt theo khu sau đó dùng mẫu đại diện vi/en/zh cho bước sinh.
- Đã bổ sung kiểm tra năm trong các đoạn thật sự được trích dẫn, giúp chặn một câu trả lời dùng mốc từ đoạn khác nhưng dẫn nhầm hồ sơ. Với câu hỏi kiểm kê hoặc dữ liệu tham quan theo thời gian thực, chatbot trả lời thiếu bằng chứng vì kho này là tư liệu lịch sử. Với vị trí hiện trạng Nhà trưng bày, trả về các nguồn mô tả khác nhau cùng trạng thái thiếu bằng chứng. Các truy vấn hỏi tên bến theo mã rõ ràng có thể trích tên trực tiếp từ mục hồ sơ đã kiểm chứng. Thử nghiệm vẫn ghi nhận LLM có thể trả lời sai ngôn ngữ hoặc nhầm giai đoạn trong câu hỏi lịch sử rộng.

### Kiểm tra cuối trên cấu hình local đang dùng

- FastAPI mở kho **731 đoạn** với truy xuất hybrid. `/api/search` qua cả năm bộ lọc khu đều trả nguồn có URL và đúng metadata. Điểm cuối ảnh trả đúng SHA-256 bản JPEG. `/api/chat` trả đúng tên bến A bằng tiếng Việt, bến B bằng tiếng Trung, nêu ba nguồn và trạng thái thiếu bằng chứng về vị trí hiện trạng Nhà trưng bày. Câu hỏi số kiểm kê tuần này và một câu tiếng Anh về mốc khánh thành cầu đều nhận phản hồi thiếu bằng chứng. Chi tiết trong `deploy/api-smoke.json`.
- Chạy lại 30 truy vấn Bến đò sau khi bổ sung bản ký số và sửa cách trả lời theo mã bến. Mẫu 9 câu đạt **9/9** đáp án, **8/9** trích dẫn và **2/2** ca từ chối phù hợp. Ba lượt trong mẫu trả tên bến trực tiếp từ hồ sơ, các lượt còn lại qua Qwen hoặc cổng bằng chứng. Log `deploy/stage-04-final-retest.json`.
- Kiểm tra lại import báo **0 thay đổi** cho 19 gói nguồn. Có **0 đoạn trùng chính xác** trong các đoạn đã duyệt của đợt nhập. SQLite vượt qua `quick_check` và kiểm tra khóa ngoại. Đối chiếu từng bản ghi xác nhận bảy bảng dữ liệu lõi giữ đủ các bản ghi cũ. Bộ kiểm thử backend đạt **144/144**.

### Thông tin còn cần xác minh

- Công trình cầu năm 1952, cầu phục dựng cho di tích và cầu dùng cho giao thông là đối tượng khác nhau. Hồ sơ công khai ghi khác nhau về chiều dài và các mốc phục dựng 2001, 2003, 2008. Tải trọng cầu lịch sử năm 1952 là 18 tấn theo nguồn du lịch và TTXVN, trong khi sách `SRC001` trang in 183 ghi 10 tấn. Cần hồ sơ kỹ thuật và nghiệm thu để chốt. [Hồ sơ Cục Di sản](https://dsvh.gov.vn/di-tich-lich-su-doi-bo-hien-luong-ben-hai-2974), [TTXVN](https://nvsk.vnanet.vn/print/cau-hien-luong-bieu-tuong-cho-khat-vong-thong-nhat-non-song-163434.vna), [Bên cầu Hiền Lương](https://scov.gov.vn/dat-nuoc-con-nguoi/dat-nuoc-viet-nam/ben-cau-hien-luong.html)
- Chiều cao Kỳ đài hiện trạng cần hồ sơ đo. Giữ số 28 m theo hồ sơ mô tả và số 38,6 m theo cột lịch sử năm 1962 với căn cứ tương ứng.
- Nhà trưng bày cần xác nhận bờ hiện trạng, danh mục hiện vật, mã kiểm kê và quyền sử dụng lại ảnh. Bến đò cần xác nhận các tọa độ hiện trạng và điểm giao diện tương ứng; quyết định phê duyệt dự án chưa xác nhận thi công. Cụm tượng đài chưa có hồ sơ đủ căn cứ để xác định danh tính người mẫu hoặc ngày khánh thành cụ thể.
- Cần xác minh ấn bản NB837 với Bộ Ngoại giao. Hồ sơ HB4524, trang PDF 55, ghi lập lúc 24 giờ ngày 20/7/1954, giờ Genève. Mốc trên trang ký không được gộp với các mốc liên quan đến hội nghị hoặc tuyên bố cuối cùng.

## Mã nguồn và cách chạy lại

- `museum-guide/scripts/ingest_five_areas.py` chuẩn bị nguồn chuẩn theo mục, sao lưu trước khi nạp, nạp tăng dần, duyệt những mục đã được đối chiếu, cập nhật vector và chạy kiểm thử tuần tự.
- `app/services/document_import.py`, `app/database/import_store.py`, `app/database/repository.py` và `app/knowledge_import.py` bổ sung metadata mục, trang PDF, ngày truy cập và hỗ trợ bổ sung đoạn cho mã nguồn trùng URL chưa có đoạn.
- `app/services/retrieval_service.py`, `app/services/glossary.py`, `app/services/rag_service.py` và `app/api/chat.py` xử lý ưu tiên theo khu, thuật ngữ vi/en/zh, trích dẫn và lọc `area_id`/`topic_id`. `tests/test_knowledge_import.py` và `tests/test_rag_pipeline.py` có kiểm thử nhập, hoàn tác, API và kiểm tra bằng chứng. Các đường dẫn `app/` và `tests/` tính từ `museum-guide/backend/`.
- Chỉ đổi `DATABASE_URL` và `VECTOR_DB_PATH` trong `museum-guide/backend/.env` local. Các lệnh chạy thường lệ dùng bản kho mở rộng. Bản sao SQLite trước nạp là `deploy/baseline-backup.db`. Bản sao .env và các lô nhập nằm trong `deploy/backups/`, thuộc vùng Git bỏ qua. Giao diện, model, TTS và xác thực dùng cấu hình hiện có.

Từ thư mục gốc dự án, dùng lệnh sau để kiểm tra khả năng chạy lại trên bản đã triển khai.

```bash
.venv/bin/python museum-guide/scripts/ingest_five_areas.py 5 --check   --work museum-guide/data/imports/five-areas/deploy
```

Để dựng lại trên bản SQLite riêng, giữ bản JPEG có SHA-256 trong `source_audit.json` tại đường dẫn `originals/cong-cau-2010.jpg` và chạy lần lượt. Bỏ `--sample` để chạy bước sinh trên đủ 30 câu của từng khu. Script tạo báo cáo khu trước khi nhận khu kế tiếp.

```bash
for area in 1 2 3 4 5; do
  .venv/bin/python museum-guide/scripts/ingest_five_areas.py "$area" --sample     --work museum-guide/data/imports/five-areas/rebuild || break
done
```

Dùng `./run.sh` để phục vụ kho local đã cấu hình. Dừng FastAPI trước khi cập nhật Chroma. Khi cần quay về bản ban đầu, khôi phục hai đường dẫn cơ sở dữ liệu và chỉ mục từ bản sao cấu hình. Bản SQLite gốc vẫn có thể chạy độc lập.
