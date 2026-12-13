"""Storyboard of the intro film: scenes, on-screen text and narration (vi / en / zh).

Every historical figure here is taken from the zone texts in frontend/src/i18n.tsx,
which are themselves drawn from the verified knowledge base, and checked against
the source chunks (13/12/2026): SRC001 'Đôi bờ giới tuyến' pp. 9, 35, 183-189; SRC003; SRC004.
"""

# kind: photo | title | card | screen | guide | tickets
# image paths: 'public:<file>' is frontend/public, 'screen:<file>' is intro_film/screens.
SCENES = [
    {
        'kind': 'title', 'seconds': 8.5, 'image': 'public:bridge-3d.png', 'move': ((.5, .55, 1.18), (.5, .5, 1.04)), 'no_tag': True,
        'eyebrow': {'vi': 'KHU DI TÍCH QUỐC GIA ĐẶC BIỆT', 'en': 'SPECIAL NATIONAL RELIC SITE', 'zh': '国家特别级遗址'},
        'title': {'vi': 'Vĩ tuyến 17', 'en': 'The 17th Parallel', 'zh': '十七度线'},
        'body': {'vi': 'Đôi bờ Hiền Lương – Bến Hải', 'en': 'The two banks of Hien Luong – Ben Hai', 'zh': '贤良桥—边海河两岸'},
        'say': {'vi': 'Có một dòng sông từng chia đôi đất nước. Đó là sông Bến Hải, nơi vĩ tuyến mười bảy đi qua.',
                'en': 'There is a river that once divided a country in two. The Ben Hai River, where the seventeenth parallel runs.',
                'zh': '有一条河曾把国家一分为二。那就是边海河，十七度线从这里经过。'},
    },
    {
        'kind': 'photo', 'seconds': 10, 'image': 'public:museum/topic-1-geneva.webp', 'move': ((.42, .5, 1.02), (.36, .45, 1.16)),
        'eyebrow': {'vi': '1954', 'en': '1954', 'zh': '1954'},
        'title': {'vi': 'Hiệp định Genève', 'en': 'The Geneva Agreement', 'zh': '日内瓦协定'},
        'body': {'vi': 'Sông Bến Hải trở thành giới tuyến quân sự tạm thời.', 'en': 'The Ben Hai River becomes the provisional military demarcation line.', 'zh': '边海河成为临时军事分界线。'},
        'stats': [('≈ 100 m', {'vi': 'bề rộng sông tại cầu Hiền Lương', 'en': 'river width at Hien Luong Bridge', 'zh': '贤良桥处的河宽'}),
                  ('21', {'vi': 'năm chờ ngày Nam Bắc sum họp', 'en': 'years until North and South reunited', 'zh': '年后南北才得以团聚'})],
        'say': {'vi': 'Năm 1954, Hiệp định Genève lấy sông Bến Hải làm giới tuyến quân sự tạm thời. Hai bờ chỉ cách nhau khoảng một trăm mét, nhưng phải hai mươi mốt năm sau, Nam Bắc mới sum họp một nhà.',
                'en': 'In 1954 the Geneva Agreement made the Ben Hai River a provisional military line. The banks were only about a hundred metres apart, yet it took twenty-one years for North and South to be reunited.',
                'zh': '1954年，日内瓦协定以边海河为临时军事分界线。两岸仅相距约一百米，南北却要等到二十一年后才得以团聚。'},
    },
    {
        'kind': 'photo', 'seconds': 10, 'image': 'public:bridge-3d.png', 'move': ((.62, .58, 1.3), (.5, .6, 1.08)),
        'eyebrow': {'vi': 'GIỮA HAI BỜ', 'en': 'BETWEEN THE BANKS', 'zh': '两岸之间'},
        'title': {'vi': 'Cầu Hiền Lương', 'en': 'Hien Luong Bridge', 'zh': '贤良桥'},
        'body': {'vi': 'Cây cầu bị chia đôi ở chính giữa. Từ năm 1959, mỗi nửa cầu mang một màu sơn riêng.', 'en': 'Split down the middle. From 1959 each half carried its own colour.', 'zh': '桥从正中被一分为二。1959年起，两半桥各漆一种颜色。'},
        'stats': [('178 m', {'vi': '7 nhịp thép, mặt lát ván gỗ', 'en': '7 steel spans, wooden deck', 'zh': '7孔钢桁架，木板桥面'}),
                  ('450 | 444', {'vi': 'tấm ván bờ Bắc | bờ Nam', 'en': 'planks north | south', 'zh': '北半 | 南半木板数'})],
        'say': {'vi': 'Cầu Hiền Lương dài một trăm bảy mươi tám mét bị chia đôi ở chính giữa. Từ năm 1959, mỗi nửa cầu mang một màu sơn riêng.',
                'en': 'Hien Luong Bridge, one hundred and seventy-eight metres long, was split down the middle. From 1959, each half had its own colour.',
                'zh': '全长一百七十八米的贤良桥从正中被一分为二。从1959年起，两半桥各有自己的颜色。'},
    },
    {
        'kind': 'photo', 'seconds': 10, 'image': 'public:flag-3d.png', 'move': ((.5, .62, 1.0), (.5, .4, 1.14)),
        'eyebrow': {'vi': 'BỜ BẮC', 'en': 'NORTH BANK', 'zh': '北岸'},
        'title': {'vi': 'Kỳ đài Hiền Lương', 'en': 'Hien Luong Flag Tower', 'zh': '贤良旗台'},
        'body': {'vi': 'Cuộc “chọi cờ” bền bỉ giữa hai bờ giới tuyến.', 'en': 'A long “flag contest” across the dividing line.', 'zh': '分界线两岸持久的“斗旗”。'},
        'stats': [('38,6 m', {'vi': 'cột cờ bờ Bắc năm 1962', 'en': 'north-bank mast, 1962', 'zh': '1962年北岸旗杆'}),
                  ('134 m²', {'vi': 'diện tích lá cờ', 'en': 'area of the flag', 'zh': '国旗面积'}),
                  ('267', {'vi': 'lá cờ đã dùng (1956–1967)', 'en': 'flags used (1956–1967)', 'zh': '面国旗（1956–1967）'})],
        'say': {'vi': 'Bên bờ Bắc, cuộc chọi cờ kéo dài nhiều năm. Năm 1962, lá cờ rộng một trăm ba mươi tư mét vuông tung bay trên cột cao ba mươi tám mét sáu.',
                'en': 'On the north bank, a flag contest lasted for years. In 1962 a flag of one hundred and thirty-four square metres flew from a mast thirty-eight point six metres tall.',
                'zh': '在北岸，斗旗持续多年。1962年，一面一百三十四平方米的国旗在三十八点六米高的旗杆上飘扬。'},
    },
    {
        'kind': 'photo', 'seconds': 9, 'image': 'public:monument-3d.png', 'move': ((.45, .45, 1.22), (.5, .48, 1.04)),
        'eyebrow': {'vi': 'BỜ NAM', 'en': 'SOUTH BANK', 'zh': '南岸'},
        'title': {'vi': 'Khát vọng thống nhất', 'en': 'Aspiration for Reunification', 'zh': '渴望统一'},
        'body': {'vi': 'Người mẹ bờ Nam cùng con hướng về phía Bắc, chờ ngày đoàn tụ.', 'en': 'A southern mother and child face north, awaiting reunion.', 'zh': '南岸的母亲和孩子面向北方，盼望团圆。'},
        'say': {'vi': 'Bên bờ Nam, tượng đài Khát vọng thống nhất khắc họa người mẹ và con hướng về phía Bắc, chờ ngày đoàn tụ.',
                'en': 'On the south bank, the Reunification Monument shows a mother and child facing north, waiting for the day of reunion.',
                'zh': '在南岸，渴望统一纪念碑塑造了面向北方、等待团圆的母亲和孩子。'},
    },
    {
        'kind': 'photo', 'seconds': 8, 'image': 'public:museum-room.webp', 'move': ((.5, .5, 1.12), (.56, .5, 1.0)),
        'eyebrow': {'vi': 'BỜ BẮC', 'en': 'NORTH BANK', 'zh': '北岸'},
        'title': {'vi': 'Nhà trưng bày Vĩ tuyến 17', 'en': '17th Parallel Exhibition Hall', 'zh': '十七度线展厅'},
        'body': {'vi': 'Ảnh, tài liệu và hiện vật kể lại lịch sử đôi bờ.', 'en': 'Photographs, documents and artefacts tell the story of both banks.', 'zh': '照片、文献与文物讲述两岸的历史。'},
        'say': {'vi': 'Nhà trưng bày Vĩ tuyến mười bảy lưu giữ những câu chuyện ấy qua ảnh, tài liệu và hiện vật.',
                'en': 'The 17th Parallel Exhibition Hall keeps these stories alive through photographs, documents and artefacts.',
                'zh': '十七度线展厅通过照片、文献和文物保存着这些故事。'},
    },
    {
        'kind': 'card', 'seconds': 7, 'image': 'public:flag-3d.png',
        'eyebrow': {'vi': 'HÔM NAY', 'en': 'TODAY', 'zh': '今天'},
        'title': {'vi': 'Ký ức, kể theo cách mới', 'en': 'Memory, told in a new way', 'zh': '用新的方式讲述记忆'},
        'body': {'vi': 'Hệ thống thuyết minh bảo tàng thông minh', 'en': 'A smart museum guide', 'zh': '智慧博物馆讲解系统'},
        'say': {'vi': 'Hôm nay, những ký ức ấy được kể lại theo một cách mới.',
                'en': 'Today, these memories are told in a new way.',
                'zh': '今天，这些记忆以新的方式被讲述。'},
    },
    {
        'kind': 'screen', 'seconds': 9, 'image': 'screen:map.jpg', 'index': '01',
        'title': {'vi': 'Bản đồ di tích', 'en': 'Interactive site map', 'zh': '遗址地图'},
        'body': {'vi': '5 điểm tham quan, lộ trình gợi ý và tiến độ hành trình của bạn.', 'en': '5 stops, a suggested route and your own progress.', 'zh': '5个参观点、推荐路线和您的参观进度。'},
        'say': {'vi': 'Bản đồ số đưa bạn qua năm điểm tham quan theo một lộ trình gợi ý.',
                'en': 'A digital map takes you through five stops along a suggested route.',
                'zh': '数字地图沿推荐路线带您走过五个参观点。'},
    },
    {
        'kind': 'screen', 'seconds': 9, 'image': 'screen:artifact.jpg', 'index': '02',
        'title': {'vi': 'Nhà trưng bày số', 'en': 'Digital exhibition', 'zh': '数字展厅'},
        'body': {'vi': '4 chủ đề trưng bày, mỗi hiện vật đều có nguồn tư liệu.', 'en': '4 themes, every artefact linked to its source.', 'zh': '4个主题，每件文物都有资料来源。'},
        'say': {'vi': 'Nhà trưng bày số chia bốn chủ đề, mỗi hiện vật đều có nguồn tư liệu rõ ràng.',
                'en': 'The digital exhibition follows four themes, and every artefact is linked to its source.',
                'zh': '数字展厅分为四个主题，每件文物都有明确的资料来源。'},
    },
    {
        'kind': 'screen', 'seconds': 11, 'image': 'screen:assistant.jpg', 'index': '03',
        'title': {'vi': 'Trợ lý ảo hỏi – đáp', 'en': 'Ask the virtual guide', 'zh': '虚拟导游问答'},
        'body': {'vi': 'Trả lời từ kho tư liệu lịch sử đã kiểm chứng, luôn kèm nguồn.', 'en': 'Answers drawn from verified historical sources, always cited.', 'zh': '回答来自经过核实的史料，并注明出处。'},
        'say': {'vi': 'Trợ lý ảo trả lời câu hỏi của bạn từ kho tư liệu lịch sử đã kiểm chứng, và luôn dẫn nguồn.',
                'en': 'The virtual guide answers your questions from verified historical sources, and always cites them.',
                'zh': '虚拟导游根据经过核实的史料回答您的问题，并始终注明出处。'},
    },
    {
        'kind': 'guide', 'seconds': 8, 'image': 'public:soldier-guide-speaking.png', 'index': '04',
        'title': {'vi': 'Thuyết minh bằng giọng nói', 'en': 'Spoken narration', 'zh': '语音讲解'},
        'body': {'vi': 'Nghe câu chuyện ở mỗi điểm dừng, bằng ba ngôn ngữ.', 'en': 'Listen to the story at every stop, in three languages.', 'zh': '在每一站收听故事，提供三种语言。'},
        'chips': ['Tiếng Việt', 'English', '中文'],
        'say': {'vi': 'Mỗi bài thuyết minh đều có thể nghe bằng giọng nói, với tiếng Việt, tiếng Anh và tiếng Trung.',
                'en': 'Every narration can be heard aloud, in Vietnamese, English and Chinese.',
                'zh': '每一段讲解都可以收听，提供越南语、英语和中文。'},
    },
    {
        'kind': 'tickets', 'seconds': 9, 'image': 'screen:ticket.png', 'image2': 'screen:admin.png', 'index': '05',
        'title': {'vi': 'Vé & check-in QR', 'en': 'Tickets & QR check-in', 'zh': '门票与二维码签到'},
        'body': {'vi': 'Đặt vé, thanh toán demo và soát vé nhanh bằng mã QR.', 'en': 'Book, pay (demo) and check in with a QR code.', 'zh': '预订门票、演示支付，扫码快速入场。'},
        'say': {'vi': 'Bạn có thể đặt vé, thanh toán demo và check-in nhanh bằng mã QR.',
                'en': 'You can book a ticket, make a demo payment and check in quickly with a QR code.',
                'zh': '您可以预订门票、进行演示支付，并用二维码快速签到。'},
    },
    {
        'kind': 'title', 'seconds': 10, 'image': 'public:home-map-clean-toolbar.png', 'move': ((.46, .53, 1.62), (.47, .53, 1.43)), 'closing': True,
        'eyebrow': {'vi': 'VĨ TUYẾN 17', 'en': 'THE 17TH PARALLEL', 'zh': '十七度线'},
        'title': {'vi': 'Nơi ký ức gặp hôm nay', 'en': 'Where memory meets today', 'zh': '让记忆与今天相遇'},
        'body': {'vi': 'Mời bạn bắt đầu hành trình', 'en': 'Begin your journey', 'zh': '开始您的旅程'},
        'say': {'vi': 'Vĩ tuyến mười bảy, nơi ký ức gặp hôm nay. Mời bạn bắt đầu hành trình.',
                'en': 'The seventeenth parallel, where memory meets today. Begin your journey.',
                'zh': '十七度线，让记忆与今天相遇。请开始您的旅程。'},
    },
]

ILLUSTRATION_TAG = {'vi': 'Hình minh họa số', 'en': 'Digital illustration', 'zh': '数字插图'}
INTERFACE_TAG = {'vi': 'Giao diện ứng dụng', 'en': 'App interface', 'zh': '应用界面'}
