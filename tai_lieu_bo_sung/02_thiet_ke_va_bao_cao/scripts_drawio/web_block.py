
# ---------------- Nguồn web (đọc ngày 2026-10-31 qua WebFetch/WebSearch). Bản ghi tri thức là DIỄN GIẢI NGẮN của nhóm
# phát triển (không chép nguyên văn bài báo); mọi số liệu đều ghi rõ ai kể / bài nào nói.
WEB_SOURCES = [
    dict(source_id="WEB001", title="“Không thể để cờ Tổ quốc ngừng tung bay trên vĩ tuyến 17” (Báo Nhân Dân, longform)", author="Sơn Bách – Thành Đạt",
         publisher="Báo Nhân Dân", source_type="WEB_ARTICLE", classification="secondary_with_oral_testimony", url="https://special.nhandan.vn/co_to_quoc_tren_vi_tuyen_17/index.html",
         language="vi", document_date="2022-04-27", accessed_date=ACCESSED, relevant_content="Lời kể Đại tá Nguyễn Thanh Hà (Công an giới tuyến), ông Nguyễn Đức Lãng (may cờ), ông Trần Văn Minh (BQL di tích) về chọi cờ, đêm 2–3/8/1967.",
         relevant_provisions=None, access_status="read_via_webfetch_summary", verification_status="web_paraphrase_unverified", notes="Đọc qua công cụ tóm tắt trang web; chưa đối chiếu bản in."),
    dict(source_id="WEB002", title="“Tiếng nói” từ tọa độ lửa (Báo Thanh tra)", author="Minh Tân", publisher="Báo Thanh tra", source_type="WEB_ARTICLE",
         classification="secondary_with_oral_testimony", url="https://thanhtra.com.vn/van-hoa-the-thao-BE2162E3A/tieng-noi-tu-toa-do-lua-5ae8642cc.html", language="vi",
         document_date="2025-06-20", accessed_date=ACCESSED, relevant_content="Đài Truyền thanh Vĩnh Linh, các trận đọ loa, chiếc loa 500W tại Bảo tàng Báo chí Việt Nam, lời kể bà Nguyễn Thị Xuyến.",
         relevant_provisions=None, access_status="read_via_webfetch_summary", verification_status="web_paraphrase_unverified", notes="Kích thước loa trong bài có số đo không cộng khớp (ghi nhận, không dùng)."),
    dict(source_id="WEB003", title="Người may cờ kết nối hàng triệu trái tim (Báo Văn Hóa)", author="Sơn Thùy – Hồng Nguyên", publisher="Báo Văn Hóa", source_type="WEB_ARTICLE",
         classification="secondary_with_oral_testimony", url="https://baovanhoa.vn/doi-song/nguoi-may-co-ket-noi-hang-trieu-trai-tim-130750.html", language="vi",
         document_date="2025-05-04", accessed_date=ACCESSED, relevant_content="Lời kể ông Nguyễn Đức Lãng, người may cờ cho cột cờ Hiền Lương từ 1959.",
         relevant_provisions=None, access_status="read_via_webfetch_summary", verification_status="web_paraphrase_unverified", notes="Bài báo vừa nêu lá cờ 134 m² (1962) vừa dẫn lời ông Lãng ~96 m²."),
    dict(source_id="WEB004", title="Cầu Hiền Lương sau trùng tu (VnExpress, phóng sự ảnh)", author="Chưa xác định", publisher="VnExpress", source_type="WEB_ARTICLE",
         classification="secondary", url="https://vnexpress.net/cau-hien-luong-sau-trung-tu-5041222.html", language="vi", document_date="Chưa xác định", accessed_date=ACCESSED,
         relevant_content="Phục chế cầu năm 2001 (một màu), sơn lại hai màu năm 2014, cột cờ theo mẫu 1962.", relevant_provisions=None,
         access_status="read_search_snippet_only", verification_status="web_paraphrase_unverified", notes="Chỉ đọc được đoạn trích trong kết quả tìm kiếm."),
]
# (chunk_id, source_id, tiêu đề, nội dung diễn giải)
WEB_RECORDS = [
    ("WX001", "WEB001", "Chọi cờ theo lời kể Đại tá Nguyễn Thanh Hà (Báo Nhân Dân 2022)",
     "Theo bài của Báo Nhân Dân (27/4/2022) thuật lại lời Đại tá Nguyễn Thanh Hà, nguyên phân đội trưởng Công an giới tuyến: ngày 28/8/1954 tổ công tác chặt một cây phi lao cao 12 m làm cột cờ và ngày 2/9/1954 kéo lá cờ khổ 3,2×4,8 m; khi Pháp treo cờ trên lô cốt Xuân Hòa cao 15 m, phía Bắc thay bằng cây gỗ cao 18 m lấy ở Rú Lịnh (Vĩnh Hòa), cờ rộng 32 m²; tháng 2/1956 chính quyền Ngô Đình Diệm xây kỳ đài xi măng cốt thép cao 30 m; tháng 7/1957 Khu Vĩnh Linh lắp cột thép ống cao 32 m gắn ngôi sao đồng; năm 1961 cột bờ Nam lên 35 m; năm 1962 phía Bắc dựng trụ thép ống 38,6 m có một cabin ở đốt cuối để kéo và thu cờ. Bài báo cho rằng sau đó phía Nam dừng cuộc đua. (Diễn giải của nhóm phát triển từ bài báo.)"),
    ("WX002", "WEB001", "Đêm 2 và 3/8/1967 ở cột cờ Hiền Lương (Báo Nhân Dân 2022)",
     "Cũng theo bài Báo Nhân Dân (2022): ngày 2/8/1967 máy bay bắn phá làm sập một nhịp cầu Hiền Lương và cột cờ bờ Bắc; ông Nguyễn Đức Lãng kể ngay đêm đó dân quân dùng cột điện và gỗ nối thành cột cờ mới, sáng hôm sau cờ lại được kéo lên; theo lời Đại tá Nguyễn Thanh Hà, đêm 3/8/1967 một tổ đặc công do đồng chí Hồ Sỹ Chất chỉ huy mang 45 kg bộc phá vượt sông đánh sập cột cờ bờ Nam. Ông Trần Văn Minh (Ban quản lý di tích) cho biết năm 1967 có 11 lần thay cột cờ và 42 lần thay cờ; từ 1956 đến 1967 phía Bắc treo 267 lá cờ. (Diễn giải của nhóm phát triển.)"),
    ("WX003", "WEB003", "Ông Nguyễn Đức Lãng – người may cờ Hiền Lương (Báo Văn Hóa 2025)",
     "Theo Báo Văn Hóa (4/5/2025) thuật lại lời ông Nguyễn Đức Lãng: năm 1959 ông về Ban Hậu cần Công an vũ trang Vĩnh Linh, ban đầu nhận cờ từ Quân khu 4, sau đó trực tiếp nhận vải và may cờ cho cột cờ Hiền Lương; mỗi năm ông may gần 30 lá vì cờ thường bị gió xé rách, khi chưa kịp thay thì vá; theo ông, một lá cờ rộng khoảng 96 m² cần 122 m² vải đỏ và gần 12 m² vải vàng; lúc đầu mất khoảng 7 ngày một lá, sau quen tay còn khoảng 2,5 ngày; giai đoạn 1965–1968 ông may cờ trong hầm trú ẩn; trên trụ cờ có một cabin cách đỉnh khoảng 10 m để chiến sĩ kéo cờ. (Diễn giải của nhóm phát triển.)"),
    ("WX004", "WEB002", "Đài Truyền thanh Vĩnh Linh và chiếc loa 500W ở Bảo tàng Báo chí (Báo Thanh tra 2025)",
     "Theo Báo Thanh tra (20/6/2025): Đài Truyền thanh Vĩnh Linh được thành lập tháng 7/1955; giai đoạn 1955–1964 chủ yếu tiếp sóng Đài Tiếng nói Việt Nam xen chương trình riêng; tại Hiền Lương đài dựng các cụm loa 500W rồi 1.000W hướng về phía Nam, cùng một xe lưu động mang loa 180W và đại loa 500W; các trận đọ loa thường diễn ra trong những đợt trao trả cán bộ. Bài báo cho biết chiếc loa 500W từng dùng ở Hiền Lương hiện được trưng bày tại Bảo tàng Báo chí Việt Nam (nhà báo Mai Chí Vũ được giao đưa loa về Hà Nội; bài không nêu thời điểm). Bà Nguyễn Thị Xuyến, làm kỹ thuật ở đài từ năm 1960, kể những lần bò ra nối dây loa dọc sông Bến Hải sau mỗi trận bom. (Diễn giải của nhóm phát triển.)"),
    ("WX005", "WEB004", "Cầu Hiền Lương sau trùng tu (VnExpress)",
     "Theo đoạn trích phóng sự ảnh của VnExpress: năm 2001 tỉnh Quảng Trị phục chế nguyên bản cầu Hiền Lương như thời Pháp xây, mặt cầu lát gỗ lim, nhưng chỉ sơn một màu; tháng 12/2013 cầu được xếp hạng di tích quốc gia đặc biệt; năm 2014 cầu lần đầu được sơn màu xanh phía Bắc, màu vàng phía Nam để tái hiện giai đoạn lịch sử; cột cờ hiện nay theo mẫu thiết kế năm 1962, cao 38,6 m. (Diễn giải của nhóm phát triển.)"),
]
