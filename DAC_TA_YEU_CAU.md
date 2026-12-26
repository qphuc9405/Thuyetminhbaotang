# ĐẶC TẢ YÊU CẦU – VĨ TUYẾN 17 · DI SẢN SỐ

**Phiên bản:** 2.4 · **Ngày cập nhật:** 26/12/2026 (bản 2.3: 24/12/2026; bản 2.2: 23/12/2026; bản 2.1: 20/12/2026; bản 2.0: 19/12/2026; bản 1.0: 11/11/2026)

**Tên đề tài:** Hệ thống tham quan bảo tàng số và trợ lý thuyết minh đa ngôn ngữ về di tích Đôi bờ Hiền Lương – Bến Hải, Vĩ tuyến 17.

Mã US, FR, NFR dùng chung với [README.md](README.md). README trình bày ngắn gọn; tài liệu này mô tả chi tiết và nêu tiêu chí nghiệm thu.

## Mục lục

1. [Giới thiệu](#1-giới-thiệu)
2. [Người dùng và user story](#2-người-dùng-và-user-story)
3. [Phạm vi](#3-phạm-vi)
4. [Yêu cầu chức năng](#4-yêu-cầu-chức-năng)
5. [Quy tắc nghiệp vụ](#5-quy-tắc-nghiệp-vụ)
6. [Luồng sử dụng chính](#6-luồng-sử-dụng-chính)
7. [Yêu cầu phi chức năng](#7-yêu-cầu-phi-chức-năng)
8. [Kiến trúc và công nghệ](#8-kiến-trúc-và-công-nghệ)
9. [Yêu cầu dữ liệu](#9-yêu-cầu-dữ-liệu)
10. [API chính](#10-api-chính)
11. [Kiểm thử và nghiệm thu](#11-kiểm-thử-và-nghiệm-thu)
12. [Giới hạn và việc còn lại](#12-giới-hạn-và-việc-còn-lại)
13. [Lịch sử thay đổi](#13-lịch-sử-thay-đổi)

## 1. Giới thiệu

### 1.1. Bài toán

Tư liệu về giới tuyến Hiền Lương – Bến Hải gồm sách scan, ảnh, bài viết và văn kiện, khó tra cứu và khó chuyển thành một chuyến tham quan có lời kể. Hệ thống tổ chức tư liệu đó thành bản đồ, địa điểm, câu chuyện và hiện vật để khách đọc, nghe, xem ảnh và hỏi đáp có dẫn nguồn.

### 1.2. Mục tiêu

- Cho khách khám phá 6 địa điểm của khu di tích từ một bản đồ.
- Thuyết minh bằng chữ và giọng đọc, bằng tiếng Việt, Anh, Trung.
- Trả lời câu hỏi dựa trên kho tư liệu, có nguồn để kiểm tra.
- Mô phỏng quy trình đặt vé, vào tham quan và soát vé.
- Cung cấp công cụ quản trị tài khoản, vé và nội dung.

### 1.3. Căn cứ lập tài liệu

Tài liệu mô tả sản phẩm theo mã nguồn và dữ liệu trong repo ngày 19/12/2026. Đây không phải đề bài gốc hay văn bản đã được giảng viên hoặc bảo tàng phê duyệt. Nếu có đề bài chính thức, đề bài đó được ưu tiên.

### 1.4. Thuật ngữ

| Thuật ngữ | Ý nghĩa |
|---|---|
| Khu, địa điểm | Một trong 6 điểm tham quan trên bản đồ |
| Gian | Một chủ đề trong Nhà trưng bày |
| Đơn vé | Một lần đặt vé, gồm từ 1 đến 10 vé |
| Lượt tham quan | Quyền vào bảo tàng số trong một khoảng thời gian; mỗi vé đã thanh toán cho một lượt |
| Hành trình | Danh sách khu khách đã mở kể từ lần vào hoặc tải lại trang gần nhất |
| RAG | Tìm tư liệu liên quan trước, rồi đưa cho mô hình AI viết câu trả lời |

## 2. Người dùng và user story

| Vai trò | Quyền |
|---|---|
| Chưa đăng nhập | Đăng ký, đăng nhập |
| Khách tham quan | Đặt vé, xem hồ sơ; vào bảo tàng số khi có lượt hợp lệ |
| Quản trị viên | Dùng trang quản trị; vào bảo tàng số không cần vé. Tối đa 2 tài khoản |

| Mã | Vai trò | Tôi muốn | Để |
|---|---|---|---|
| US-01 | Khách tham quan | chọn địa điểm trên bản đồ | biết khu di tích có gì và tự chọn đường đi |
| US-02 | Khách tham quan | đọc câu chuyện, xem dòng thời gian và ảnh tư liệu | hiểu bối cảnh lịch sử của từng nơi |
| US-03 | Khách tham quan | nghe thuyết minh bằng giọng đọc | theo dõi nội dung mà không phải đọc hết chữ |
| US-04 | Khách tham quan | đặt câu hỏi cho trợ lý bằng chữ hoặc giọng nói | được giải đáp ngay điều mình thắc mắc |
| US-05 | Học sinh, người tìm hiểu lịch sử | xem nguồn của câu trả lời | kiểm tra lại và trích dẫn |
| US-06 | Khách quốc tế | dùng giao diện tiếng Anh hoặc tiếng Trung | tham quan mà không cần biết tiếng Việt |
| US-07 | Khách có tài khoản | đặt vé và thanh toán thử bằng QR | có lượt vào tham quan |
| US-08 | Khách có tài khoản | xem thời gian và số lượt còn lại | chủ động sắp xếp chuyến tham quan |
| US-09 | Quản trị viên | quản lý tài khoản, đơn vé và soát vé | vận hành việc đón khách |
| US-10 | Quản trị viên | cập nhật nội dung và xem phản hồi về trợ lý | cải thiện chất lượng thuyết minh |
| US-11 | Khách tham quan | hỏi "bảo tàng có gì về …", "… nằm ở đâu" | được đưa tới đúng hiện vật bằng một nút bấm |
| US-12 | Khách chưa biết nên xem gì | nói điều mình quan tâm, ví dụ "tôi thích chuyện về các mẹ, các chị thời chiến" | được gợi ý những mục phù hợp |

## 3. Phạm vi

### 3.1. Trong phạm vi

| Địa điểm | Đường dẫn | Nội dung |
|---|---|---|
| Cầu Hiền Lương | `#bridge` | Câu chuyện, dòng thời gian, ảnh |
| Nhà trưng bày Vĩ tuyến 17 | `#museum` | Tổng quan và 4 gian theo chủ đề |
| Kỳ đài Hiền Lương | `#flag` | Câu chuyện, dòng thời gian, ảnh |
| Tượng đài Khát vọng thống nhất | `#monument` | Giới thiệu, điểm nổi bật, ảnh |
| Nhà Liên hợp | `#union` | Giới thiệu, điểm nổi bật, ảnh |
| Đồn Công an Hiền Lương | `#donbienphong` | Giới thiệu, điểm nổi bật, ảnh |

Bốn gian của Nhà trưng bày:

| Gian | Chủ đề | Số mục |
|---|---|---:|
| 1 | Hiệp định Giơ-ne-vơ và giới tuyến quân sự tạm thời | 5 |
| 2 | Bảo vệ đầu cầu Vĩnh Linh và những cuộc đấu tranh không tiếng súng | 10 |
| 3 | Cuộc đấu tranh kiên cường của nhân dân bờ Nam | 7 |
| 4 | Vĩ tuyến 17 sau năm 1972 và ngày toàn thắng | 5 |

Nguồn cốt lõi là sách *Đôi bờ giới tuyến (1954–1967)* của TS. Hoàng Chí Hiếu. Nội dung ngoài giai đoạn này phải dẫn nguồn bổ sung riêng.

### 3.2. Ngoài phạm vi

- Thu tiền thật (cổng VNPAY chỉ dùng môi trường Sandbox).
- Định vị GPS, thực tế ảo, mô hình 3D xoay được.
- Nhận diện ảnh do khách gửi lên.
- Danh mục hiện vật chính thức: các mục trong gian là đơn vị nội dung số, chưa được bảo tàng xác nhận.

## 4. Yêu cầu chức năng

Các yêu cầu dưới đây đều đã có trong mã nguồn. Mức độ kiểm chứng được nêu ở [mục 11](#11-kiểm-thử-và-nghiệm-thu).

### 4.1. Tham quan

**FR-01. Bản đồ và điều hướng** (US-01)

- FR-01.1: Bản đồ hiện 6 địa điểm; có danh sách lộ trình lọc theo Tất cả, Bờ Bắc, Bờ Nam.
- FR-01.2: Chọn địa điểm trên bản đồ hoặc danh sách đều mở đúng trang.
- FR-01.3: Mở trực tiếp bằng đường dẫn, nút Back/Forward và nút quay lại bản đồ đều đưa tới đúng nơi.
- FR-01.4: Có nút toàn màn hình, chia sẻ, sao chép liên kết, bật/tắt tiếng và đổi ngôn ngữ.
- FR-01.5: Trước khi vào bản đồ có màn chào và video giới thiệu; khách có thể bỏ qua và xem lại.

**FR-02. Nội dung địa điểm** (US-02)

- FR-02.1: Mỗi địa điểm có phần giới thiệu, ảnh và nguồn tham khảo.
- FR-02.2: Cầu và Kỳ đài có ba mục: câu chuyện, dòng thời gian, ảnh. Chọn một mục thì nội dung và thuyết minh đổi theo.
- FR-02.3: Bài dài hiển thị phần đầu, có nút đọc tiếp và thu gọn.
- FR-02.4: Cuối trang gợi ý điểm tham quan tiếp theo.

**FR-03. Nhà trưng bày** (US-02)

- FR-03.1: Có bước Tổng quan và 4 gian; mỗi gian liệt kê các hiện vật của gian.
- FR-03.2: Mỗi hiện vật có tên, lời kể, nguồn và ảnh nếu có; mục thiếu tư liệu hiện nhãn "Cần bổ sung nguồn".
- FR-03.3: Dùng phím mũi tên trái/phải để đổi hiện vật, Esc để về Tổng quan.
- FR-03.4: Mỗi gian và hiện vật có đường dẫn riêng, dạng `#museum/topic-2/choi-loa`.

**FR-04. Xem ảnh** (US-02)

- FR-04.1: Phóng to ảnh, chuyển ảnh trước/sau và đóng.
- FR-04.2: Ảnh có chú thích; phân biệt ảnh tư liệu với ảnh hiện nay.

**FR-05. Thuyết minh** (US-03)

- FR-05.1: Phát, tạm dừng, tua và tắt tiếng.
- FR-05.2: Mỗi thời điểm chỉ có một giọng đọc; đổi nội dung, đổi ngôn ngữ hoặc rời khu thì dừng giọng cũ.
- FR-05.3: Mỗi khu có nhân vật hướng dẫn, giọng nam hoặc nữ theo nhân vật.
- FR-05.4: Nếu trình duyệt chặn tự phát, hiện lời nhắc chạm để nghe.
- FR-05.5: Nếu phải dùng giọng của trình duyệt hoặc không phát được, hiện thông báo và nút thử lại.

### 4.2. Trợ lý AI

**FR-06. Đặt câu hỏi** (US-04)

- FR-06.1: Nhận câu hỏi bằng chữ, tối đa 800 ký tự trên giao diện.
- FR-06.2: Nhận câu hỏi bằng micro nếu trình duyệt hỗ trợ nhận dạng giọng nói.
- FR-06.3: Có câu hỏi gợi ý theo địa điểm hoặc gian đang xem.
- FR-06.4: Câu hỏi được gửi kèm khu, gian và hiện vật đang mở để trợ lý hiểu "cái này", "ở đây".
- FR-06.5: Trợ lý hiểu câu hỏi nối tiếp trong cùng một khu.

**FR-07. Trả lời có nguồn** (US-04, US-05)

- FR-07.1: Tìm tư liệu liên quan trước khi trả lời.
- FR-07.2: Câu trả lời hiện dần, kèm nguồn và ảnh liên quan; nguồn sách có số trang khi tư liệu có.
- FR-07.3: Khi không đủ căn cứ, trợ lý nói rõ là không đủ tư liệu thay vì suy đoán.
- FR-07.4: Hệ thống kiểm tra nhãn nguồn và các con số trong câu trả lời so với tư liệu trước khi đưa ra bản chính thức.
- FR-07.5: Khi mô hình AI lỗi hoặc hết hạn mức, hiện các đoạn tư liệu tìm được và nút thử lại.
- FR-07.6: Có thể nghe câu trả lời hoặc bật tự đọc.

**FR-08. Đa ngôn ngữ** (US-06)

- FR-08.1: Lần đầu vào, khách chọn tiếng Việt, Anh hoặc Trung; lựa chọn được ghi nhớ.
- FR-08.2: Ngôn ngữ áp dụng cho giao diện, nội dung, giọng đọc và câu trả lời của trợ lý.
- FR-08.3: Nội dung chưa có bản dịch thì hiện tiếng Việt.
- FR-08.4: Trang vé, hồ sơ và quản trị hiện chỉ có tiếng Việt.

**FR-16. Hỏi về bảo tàng và chỉ đường** (US-11, US-12)

- FR-16.1: Trợ lý nhận ra câu hỏi về bảo tàng: giới thiệu chung, lộ trình, có gì, ở đâu, gợi ý theo sở thích.
- FR-16.2: Các câu này được trả lời từ danh mục 6 khu, 4 gian, 27 mục, kèm nút mở đúng mục.
- FR-16.3: Câu hỏi lịch sử có nhắc tới một mục trưng bày cũng được kèm nút tới mục đó.

**FR-17. Lịch sử trò chuyện và lịch sử tham quan** (US-04, US-07)

- FR-17.1: Lịch sử trò chuyện được lưu theo tài khoản; khách xem lại, mở lại để hỏi tiếp, xóa từng cuộc hoặc tất cả.
- FR-17.2: Quản trị viên không xem được lịch sử trò chuyện của khách.
- FR-17.3: Trang vé có lịch sử tham quan: giờ vào, giờ kết thúc và lý do kết thúc của từng lượt.

### 4.3. Tài khoản và vé

**FR-09. Tài khoản** (US-07)

- FR-09.1: Đăng ký bằng họ tên, email, mật khẩu từ 10 ký tự; email không trùng.
- FR-09.2: Đăng nhập, đăng xuất; phiên đăng nhập kéo dài tối đa 12 giờ.
- FR-09.3: Xem thông tin cá nhân, đổi tên hiển thị và đổi mật khẩu (yêu cầu mật khẩu hiện tại, mật khẩu mới 10–128 ký tự, tự thu hồi các phiên đăng nhập khác).

**FR-10. Đặt vé và thanh toán QR** (US-07)

- FR-10.1: Chọn ngày, loại vé (người lớn, học sinh – sinh viên, người cao tuổi, trẻ dưới 6 tuổi) và số lượng.
- FR-10.2: Tạo mã QR thanh toán; quét bằng camera, hoặc mở trang thanh toán thử.
- FR-10.3: Xem danh sách đơn và trạng thái; hủy đơn đang chờ thanh toán.
- FR-10.4: Đơn đã thanh toán có mã QR soát vé, khác với mã QR thanh toán.
- FR-10.5: Khi có khóa VNPAY, đơn có tiền chỉ được thanh toán qua VNPAY: mã QR chứa link thanh toán đã ký HMAC-SHA512, hiệu lực 15 phút; đơn chỉ chuyển sang đã thanh toán khi chữ ký, mã đơn và số tiền trong kết quả VNPAY đều khớp; kết quả gửi lại nhiều lần chỉ xác nhận một lần.

**FR-11. Kiểm soát lượt tham quan** (US-07, US-08)

- FR-11.1: Khách chỉ vào được bảo tàng số khi đã đăng nhập và có lượt hợp lệ trong ngày.
- FR-11.2: Thời gian tính từ lúc vào bảo tàng, không tính từ lúc thanh toán.
- FR-11.3: Máy chủ kiểm tra quyền này với cả API nội dung, trợ lý, ảnh và giọng đọc.

**FR-12. Theo dõi lượt** (US-08)

- FR-12.1: Hiện thời gian còn lại, số lượt đã dùng và số lượt còn trong ngày.
- FR-12.2: Khách bật hoặc tắt tự dùng lượt kế tiếp (mặc định bật).
- FR-12.3: Hết giờ thì dùng lượt kế tiếp nếu đang bật và còn lượt; nếu không thì chuyển về trang vé.
- FR-12.4: Ghi nhận số khu đã mở trên tổng số 6 khu.

### 4.4. Quản trị

**FR-13. Vận hành** (US-09)

- FR-13.1: Trang tổng quan có số tài khoản khách, đơn vé, lượt đang chạy, lượt soát tại cửa và tổng tiền mô phỏng.
- FR-13.2: Tìm, tạo, khóa và mở khóa tài khoản khách; tạo tài khoản quản trị trong giới hạn 2 tài khoản.
- FR-13.3: Lọc đơn theo ngày, trạng thái, mã đơn hoặc email; hủy đơn đang chờ thanh toán.
- FR-13.4: Xem các lượt đang tham quan và kết thúc một lượt.
- FR-13.5: Soát vé bằng cách nhập mã hoặc quét QR.

**FR-14. Cấu hình và nhật ký** (US-09)

- FR-14.1: Đổi giá từng loại vé và thời lượng mỗi lượt, từ 1 đến 60 phút.
- FR-14.2: Ghi nhật ký khi tạo, khóa hoặc mở khóa tài khoản, kết thúc lượt, hủy đơn và đổi cấu hình.

**FR-15. Nội dung và phản hồi** (US-10)

- FR-15.1: Khách đánh giá câu trả lời là hữu ích hoặc chưa hữu ích.
- FR-15.2: Quản trị viên xem các câu trả lời bị đánh giá chưa hữu ích.
- FR-15.3: Thêm, sửa, xóa, xuất bản hoặc ẩn nội dung bổ sung theo khu.
- FR-15.4: Nội dung lịch sử và hiện vật chỉ xuất bản được khi gắn với đoạn tư liệu đã xác minh và thuộc khu đó.
- FR-15.5: In mã QR cho 6 địa điểm và từng hiện vật để đặt tại hiện trường, quét vào là mở đúng nơi.

## 5. Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| BR-01 | Mỗi đơn có từ 1 đến 10 vé, đặt cho hôm nay hoặc tối đa 90 ngày tới |
| BR-02 | Giá mặc định: người lớn 30.000 ₫; học sinh – sinh viên và người cao tuổi 15.000 ₫; trẻ dưới 6 tuổi miễn phí |
| BR-03 | Mỗi vé đã thanh toán cho một lượt, mặc định 300 giây |
| BR-04 | Lượt chưa dùng chỉ có giá trị trong ngày đã đặt, theo giờ Việt Nam |
| BR-05 | Lượt đã bắt đầu được dùng hết thời gian, kể cả khi qua nửa đêm |
| BR-06 | Tải lại trang hoặc mở nhiều tab không làm trừ thêm lượt hay gia hạn thời gian |
| BR-07 | Chỉ hủy được đơn đang chờ thanh toán |
| BR-08 | Mỗi đơn chỉ soát tại cửa được một lần, đúng ngày đã đặt; soát vé không trừ lượt tham quan trực tuyến |
| BR-09 | Đổi giá hoặc thời lượng chỉ áp dụng cho đơn mới |
| BR-10 | Khóa tài khoản sẽ kết thúc lượt đang chạy; không khóa được tài khoản quản trị |
| BR-11 | Không thu tiền thật: đơn có tiền được trả qua VNPAY Sandbox; máy chưa có khóa VNPAY thì dùng thanh toán mô phỏng |
| BR-12 | Đơn chỉ được ghi nhận đã thanh toán khi kết quả VNPAY đúng chữ ký, đúng mã đơn và đúng số tiền; nhận kết quả nhiều lần vẫn chỉ ghi nhận một lần |

Trạng thái của đơn vé:

```text
Chờ thanh toán ──thanh toán──→ Đã thanh toán ──soát tại cửa──→ Đã soát
       └─────────hủy─────────→ Đã hủy
```

## 6. Luồng sử dụng chính

### 6.1. Đặt vé và vào tham quan (FR-09 đến FR-12)

1. Khách đăng ký hoặc đăng nhập.
2. Khách chọn ngày, loại vé, số lượng; hệ thống tạo đơn chờ thanh toán.
3. Khách quét QR thanh toán thử; đơn chuyển sang đã thanh toán.
4. Khách vào bảo tàng; hệ thống trừ một lượt và bắt đầu đếm giờ.
5. Khách xem màn chào, rồi chọn địa điểm trên bản đồ.

Trường hợp khác:

- Chưa đăng nhập: chuyển tới trang đăng nhập, xong thì quay lại trang đang mở.
- Không có lượt hợp lệ: chuyển tới trang vé kèm lý do.
- Hết giờ: xử lý theo FR-12.3.

### 6.2. Hỏi trợ lý (FR-06, FR-07)

1. Khách nhập câu hỏi hoặc chọn câu gợi ý.
2. Hệ thống tìm tư liệu, ưu tiên phạm vi khu đang xem.
3. Nếu đủ căn cứ, mô hình viết câu trả lời; khách thấy bản nháp hiện dần.
4. Hệ thống kiểm tra nguồn và số liệu, rồi hiện bản chính thức kèm nguồn, ảnh và câu hỏi gợi ý tiếp.

Trường hợp khác:

- Không đủ căn cứ: trả lời rằng kho tư liệu chưa có thông tin.
- Mô hình lỗi: hiện đoạn tư liệu và nút thử lại.

### 6.3. Soát vé (FR-13)

1. Quản trị viên nhập mã hoặc quét QR soát vé.
2. Hệ thống hiện thông tin đơn nếu vé hợp lệ trong ngày.
3. Quản trị viên xác nhận; đơn chuyển sang đã soát.

Vé sai ngày, đã soát hoặc không tồn tại thì bị từ chối kèm lý do.

## 7. Yêu cầu phi chức năng

| Mã | Nhóm | Yêu cầu và cách đáp ứng | Tiêu chí kiểm tra |
|---|---|---|---|
| NFR-01 | Tin cậy nội dung | Câu trả lời lịch sử bám kho tư liệu, có nguồn; kiểm tra nhãn nguồn, năm và số liệu bằng code | Mẫu câu trả lời khớp nguồn được dẫn; câu ngoài kho bị từ chối |
| NFR-02 | Bảo mật tài khoản | Mật khẩu băm bằng scrypt; cookie phiên HttpOnly, SameSite=Strict; tối đa 20 lần đăng ký/đăng nhập mỗi 5 phút từ một địa chỉ IP | Vượt giới hạn trả mã 429; cơ sở dữ liệu không có mật khẩu gốc |
| NFR-03 | Phân quyền | API quản trị kiểm tra vai trò ở máy chủ; khóa API chỉ nằm trong `.env`, không đưa ra trình duyệt hay lên Git | Tài khoản khách gọi API quản trị nhận mã 403 |
| NFR-04 | Nhất quán dữ liệu | Trừ lượt trong một giao dịch PostgreSQL có khoá dòng tài khoản và câu `UPDATE` có điều kiện; ràng buộc `CHECK`, khoá ngoại | Nhiều yêu cầu cùng lúc chỉ trừ một lượt |
| NFR-05 | Chịu lỗi | AI lỗi thì trả đoạn tư liệu; giọng chính lỗi thì chuyển sang Piper, sau đó tới giọng trình duyệt; PostgreSQL lỗi thì báo rõ (HTTP 503) | Tắt từng dịch vụ, phần đọc và xem còn lại vẫn dùng được (trừ khi PostgreSQL lỗi) |
| NFR-06 | Tương thích | Dùng được trên máy tính và điện thoại; không cuộn ngang toàn trang | Kiểm tra ở 390×844, 768×1024, 1440×900, 1920×1080 |
| NFR-07 | Dễ tiếp cận | Dùng được bằng bàn phím; nút có nhãn; tôn trọng thiết lập giảm chuyển động | Đi hết luồng chính chỉ bằng bàn phím |
| NFR-08 | Hiệu năng | Mục tiêu thời gian phản hồi ≤ 3 giây (API nội dung & truy xuất RAG < 0,5 s; tạo giọng đọc & token đầu tiên của trợ lý streaming ≤ 3 s); lưu cache âm thanh và câu trả lời gần đây | Đo p50/p95 trên kho 1.007 đoạn và tải đồng thời 20 luồng đều ≤ 3 s (xem mục 11.4) |
| NFR-09 | Triển khai | Chạy bằng `run.sh` hoặc Docker Compose | Cài được trên máy mới theo README; đã build & smoke-test Docker Compose (`AC-01` đạt) |

Giới hạn kích thước yêu cầu: 20.000 byte cho API thông thường, 65.536 byte cho API tạo giọng đọc, 2 MB cho ảnh QR soát vé.

Khi triển khai công khai cần HTTPS và bật `ACCOUNT_SECURE_COOKIES=true`; camera trên điện thoại cũng yêu cầu HTTPS.

## 8. Kiến trúc và công nghệ

```text
Trình duyệt → frontend (React + TypeScript + Vite)
                └─ /mg/* → museum-guide/backend (FastAPI)
                             ├─ SQLite (kho tư liệu, chỉ đọc khi chạy) + chỉ mục vector (numpy)
                             ├─ PostgreSQL: tài khoản, phiên, đơn vé, lượt, hành trình, nhật ký,
                             │              hội thoại, phản hồi, nội dung biên tập
                             ├─ Ollama (Qwen3 4B, máy GPU thuê): sinh câu trả lời
                             ├─ Groq, Gemini: tra tư liệu, dự phòng
                             └─ TinyVoca, Piper: giọng đọc
```

| Thành phần | Mặc định | Có thể thay bằng |
|---|---|---|
| Mô hình AI | Qwen3 4B (Ollama trên máy GPU thuê, đặt qua `LLM_GPU_HOST`) viết câu trả lời; Groq `openai/gpt-oss-120b` tra tư liệu và dự phòng | Chưa đặt `LLM_GPU_HOST` thì Groq viết câu trả lời; Groq lỗi thì chuyển sang Gemini |
| Tìm kiếm | BM25 + TF-IDF ký tự + embedding `multilingual-e5-small`, gộp hạng bằng RRF | Bật thêm bước xếp hạng lại |
| Giọng đọc | TinyVoca cho tiếng Việt, Piper cho Anh/Trung và dự phòng | – |

Môi trường chạy trực tiếp: Python 3.10+, Node.js 18+, PostgreSQL 17 (`run.sh` tự bật bằng Docker nếu máy có Docker). Docker Compose dựng sẵn ba dịch vụ: web (nginx), api và PostgreSQL. Hệ thống chỉ dùng CSDL quan hệ (SQLite và PostgreSQL), không dùng CSDL NoSQL.

## 9. Yêu cầu dữ liệu

### 9.1. Kho tư liệu

Đếm từ `museum-guide/data/published/museum-guide.db` ngày 19/12/2026:

| Đối tượng | Số lượng |
|---|---:|
| Nguồn | 64 |
| Trang sách | 260 |
| Đoạn tư liệu | 1.007 |
| Ảnh | 87 |
| Sự kiện | 31 |
| Quan hệ giữa các đối tượng | 1.586 |

Trong 64 bản ghi nguồn, 46 có trạng thái đã duyệt (`reviewed_verified`, không còn nguồn `pending_review`); 18 bản ghi còn lại là các nguồn ảnh/bài báo thứ cấp đã được nạp vào chỉ mục với ghi chú mức xác minh riêng. Toàn bộ 1.007/1.007 đoạn tư liệu đã đủ điều kiện nạp vào chỉ mục truy xuất. Số đoạn mà máy chủ báo ở `/api/health` có thể khác nếu máy đó dùng kho riêng qua `DATABASE_URL`.

Nội dung hiển thị lấy từ `museum-guide/knowledge_base/zones.json`: Cầu có 4 câu chuyện và 10 mốc, Kỳ đài có 4 câu chuyện và 7 mốc, Nhà trưng bày có 27 mục. Cả 27/27 mục đều đã có nguồn dẫn xác minh trong kho tư liệu (0 mục thiếu nguồn).

### 9.2. Dữ liệu nghiệp vụ (PostgreSQL)

Lược đồ khai báo bằng SQLAlchemy trong `museum-guide/backend/app/database/visitor_models.py`, tạo tự động khi backend khởi động. Khi chạy thử không khai báo `OPERATIONS_DATABASE_URL`, cùng lược đồ được tạo trên tệp SQLite.

| Bảng | Khoá chính | Nội dung | Khoá ngoại, ràng buộc |
|---|---|---|---|
| `accounts` | `id` | Email (duy nhất), họ tên, mật khẩu đã băm scrypt, vai trò, trạng thái khóa, tự gia hạn lượt | `CHECK role IN ('visitor','admin')` |
| `account_sessions` | `digest` | SHA-256 của cookie phiên, hạn dùng | `account_id → accounts` |
| `admin_setup_tokens` | `digest` | Mã thiết lập quản trị viên đầu tiên, dùng một lần | – |
| `ticket_prices` | `kind` | Giá hiện hành của 4 loại vé | `CHECK` loại vé, giá 0–10.000.000 |
| `app_settings` | `key` | Tham số vận hành, ví dụ thời lượng một lượt | – |
| `tickets` | `id` | Đơn vé: ngày tham quan, số khách, tổng tiền, trạng thái, mã QR soát vé, mã QR thanh toán, số lượt web đã dùng | `account_id → accounts`; `CHECK` trạng thái, `0 ≤ consumed_units ≤ quantity`; `qr_token`, `payment_token` duy nhất |
| `ticket_items` | `(ticket_id, kind)` | Số khách theo loại vé và đơn giá lúc đặt | `ticket_id → tickets` |
| `ticket_events` | `id` | Lịch sử trạng thái đơn: tạo, thanh toán, hủy, soát vé | `ticket_id → tickets` |
| `visits` | `id` | Lượt tham quan web: bắt đầu, hết hạn, lý do kết thúc | `account_id → accounts`, `ticket_id → tickets` |
| `journeys` | `id` | Hành trình tham quan của một tài khoản | `account_id → accounts` |
| `journey_zones` | `(journey_id, zone_id)` | Khu đã mở trong hành trình, mỗi khu một lần | `journey_id → journeys`; `CHECK` mã khu |
| `chat_conversations` | `id` | Cuộc trò chuyện của một tài khoản: tiêu đề, khu, ngôn ngữ, số lượt hỏi đáp; `session_id` khớp với `chat_messages` | `account_id → accounts`; `session_id` duy nhất; `CHECK turn_count ≥ 0` |
| `chat_turns` | `id` | Từng lượt hỏi đáp đã lưu, kèm nguồn, ảnh và nút điều hướng để hiển thị lại | `conversation_id → chat_conversations` |
| `admin_audit_logs` | `id` | Nhật ký thao tác quản trị | – |
| `editorial_entries`, `chat_feedback`, `chat_messages`, `narrations` | `id` / `audio_id` | Nội dung biên tập, phản hồi 👍/👎, ngữ cảnh hội thoại gửi cho LLM, bộ nhớ đệm giọng đọc | – |

Xóa một tài khoản thì phiên, đơn vé, chi tiết vé, lượt, hành trình và lịch sử trò chuyện (`chat_conversations`, `chat_turns`) của tài khoản đó bị xóa theo (`ON DELETE CASCADE`).

### 9.3. Quy tắc dữ liệu

| Mã | Quy tắc |
|---|---|
| DR-01 | Giữ tư liệu gốc và bản OCR để đối chiếu; phân biệt số trang PDF với số trang in |
| DR-02 | Mỗi đoạn tư liệu có mã, nguồn và vị trí tham chiếu |
| DR-03 | Số liệu hoặc niên đại khác nhau giữa các nguồn phải được giữ riêng và ghi chú |
| DR-04 | Không ghi nhận điều chưa xác định như sự thật; mốc thiếu căn cứ ghi "vào khoảng" |
| DR-05 | Phân biệt ảnh tư liệu, ảnh hiện nay và hình minh họa |
| DR-06 | Không lưu dữ liệu tài khoản, vé trong kho tư liệu lịch sử |
| DR-07 | Sau khi đổi tư liệu phải dựng lại chỉ mục và khởi động lại máy chủ |
| DR-08 | Chỉ dùng CSDL quan hệ; dữ liệu nghiệp vụ chuẩn hóa (chi tiết vé, lịch sử trạng thái, khu đã mở tách thành bảng riêng) |

## 10. API chính

Đường dẫn tính từ máy chủ; từ trình duyệt thêm tiền tố `/mg`. Trừ `/api/health`, nhóm tài khoản, vé và quản trị (có kiểm tra quyền riêng), các API còn lại cần lượt tham quan hợp lệ khi `REQUIRE_TICKET_ACCESS=true`.

| Nhóm | API | FR |
|---|---|---|
| Hệ thống | `GET /api/health` | – |
| Nội dung | `GET /api/zones/{zone_id}`, `/api/images`, `/api/anecdotes`, `/api/timeline`, `/api/sources` | FR-02 đến FR-04 |
| Nội dung biên tập | `GET /api/editorial/{zone_id}` | FR-15 |
| Giọng đọc | `POST /api/narration/generate`, `GET /api/narration/{audio_id}` | FR-05 |
| Trợ lý | `POST /api/chat`, `POST /api/chat/stream`, `POST /api/chat/feedback` | FR-06, FR-07, FR-15, FR-16 |
| Lịch sử trò chuyện | `GET /api/account/chats`, `/api/account/chats/{id}`; `POST /api/account/chats/{id}/delete`, `/api/account/chats/delete-all` | FR-17 |
| Tài khoản | `POST /api/account/register`, `/login`, `/logout`, `/password`; `GET /api/account/access`; `GET`, `PATCH /api/account/profile` | FR-09 |
| Lượt tham quan | `POST /api/account/visit/start`, `/visit/heartbeat`, `/journeys`; `PATCH /api/account/preferences`; `GET /api/account/events` | FR-11, FR-12 |
| Vé | `GET /api/tickets/offer`; `GET`, `POST /api/tickets`; `POST /api/tickets/payment/scan`; `POST /api/tickets/{id}/vnpay`, `/{id}/pay-demo`, `/{id}/cancel`; `GET /api/tickets/vnpay/ipn`, `/vnpay/return`; `GET /api/tickets/{id}/qr` | FR-10, FR-17 |
| Soát vé | `POST /api/tickets/check`, `/scan`; `GET /api/tickets/day`, `/orders` | FR-13 |
| Quản trị | `/api/admin/stats`, `/users`, `/visits`, `/orders/{id}/cancel`, `/settings`, `/audit`, `/entries`, `/feedback` | FR-13 đến FR-15 |

Ví dụ gửi câu hỏi:

```json
{
  "message": "Vì sao cầu Hiền Lương có hai màu?",
  "language": "vi",
  "session_id": "thamquan-01",
  "context": { "zone_id": "bridge" }
}
```

- `message`: từ 1 đến 2.000 ký tự ở API (giao diện giới hạn 800).
- `language`: `vi`, `en`, `zh` hoặc `auto`.
- `context`: không bắt buộc, gồm `zone_id`, `topic_id`, `item_id`.
- Kết quả có `answer`, `sources`, `images`, `confidence`, `insufficient_evidence`, `mode` và `warnings`.
- `/api/chat/stream` trả lần lượt các sự kiện `status`, `delta`, `reset`, `done` hoặc `error`; chỉ nội dung trong `done` là câu trả lời chính thức.

## 11. Kiểm thử và nghiệm thu

### 11.1. Kết quả kiểm thử tự động (26/12/2026)

| Hạng mục | Kết quả |
|---|---|
| Test frontend (Vitest) | 161/161 đạt (26/12/2026) |
| Test backend (pytest) | 496/496 đạt, chạy trên PostgreSQL 17 (26/12/2026) |
| Build frontend (`npm run build`) | Thành công (đã kiểm tra ngày 19/12/2026, mã frontend không đổi) |

Ngày 19/12/2026, test `test_booking_demo_payment_qr_scan_and_atomic_admission` từng lỗi một lần, các lần chạy sau đều đạt; vẫn nên theo dõi nguyên nhân gây không ổn định.

Phần lớn unit test mô phỏng dịch vụ AI và giọng đọc, nên chất lượng trả lời và giọng nói được kiểm chứng thêm ở mục 11.2 và 11.3.

### 11.2. Chất lượng tìm kiếm (đo lại ngày 20/12/2026 trên kho 1.007 đoạn)

Kho xuất bản `museum-guide/data/published/museum-guide.db` có **1.007 đoạn** (64 nguồn, 260 trang, 87 ảnh, 31 sự kiện). Trước khi duyệt 15 nguồn bổ sung, chỉ mục nạp **847 đoạn** (loại 160 đoạn `pending_review`); sau khi duyệt đủ 15 nguồn (cuối ngày 20/12/2026), chỉ mục nạp **toàn bộ 1.007/1.007 đoạn** bằng `intfloat/multilingual-e5-small` ONNX.

**Đo lại sau khi nạp đủ 1.007/1.007 đoạn (chế độ Hybrid, không reranker, tối ưu cho ngưỡng ≤ 3 s):**
- **Full Pipeline Gate trên bộ 200 câu (`/api/chat`, Hybrid):** **Retrieved Recall@5 = 0,865** (đạt ngưỡng ≥ 0,85), **Retrieved MRR = 0,701**, qua cổng tới LLM `182/185` (98,4%), ngữ cảnh chứa đoạn kỳ vọng `158/185` (85,4%), đủ từ khóa `165/185` (89,2%), độ trễ truy hồi trung vị **14,8 ms** (p95 **20,1 ms**).
- **Bộ 60 câu (Hybrid):** `Recall@5 = 0,668`, `Hit@5 = 0,735`, `Recall@10 = 0,770`, `Hit@10 = 0,837`, `MRR = 0,550`, độ trễ trung vị **17,8 ms** (p95 **26,6 ms**).
- **Bộ 16 câu bổ sung (Hybrid):** `Recall@5 = 0,650`, `Hit@5 = 0,750`, `Recall@10 = 0,831`, `Hit@10 = 0,938`, `MRR = 0,585`, độ trễ trung vị **14,7 ms** (p95 **22,2 ms**).
- *Giải thích biến động so với bản 847 đoạn:* 160 đoạn mới duyệt (như 5 bài báo `WEB021`–`WEB025` về màu sơn cầu Hiền Lương và toàn văn Hiệp định Genève) xếp vào top-5 cho các câu hỏi cùng chủ đề nhưng chưa nằm trong danh sách ID gold cũ của bộ 60/16 câu.

**Số liệu đối chiếu trước khi duyệt 15 nguồn (kho 683 đoạn cũ vs 847 đoạn nạp):**

| Bộ câu hỏi | Chế độ truy xuất | Kho dữ liệu | Recall@5 | Precision@5 | Hit@5 | Recall@10 | Hit@10 | MRR | Cổng từ chối | Độ trễ trung vị |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 60 câu | Sparse *(cũ)* | 683 đoạn | 0,787 | 0,278 | 0,837 | 0,838 | 0,878 | 0,609 | 0,545 | ~6 ms |
| 60 câu | Sparse | 1.007 (847 nạp) | 0,685 | 0,245 | 0,755 | 0,791 | 0,837 | 0,545 | 0,545 (6/11) | 22,7 ms |
| 60 câu | Hybrid (BM25 + TF-IDF + E5) | 1.007 (847 nạp) | 0,726 | 0,261 | 0,796 | 0,818 | 0,857 | 0,578 | 0,636 (7/11) | 14,1 ms |
| 60 câu | Hybrid + Reranker (BGE-v2-m3) | 1.007 (847 nạp) | **0,767** | **0,306** | **0,837** | **0,818** | **0,857** | **0,624** | 0,545 (6/11) | 2.469 ms |
| 16 câu bổ sung | Sparse *(cũ)* | 683 đoạn | 0,819 | 0,300 | 0,938 | – | – | 0,674 | – | – |
| 16 câu bổ sung | Sparse | 1.007 (847 nạp) | 0,819 | 0,300 | 0,938 | 0,912 | 1,000 | 0,696 | – | 9,4 ms |
| 16 câu bổ sung | Hybrid (BM25 + TF-IDF + E5) | 1.007 (847 nạp) | 0,850 | 0,325 | 0,938 | 0,988 | 1,000 | 0,638 | – | 72,3 ms |
| 16 câu bổ sung | Hybrid + Reranker (BGE-v2-m3) | 1.007 (847 nạp) | **0,931** | **0,325** | **1,000** | **0,988** | **1,000** | **0,781** | – | 2.225 ms |

**Các bộ đo bổ sung trên kho 1.007 đoạn (847 đoạn nạp):**

- **Context Recall (49 câu, ngữ cảnh thực gửi LLM):** Sparse `0,716 → 0,786` · Hybrid **`0,777 → 0,820`** · Hybrid + Reranker **`0,798 → 0,810`** (kho 683 cũ: `0,777 → 0,850`).
- **Bộ 200 câu thuyết minh (`rag_q200_dataset.json`, chế độ Hybrid):** truy xuất theo phạm vi khu/gian/hiện vật (`pipeline`) đạt **Recall@5 = 0,854** (đạt ngưỡng ≥ 0,85), **Recall@10 = 0,941**, **Hit@5 = 0,881**, **Hit@10 = 0,946**, **MRR = 0,658** (cao hơn rõ rệt so với tìm toàn kho `global`: Recall@5 = 0,765, Hit@5 = 0,778). Theo ngôn ngữ (`pipeline` Recall@5 / Hit@5): VI `0,884 / 0,915`, ZH `0,821 / 0,821`, EN `0,750 / 0,786`.
- **Full Pipeline Gate trên bộ 200 câu (`/api/chat`, Hybrid):** **Retrieved Recall@5 = 0,914**, **Retrieved MRR = 0,739**, câu trả lời được qua cổng tới LLM `184/185` (99,5%), ngữ cảnh chứa đoạn kỳ vọng `166/185` (89,7%), chứa đủ từ khóa `171/185` (92,4%), câu ngoài kho bị chặn trước LLM `9/15` (60%).
- **Truy xuất ảnh (87 ảnh):** `ImageIndex` đạt **Hit@1 = 1,000**, **Hit@3 = 1,000**, **MRR@5 = 1,000** (16/16); pipeline chọn ảnh chat đạt **5/5 (1,000)**.

Mục tiêu từng đặt là Recall@5 ≥ 0,85 và Hit@5 ≥ 0,90: bộ 16 câu bổ sung đạt cả hai ở Hybrid + Reranker, bộ 200 câu đạt Recall@5, còn bộ 60 câu vẫn dưới ngưỡng do các đoạn nguồn mới bổ sung cạnh tranh từ khóa với sách `SRC001`. Chi tiết xem [RAG_EVALUATION_REPORT.md](museum-guide/docs/RAG_EVALUATION_REPORT.md).

### 11.3. Tiêu chí và kết quả nghiệm thu thủ công (chạy lại ngày 23/12/2026)

Chạy lại trên cấu hình hiện hành: Chromium thật nối FastAPI qua Vite proxy, CSDL PostgreSQL 17 riêng cho lần thử, kho 1.032 đoạn trên máy phát triển, TTS thật (TinyVoca + Piper) và LLM thật. Lúc chạy, máy GPU thuê không kết nối được nên câu trả lời do Groq viết theo đúng cơ chế dự phòng; **Qwen3 4B trên máy GPU chưa được nghiệm thu trong lần này**. **Tổng hợp: 10 Đạt · 2 Đạt có lưu ý (AC-07, AC-13) · 1 chưa chạy lại trọn vẹn (AC-01).** Kiểm thử tự động cùng ngày: backend 480 đạt, 1 bỏ qua; frontend 152 đạt.

> **Lỗi phát hiện khi nghiệm thu, chưa sửa:** mỗi tab đang đăng nhập giữ một kết nối PostgreSQL suốt thời gian mở kênh `/api/account/events`. Nhóm kết nối có tối đa 15, nên khi có 15 tab mở cùng lúc, các API cần CSDL nghiệp vụ không trả lời (đo được: 14 tab phản hồi 7 ms, 15 tab quá 6 giây). Đóng bớt tab thì hệ thống tự hồi phục.

| Mã | Kịch bản | Điều kiện đạt | FR | Kết quả | Ghi chú kiểm chứng (23/12/2026) |
|---|---|---|---|---|---|
| AC-01 | Cài trên máy mới theo README | Mở được trang đăng nhập, `/api/health` báo có dữ liệu | – | **Chưa chạy lại trọn vẹn** | Image `api` build mới từ đầu thành công (cài thư viện, tải model, dựng chỉ mục). Chưa khởi động được cả cụm vì máy thử hết dung lượng đĩa, nên chưa kiểm tra trang đăng nhập và `/api/health` trên bản cài mới. Lần đạt gần nhất: 20/12/2026, trước khi chuyển sang PostgreSQL. |
| AC-02 | Đặt vé, thanh toán thử, vào bảo tàng | Đơn đổi trạng thái đúng, đồng hồ bắt đầu khi vào | FR-09 đến FR-11 | **Đạt** | Đặt 2 vé trên giao diện: `pending → paid`, `60.000 ₫`; chưa trả tiền thì chưa có QR soát vé (`409`), QR soát vé khác QR thanh toán; sau thanh toán đồng hồ chưa chạy (`active=null`), vào bảo tàng mới trừ 1 lượt và đếm `300s`. |
| AC-03 | Vào bảo tàng khi không có lượt | Bị chuyển về trang vé; API nội dung trả mã 403 | FR-11 | **Đạt** | Vào `/#bridge` khi chưa có vé bị chuyển về `/tickets?reason=no-pass`; 6/6 API nội dung đã thử (khu, nguồn, ảnh, dòng thời gian, chat, thuyết minh) trả `403`. |
| AC-04 | Để hết giờ, có và không có lượt kế tiếp | Dùng lượt mới hoặc về trang vé đúng theo thiết lập | FR-12 | **Đạt** | Chạy hết giờ thật (`60s/lượt`): bật tự gia hạn và còn lượt thì dùng lượt 2, ở lại bảo tàng; hết lượt cuối thì về `/tickets?reason=expired`, API `403`; tắt tự gia hạn thì về trang vé, giữ nguyên 1 lượt, API `403`. Một lượt chạy bị treo do lỗi hết kết nối nêu trên, chạy lại với ít tab thì đạt. Trang chuyển về sau `60s`; ở lượt chạy lại, khi máy đang tải nặng, là `102s`. |
| AC-05 | Mở đủ 6 khu và 4 gian, dùng Back/Forward | Đúng nội dung, đúng đường dẫn | FR-01 đến FR-04 | **Đạt** | Mở đủ 6/6 khu, 4/4 gian với tiêu đề riêng; phím mũi tên chuyển từ `#museum/topic-2/choi-loa` sang `may-phat-thanh`; `Back/Forward` khớp đường dẫn và nội dung; không có lỗi JavaScript. |
| AC-06 | Nghe thuyết minh bằng 3 ngôn ngữ | Nghe được; không có hai giọng cùng lúc; dừng khi rời khu | FR-05, FR-08 | **Đạt** | Sinh và tải WAV hợp lệ cả 3 ngôn ngữ (VI nữ/nam: TinyVoca, EN/ZH: Piper); phát trên trang tối đa 1 giọng cùng lúc; rời khu thì dừng ngay; không phải dùng giọng trình duyệt. |
| AC-07 | Hỏi câu có trong kho, ngoài kho và câu nối tiếp | Có nguồn đúng; từ chối câu ngoài kho; hiểu ngữ cảnh | FR-06, FR-07 | **Đạt** *(có lưu ý)* | Câu sự kiện trả lời đúng, có nguồn; câu nối tiếp *"Cây cầu đó bị đánh sập vào năm nào?"* hiểu đúng ngữ cảnh (`1967`); 2/2 câu ngoài kho bị từ chối. Lưu ý: câu *"Vì sao cầu Hiền Lương có hai màu?"* có trả lời kèm nguồn nhưng diễn đạt rời rạc, chưa nêu rõ nguyên nhân; hỏi lại lần hai còn có ý mâu thuẫn. Câu trả lời do Groq viết, chưa thử với Qwen3 4B. |
| AC-08 | Tắt kết nối AI rồi hỏi | Hiện đoạn tư liệu và nút thử lại | FR-07 | **Đạt** | Cắt mọi kết nối AI (GPU, Groq, Gemini): hiện 3 đoạn tư liệu mở sẵn kèm nguồn, nút *"Thử lại"* gửi lại câu hỏi. |
| AC-09 | Soát cùng một vé hai lần | Lần hai bị từ chối | FR-13 | **Đạt** | Lần 1 ghi nhận vào cửa thành công trên giao diện; lần 2 báo *"Vé đã sử dụng hoặc không còn hiệu lực."*; `/api/tickets/check` và `/api/tickets/scan` trả `409`. |
| AC-10 | Khách thường mở trang và gọi API quản trị | Bị từ chối | FR-13, FR-14 | **Đạt** | Mở `/admin` bị báo không có quyền quản trị; 11/11 API quản trị và soát vé đã thử đều trả `403`. |
| AC-11 | Đổi giá vé khi đã có đơn cũ | Đơn cũ giữ nguyên, đơn mới dùng giá mới | FR-14 | **Đạt** | Đổi giá người lớn `30.000 ₫ → 45.000 ₫`: đơn cũ giữ và thanh toán theo `30.000 ₫`, đơn mới áp dụng `45.000 ₫`. |
| AC-12 | Xuất bản nội dung lịch sử không có tư liệu đã xác minh | Bị từ chối | FR-15 | **Đạt** | API từ chối (`422`) khi thiếu chunk, dùng chunk chưa duyệt hoặc chunk sai khu vực; đối chứng chunk đã xác minh đúng khu trả `201`. |
| AC-13 | Dùng trên điện thoại và bằng bàn phím | Không cuộn ngang, đi hết luồng chính | NFR-06, NFR-07 | **Đạt** *(có lưu ý)* | `0` lỗi cuộn ngang trên 40 tổ hợp (10 trang × `390×844`, `768×1024`, `1440×900`, `1920×1080`); chỉ dùng `Tab`/`Enter` vào được khu Cầu và quay lại bản đồ. Lưu ý: liên kết tài khoản ở đầu trang vé trên điện thoại chỉ còn biểu tượng, thiếu nhãn cho trình đọc màn hình. |

### 11.4. Kết quả đo hiệu năng (NFR-08, ngày 20/12/2026)

Mục tiêu đã chốt: **thời gian phản hồi ≤ 3 giây (3.000 ms)**. Đo trực tiếp trên FastAPI với kho xuất bản **1.007 đoạn** (chỉ mục vector `intfloat/multilingual-e5-small` ONNX) và TinyVoca thật:

| Hạng mục | p50 | p95 | Max | Đánh giá (ngưỡng ≤ 3 s) |
|---|---:|---:|---:|---|
| `GET /api/health`, `/zones/*`, `/images`, `/sources` (n=20/API) | 2,0–9,4 ms | 2,5–11,8 ms | 12,7 ms | **Đạt** |
| Truy xuất RAG Hybrid (1.007 đoạn, 10 câu VI/EN/ZH) | 15,7 ms | 16,8 ms | 18,2 ms | **Đạt** |
| Sinh giọng đọc mới (`POST /api/narration/generate`, TinyVoca VI) | 455,1 ms | – | 455,1 ms | **Đạt** |
| Giọng đọc có cache (`POST /api/narration/generate`, n=10) | 2,3 ms | 2,7 ms | 2,9 ms | **Đạt** |
| Tải đồng thời 20 luồng / 40 yêu cầu API nội dung | 76,6 ms | 99,9 ms | 108,5 ms | **Đạt** (tổng 189,6 ms, 0 lỗi) |

Với trợ lý AI (`/api/chat/stream`), thời gian xử lý cục bộ trước khi gọi mô hình chỉ ~16 ms và câu trả lời hiển thị dần theo luồng (streaming); thời gian hoàn tất toàn bộ câu trả lời phụ thuộc tốc độ mạng và API bên ngoài (Groq/Gemini).

## 12. Giới hạn và việc còn lại

| Ưu tiên | Việc | Lý do |
|---|---|---|
| Cao | Sửa kênh `/api/account/events` để không giữ kết nối PostgreSQL | Mở 15 tab đăng nhập cùng lúc thì các API cần CSDL nghiệp vụ ngừng trả lời (phát hiện ngày 23/12/2026) |
| Vừa | Nghiệm thu lại AC-01 trên máy đủ dung lượng và AC-07 khi máy GPU đang bật | Chưa kiểm chứng được trong lần chạy 23/12/2026 |
| Cao | Đối chiếu tài liệu này với đề bài chính thức | Chưa có văn bản đề bài trong repo |
| Vừa | Sưu tầm bổ sung ảnh gốc hiện vật vật lý và nhật ký cá nhân ngày giải phóng Quảng Trị (nếu có bản gốc từ bảo tàng) | 27/27 mục trưng bày và 15 nguồn chờ duyệt (160 đoạn) đã hoàn tất xác minh và nạp vào chỉ mục RAG ngày 20/12/2026 |
| Vừa | Chấm người chất lượng câu trả lời LLM thật (faithfulness, citation accuracy) trên tập mẫu Q200 và cập nhật thêm ID nguồn mới duyệt vào bộ gold 60/16 câu | Đã tinh chỉnh `rag_actor_check` và đo lại retrieval/gate trên toàn bộ 1.007 đoạn; chưa có điểm chấm người trên bộ LLM lớn |
| Vừa | Chốt thời gian lưu lịch sử trò chuyện | Khách đã tự xóa được; phần chưa xóa đang được giữ vô thời hạn |
| Vừa | Nhờ người thạo tiếng Anh, tiếng Trung duyệt bản dịch | Chất lượng dịch chưa được kiểm tra độc lập |
| Thấp | Dịch trang vé và hồ sơ sang tiếng Anh, Trung | Khách quốc tế cần dùng các trang này để vào tham quan |

Trợ lý AI vẫn có thể trả lời sai. Kiểm tra bằng code phát hiện được nhãn nguồn sai và một số số liệu thiếu căn cứ, nhưng không bảo đảm mọi ý trong câu trả lời đều đúng.

## 13. Lịch sử thay đổi

| Phiên bản | Ngày | Nội dung |
|---|---|---|
| 1.0 | 11/11/2026 | Bản đầu: bản đồ, nội dung 5 khu, trợ lý AI, thuyết minh, đa ngôn ngữ |
| 2.0 | 19/12/2026 | Thêm tài khoản, vé, lượt tham quan, quản trị, user story, quy tắc nghiệp vụ và luồng sử dụng; cập nhật kiến trúc, dữ liệu, API và kết quả kiểm thử; đánh lại mã FR, NFR cho khớp README |
| 2.1 | 20/12/2026 | Ghi nhận kết quả nghiệm thu thủ công AC-01 đến AC-13 (đã sửa lỗi AC-08 và fallback trạng thái TTS tiếng Việt); cập nhật số liệu đo lại RAG trên kho 1.007 đoạn (847 đoạn nạp chỉ mục) |
| 2.2 | 23/12/2026 | Nghiệm thu lại AC-01 đến AC-13 trên PostgreSQL (AC-01 chưa chạy trọn vẹn); ghi nhận lỗi giữ kết nối PostgreSQL khi mở nhiều tab; cập nhật mô hình AI và giọng đọc đang dùng |
| 2.3 | 24/12/2026 | Bổ sung US-11, US-12, FR-16 và FR-17 cho khớp README và báo cáo; nội dung FR-06.6 cũ chuyển sang FR-17 |
| 2.4 | 26/12/2026 | Thêm thanh toán QR qua VNPAY Sandbox (FR-10.5, BR-11, BR-12); cập nhật API vé và kết quả kiểm thử |

Mã FR, NFR, DR và AC của bản 2.0 không tương ứng với bản 1.0.
