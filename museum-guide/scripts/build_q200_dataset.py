#!/usr/bin/env python3
"""Sinh museum-guide/tests/evaluation/rag_q200_dataset.json từ danh sách câu hỏi viết tay.
Mỗi câu dựa trên chunk reviewed_verified đã đọc nội dung. Chạy bằng venv của repo."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/home/phuc/cnpm/Thuyetminhbaotang/museum-guide")
sys.path.insert(0, str(ROOT / "backend"))
from app.database import repository as R  # noqa: E402
from app.database.database import get_engine, session_scope  # noqa: E402
from app.services.text_utils import fold  # noqa: E402

DB = ROOT / "data/imports/museum.db"
OUT = ROOT / "tests/evaluation/rag_q200_dataset.json"

CTX = {
    None: None,
    "bridge": ("bridge", None, None), "flag": ("flag", None, None), "monument": ("monument", None, None),
    "union": ("union", None, None), "museum": ("museum", None, None),
    "t1": ("museum", "topic-1", None), "t2": ("museum", "topic-2", None),
    "t3": ("museum", "topic-3", None), "t4": ("museum", "topic-4", None),
    "hiep-dinh": ("museum", "topic-1", "hiep-dinh"), "dia-dao": ("museum", "topic-2", "dia-dao"),
    "choi-loa": ("museum", "topic-2", "choi-loa"), "do-du-kich": ("museum", "topic-3", "do-du-kich"),
    "hoang-thi-cham": ("museum", "topic-4", "hoang-thi-cham"), "doc-mieu": ("museum", "topic-4", "doc-mieu"),
    "tai-thiet": ("museum", "topic-4", "tai-thiet"), "nhat-ky": ("museum", "topic-4", "nhat-ky"),
}

# (lang, ctx, qtype, expected chunk prefixes, expected_keywords (nguyên văn trong chunk), question,
#  ưu tiên LLM, also_relevant prefixes, answer_keywords groups cho câu en/zh hoặc None)
Q = [
    # ---------------- bridge ----------------
    ("vi", "bridge", "fact", ["b80e32f5"], ["1967", "bom"], "Cây cầu Hiền Lương thời chia cắt bị phá hủy vào năm nào, do đâu?", 0, ["879ef49a"], None),
    ("vi", "bridge", "fact", ["b80e32f5"], ["2001", "2008"], "Cầu Hiền Lương bây giờ được khởi công và khánh thành vào những năm nào?", 1, [], None),
    ("vi", "bridge", "fact", ["b80e32f5"], ["183,65 m", "5,50 m"], "Theo hồ sơ Cục Di sản thì cầu phục dựng dài và rộng bao nhiêu?", 0, [], None),
    ("vi", "bridge", "why", ["b80e32f5"], ["1952", "bảo tồn chứng tích"], "Vì sao tỉnh Quảng Trị dựng lại cầu Hiền Lương theo đúng thiết kế năm 1952?", 1, ["879ef49a"], None),
    ("vi", None, "fact", ["0f064422"], ["7 nhịp", "178 m"], "Cây cầu mà người Pháp làm lại năm 1952 có mấy nhịp, dài bao nhiêu?", 0, [], None),
    ("vi", "bridge", "fact", ["879ef49a"], ["1928", "gỗ"], "Cây cầu đầu tiên bắc qua đoạn sông này có từ năm nào, làm bằng gì?", 0, [], None),
    ("vi", "bridge", "fact", ["879ef49a"], ["xanh", "vàng", "vạch trắng"], "Thời giới tuyến, nửa cầu phía Bắc và nửa phía Nam được sơn màu gì?", 1, [], None),
    ("vi", "bridge", "why", ["879ef49a"], ["xanh", "vàng", "chia cắt"], "Tại sao lan can cầu bây giờ lại sơn hai màu xanh và vàng?", 1, [], None),
    ("vi", "bridge", "fact", ["53c3d0bd"], ["Động Chân", "Cửa Tùng"], "Sông Bến Hải bắt nguồn từ đâu và chảy ra biển ở chỗ nào?", 1, [], None),
    ("vi", "bridge", "explain", ["53c3d0bd"], ["giới tuyến quân sự tạm thời", "biên giới quốc gia"], "Dòng sông này có phải là biên giới giữa hai quốc gia không?", 0, ["31420040"], None),
    ("vi", "bridge", "fact", ["7b6ba677"], ["trục không gian", "Cột cờ Hiền Lương"], "Cây cầu giữ vị trí gì trong bố cục không gian của cả khu di tích?", 0, [], None),
    ("vi", None, "fact", ["f68bb72d"], ["104,96 ha"], "Quy hoạch di tích theo Quyết định 756 có tổng diện tích bao nhiêu hecta?", 1, [], None),
    ("vi", "bridge", "fact", ["e4d3feb7"], ["xe điện", "đi bộ"], "Theo quy hoạch, khách sẽ đi lại giữa hai đầu cầu bằng cách nào?", 0, [], None),
    ("vi", "bridge", "why", ["e7ae644a"], ["yếu tố gốc"], "Vì sao khi tu bổ cầu năm 2025 người ta lắp lại những tấm ván còn dùng được?", 0, [], None),
    ("vi", "bridge", "fact", ["f3823734"], ["18/11/2010", "ChieuTimViet"], "Tấm ảnh cổng cầu bờ Bắc được chụp ngày nào và của tác giả nào?", 0, [], None),
    ("vi", None, "fact", ["bd48e3a7"], ["Quốc lộ 1A"], "Cụm di tích Đôi bờ Hiền Lương – Bến Hải nằm trên tuyến quốc lộ nào?", 0, [], None),
    ("vi", "bridge", "explain", ["1173e5e5"], ["du lịch về nguồn"], "Quy hoạch định hướng phát triển du lịch ở khu di tích theo hướng nào?", 0, ["62736216"], None),
    ("vi", "bridge", "explain", ["cf58cf86"], ["1954", "30/4/1975"], "Năm 1954 và ngày 30/4/1975 có ý nghĩa gì đối với cây cầu và dòng sông?", 1, [], None),
    ("en", "bridge", "fact", ["b80e32f5"], ["2001", "2008"], "When did work on the rebuilt Hien Luong Bridge start, and when was it inaugurated?", 1, [], [["2001"], ["2008"]]),
    ("en", None, "fact", ["0f064422"], ["178", "1952"], "How many spans did the bridge rebuilt by the French in 1952 have, and how long was it?", 0, [], [["178"], ["7", "seven"]]),
    ("en", "bridge", "fact", ["879ef49a"], ["xanh", "vàng"], "What colours were the two halves of the bridge painted during the division?", 1, [], [["blue", "green"], ["yellow"]]),
    ("zh", None, "fact", ["f68bb72d"], ["104,96"], "第756号决定规划的遗迹总面积是多少公顷？", 0, [], [["104,96", "104.96"]]),
    ("zh", "bridge", "fact", ["b80e32f5"], ["2001", "2008"], "重建的贤良桥是哪一年动工、哪一年落成的？", 1, [], [["2001"], ["2008"]]),
    ("zh", "bridge", "fact", ["0f064422"], ["18 tấn"], "1952年法国重建的贤良桥最大载重是多少吨？", 0, [], [["18"]]),
    ("zh", "bridge", "why", ["879ef49a"], ["xanh", "vàng", "chia cắt"], "为什么现在桥的栏杆漆成蓝色和黄色两种颜色？", 0, [], [["蓝", "绿"], ["黄"]]),
    # ---------------- flag ----------------
    ("vi", "flag", "fact", ["6b1ee8a6"], ["phi lao", "12 m", "10/8/1954"], "Cột cờ đầu tiên ở bờ Bắc năm 1954 làm bằng gì, cao bao nhiêu?", 1, [], None),
    ("vi", "flag", "fact", ["6b1ee8a6"], ["34,5 m", "108 m²"], "Đến tháng 7/1957 cột cờ bờ Bắc cao bao nhiêu và lá cờ rộng cỡ nào?", 0, [], None),
    ("vi", "flag", "fact", ["53923856"], ["38,6 m", "15 kg"], "Cột cờ dựng năm 1962 cao bao nhiêu và lá cờ trên đó nặng chừng nào?", 1, ["5f4d60c0"], None),
    ("vi", "flag", "explain", ["53923856"], ["cột gỗ", "12–18 m"], "Sau khi cột cờ bị đánh gãy, những người giữ cờ đã xoay xở thế nào?", 0, [], None),
    ("vi", "flag", "fact", ["5f4d60c0"], ["Hà Nội", "Chính phủ"], "Ai đưa vật liệu vào để xây cột cờ 38,6 m năm 1962?", 0, [], None),
    ("vi", "flag", "fact", ["621a33d1"], ["28 m", "6 đoạn"], "Theo hồ sơ di tích, phần cột cờ cao bao nhiêu và ghép từ mấy đoạn?", 1, [], None),
    ("vi", "flag", "compare", ["621a33d1", "53923856"], ["28 m", "38,6 m"], "Sao có nguồn ghi cột cờ cao 28 m, có nguồn lại ghi 38,6 m?", 1, [], None),
    ("vi", "flag", "compare", ["6b1ee8a6", "53923856"], ["34,5 m", "38,6 m"], "Cột cờ năm 1957 và cột cờ năm 1962 chênh nhau thế nào về chiều cao?", 0, [], None),
    ("vi", "flag", "fact", ["2201df80"], ["Nguyễn Đức Lãng", "Hà Nội"], "Ông Nguyễn Đức Lãng có vai trò gì trong chuyện lá cờ Hiền Lương?", 0, [], None),
    ("vi", "flag", "why", ["be91b8c2"], ["vá cờ"], "Vì sao bà Nguyễn Thị Diệm không đi sơ tán trong thời chiến?", 1, ["2201df80"], None),
    ("vi", "flag", "why", ["be91b8c2"], ["biểu tượng tinh thần"], "Tại sao việc giữ và vá lá cờ lại quan trọng với người dân đôi bờ?", 0, ["2201df80"], None),
    ("vi", "flag", "fact", ["0bb6e869"], ["đá chủ quyền", "cây bàng quả vuông"], "Lễ thượng cờ năm 2011 ở Kỳ đài có nghi thức gì gắn với Trường Sa?", 0, [], None),
    ("vi", "flag", "fact", ["4c8a5cf5"], ["kéo cờ", "lan can"], "Đợt tu bổ Kỳ đài năm 2025 gồm những hạng mục gì?", 0, [], None),
    ("vi", "flag", "fact", ["63341fe3"], ["khu vực bảo vệ I"], "Cột cờ Hiền Lương nằm trong khu vực bảo vệ nào theo Quyết định 756?", 0, [], None),
    ("en", "flag", "fact", ["53923856"], ["38,6"], "How tall was the 1962 flagpole on the north bank?", 1, [], [["38,6", "38.6"]]),
    ("en", "flag", "fact", ["6b1ee8a6"], ["phi lao", "12 m"], "What was the first flagpole of 1954 made from, and how tall was it?", 0, [], [["casuarina", "phi lao", "filao"], ["12"]]),
    ("en", "flag", "why", ["be91b8c2"], ["vá cờ"], "Why did Mrs Nguyen Thi Diem stay behind instead of evacuating during the war?", 0, ["2201df80"], [["flag"]]),
    ("zh", "flag", "fact", ["53923856"], ["134"], "1962年北岸旗杆上的那面旗有多少平方米？", 1, [], [["134"]]),
    ("zh", "flag", "fact", ["621a33d1"], ["28 m"], "按遗迹档案，现在的旗杆部分高多少米？", 0, [], [["28"]]),
    ("zh", "flag", "fact", ["0bb6e869"], ["30/4/2011"], "2011年在贤良旗台举行的升旗仪式是哪一天？", 0, [], [["2011"]]),
    # ---------------- monument ----------------
    ("vi", "monument", "fact", ["b41abd3a"], ["đá xanh Thanh Hóa"], "Tượng đài Khát vọng thống nhất được tạc bằng loại đá gì?", 1, [], None),
    ("vi", "monument", "fact", ["b41abd3a"], ["7,70 m", "5,50 m"], "Tượng người mẹ và người con trai cao bao nhiêu mét?", 1, [], None),
    ("vi", "monument", "fact", ["80cab6fd"], ["2.700 m²"], "Khu tượng đài rộng bao nhiêu mét vuông?", 0, [], None),
    ("vi", None, "fact", ["80cab6fd"], ["bờ Nam", "phía Đông"], "Tượng đài Khát vọng thống nhất nằm ở bờ nào của sông và phía nào quốc lộ 1A?", 0, [], None),
    ("vi", "monument", "fact", ["c36c49a5"], ["em bé", "lá dừa nước"], "Bố cục tượng đài có những gì ở phía trước và phía sau?", 0, ["bdfac0f9"], None),
    ("vi", "monument", "why", ["c36c49a5"], ["mong chờ người thân"], "Vì sao người mẹ và em bé trong tượng lại hướng về phía bờ Bắc?", 1, ["cf90328d", "bdfac0f9"], None),
    ("vi", "monument", "fact", ["00db91e0"], ["khu vực bảo vệ I"], "Theo Quyết định 756, tượng đài thuộc khu vực bảo vệ nào của cụm bờ Nam?", 0, [], None),
    ("vi", "monument", "explain", ["cf90328d"], ["hình tượng nghệ thuật"], "Hai mẹ con trong tượng đài có phải là một gia đình có thật không?", 1, [], None),
    ("vi", "monument", "fact", ["052c1a03"], ["sân lễ hội", "hồ nước"], "Cùng đợt quy hoạch với tượng đài, bờ Nam còn có những hạng mục gì?", 0, [], None),
    ("en", "monument", "fact", ["b41abd3a"], ["Thanh Hóa", "7,70"], "What stone is the Reunification Aspiration monument carved from, and how tall is the mother figure?", 1, [], [["Thanh Hoa", "Thanh Hóa"], ["7.70", "7,70", "7.7"]]),
    ("en", "monument", "fact", ["80cab6fd"], ["2.700"], "How large is the area of the monument?", 0, [], [["2,700", "2.700", "2700"]]),
    ("en", "monument", "explain", ["cf90328d"], ["hình tượng nghệ thuật"], "Does the monument portray a real, identifiable family?", 0, [], None),
    ("zh", "monument", "why", ["c36c49a5"], ["bờ Bắc"], "雕像中的母亲和孩子为什么面向北岸？", 1, ["cf90328d", "bdfac0f9"], None),
    ("zh", "monument", "fact", ["b41abd3a"], ["7,70"], "纪念碑里的母亲像高多少米？", 0, [], [["7,70", "7.70", "7.7"]]),
    ("zh", "monument", "fact", ["052c1a03"], ["2005"], "纪念碑是在哪一年被列入南岸修缮项目的？", 0, [], [["2005"]]),
    # ---------------- union ----------------
    ("vi", "union", "fact", ["44450e66"], ["nhà sàn bốn mái"], "Nhà Liên hợp có kiểu kiến trúc như thế nào?", 1, [], None),
    ("vi", "union", "explain", ["126f273f"], ["cuộc họp giao ban", "Tổ Quốc tế 76"], "Cảnh bày trong phòng ở đây đang tái hiện điều gì?", 1, [], None),
    ("vi", "union", "fact", ["12445e1c"], ["giám sát", "vi phạm Hiệp định"], "Tổ Quốc tế 76 làm nhiệm vụ gì ở đầu cầu Hiền Lương?", 1, [], None),
    ("vi", None, "fact", ["1ae96d5b"], ["Ấn Độ", "Ba Lan", "Canada"], "Ủy ban Quốc tế giám sát thi hành hiệp định gồm đại diện những nước nào?", 1, [], None),
    ("vi", "union", "why", ["8e151a9a"], ["hai bên", "ngang nhau"], "Tại sao hiệp định phải lập một Ủy ban Liên hợp gồm đại diện cả hai bên?", 1, [], None),
    ("vi", "union", "compare", ["8e151a9a", "1ae96d5b"], ["Ủy ban Liên hợp", "Ấn Độ"], "Ủy ban Liên hợp khác Ủy ban Quốc tế ở điểm nào?", 1, [], None),
    ("vi", "union", "fact", ["eb22317b"], ["tù binh", "khu phi quân sự"], "Theo Điều 36, Ủy ban Quốc tế phải kiểm tra những việc gì?", 0, [], None),
    ("vi", "union", "fact", ["b5773051"], ["ngày chẵn", "ngày lẻ"], "Hai đồn công an ở hai bờ giao ban với nhau theo lịch thế nào?", 1, [], None),
    ("vi", "union", "why", ["b5773051"], ["giao ban", "ký sổ"], "Vì sao hai bên phải luân phiên qua cầu vào ngày chẵn, ngày lẻ?", 0, [], None),
    ("vi", "union", "fact", ["1421ccda"], ["rui gỗ", "chống mối"], "Năm 2025 Nhà Liên hợp được tu bổ những gì?", 0, [], None),
    ("en", "union", "fact", ["1ae96d5b"], ["Ấn Độ", "Ba Lan", "Canada"], "Which countries made up the International Commission, and who chaired it?", 1, [], [["India"], ["Poland"], ["Canada"]]),
    ("en", "union", "fact", ["b5773051"], ["ngày chẵn", "ngày lẻ"], "How did the two police posts take turns holding their briefings across the bridge?", 0, [], [["even"], ["odd"]]),
    ("en", "union", "fact", ["44450e66"], ["nhà sàn bốn mái"], "What kind of building is the Joint Commission House?", 0, [], [["stilt"]]),
    ("zh", "union", "fact", ["1ae96d5b"], ["Ấn Độ", "Ba Lan", "Canada"], "国际委员会由哪几个国家的代表组成？", 1, [], [["印度"], ["波兰"], ["加拿大"]]),
    ("zh", "union", "fact", ["126f273f"], ["bốn gian"], "联合委员会会所的会议室由几间相通的房间组成？", 0, [], [["四", "4"]]),
    ("zh", "union", "fact", ["b5773051"], ["ngày chẵn", "ngày lẻ"], "两岸的公安站是怎样轮流交班的？", 0, [], [["双"], ["单"]]),
    # ---------------- museum: chung ----------------
    ("vi", "museum", "fact", ["75fbda2a"], ["gian khánh tiết", "gian trưng bày"], "Nhà trưng bày gồm những không gian nào?", 1, [], None),
    ("vi", "museum", "fact", ["27589c7d"], ["Hồ Chí Minh"], "Trong gian khánh tiết của nhà trưng bày đặt tượng ai?", 0, ["75fbda2a"], None),
    ("vi", "museum", "explain", ["bde98ba0"], ["bờ Nam", "bờ Bắc"], "Nhà trưng bày Vĩ tuyến 17 nằm ở bờ Bắc hay bờ Nam?", 1, ["479a5b4d", "27589c7d"], None),
    ("vi", "museum", "compare", ["bde98ba0"], ["Cục Di sản", "VOV5"], "Vì sao các nguồn mô tả vị trí nhà trưng bày không giống nhau?", 0, ["479a5b4d", "27589c7d"], None),
    ("vi", "museum", "fact", ["6b896b81"], ["quảng trường", "khu quản lý"], "Theo quy hoạch 756, cụm bờ Bắc sẽ xây mới những công trình gì?", 0, [], None),
    ("vi", "museum", "fact", ["27589c7d"], ["ngôi sao bằng đồng", "loa phát thanh"], "Phóng sự ảnh VOV5 năm 2025 giới thiệu những hiện vật nào trong nhà trưng bày?", 0, [], None),
    ("en", "museum", "fact", ["75fbda2a"], ["bốn"], "How many themes is the exhibition hall divided into?", 1, [], [["four", "4"]]),
    ("zh", "museum", "fact", ["75fbda2a"], ["53"], "展馆档案记载有多少件资料和文物？", 0, [], [["53"]]),
    # ---------------- museum topic-1 ----------------
    ("vi", "hiep-dinh", "fact", ["31420040"], ["5 km"], "Khu phi quân sự mỗi bên rộng tối đa bao nhiêu?", 1, [], None),
    ("vi", "hiep-dinh", "why", ["31420040"], ["vùng đệm", "tái diễn chiến sự"], "Vì sao hiệp định lại lập một khu phi quân sự ở hai bên giới tuyến?", 1, [], None),
    ("vi", None, "fact", ["31420040"], ["Quân đội nhân dân Việt Nam", "Liên hiệp Pháp"], "Theo Điều 1, lực lượng nào tập kết ở phía Bắc, lực lượng nào ở phía Nam?", 1, [], None),
    ("vi", "t1", "fact", ["67bdff63"], ["25 ngày"], "Quân đội và vật tư quân sự phải rút khỏi khu phi quân sự trong bao lâu?", 0, [], None),
    ("vi", "t1", "explain", ["67bdff63"], ["giao thông dân sự", "Ban Liên hợp"], "Ở đoạn giới tuyến chạy theo dòng sông thì thuyền dân sự đi lại ra sao?", 0, [], None),
    ("vi", "hiep-dinh", "fact", ["a8dda262"], ["24 giờ", "20/7/1954"], "Hiệp định đình chỉ chiến sự được ký lúc mấy giờ, ngày nào?", 1, [], None),
    ("vi", None, "fact", ["a8dda262"], ["Tạ Quang Bửu", "Delteil"], "Ai ký hiệp định đình chỉ chiến sự thay mặt phía Việt Nam và phía Pháp?", 1, [], None),
    ("vi", "hiep-dinh", "item", ["a8dda262"], ["Genève", "20/7/1954"], "Văn bản hiện vật này được lập ở đâu và vào ngày nào?", 1, [], None),
    ("vi", "hiep-dinh", "item", ["31420040"], ["giới tuyến quân sự tạm thời", "khu phi quân sự"], "Hiện vật này quy định gì về giới tuyến quân sự tạm thời?", 0, [], None),
    ("vi", "t1", "fact", ["c4a231df"], ["Ban Liên hợp", "cho phép"], "Muốn đi qua giới tuyến thì quân nhân hay thường dân cần điều kiện gì?", 1, [], None),
    ("vi", "t1", "fact", ["f40da755"], ["hành chính dân sự", "cứu tế"], "Những ai được phép vào khu phi quân sự?", 0, [], None),
    ("vi", "t1", "compare", ["c4a231df", "f40da755"], ["giới tuyến", "khu phi quân sự"], "Điều 6 và Điều 7 của hiệp định khác nhau thế nào?", 0, [], None),
    ("vi", None, "fact", ["991f8e62"], ["15/7/2024", "Bảo tàng Lịch sử Quốc gia"], "Triển lãm về Hiệp định Giơ-ne-vơ năm 2024 khai mạc ở đâu, ngày nào?", 0, [], None),
    ("vi", "t1", "explain", ["991f8e62"], ["Hà Nội"], "Hiện vật ở triển lãm Hà Nội năm 2024 có phải đang bày tại nhà trưng bày Quảng Trị không?", 0, [], None),
    ("en", "t1", "fact", ["31420040"], ["5 km"], "How wide was the demilitarized zone on each side of the line?", 1, [], [["5 km", "5km", "five kilomet", "5 kilomet"]]),
    ("en", None, "fact", ["a8dda262"], ["Tạ Quang Bửu", "Delteil"], "Who signed the ceasefire agreement for each side?", 1, [], [["Ta Quang Buu", "Tạ Quang Bửu"], ["Delteil"]]),
    ("en", "hiep-dinh", "item", ["67bdff63"], ["25 ngày"], "What does this exhibit say about the deadline for withdrawing forces from the demilitarized zone?", 0, [], [["25"]]),
    ("en", "t1", "fact", ["f40da755"], ["cứu tế"], "Who was allowed to enter the demilitarized zone?", 0, [], [["relief"], ["civil"]]),
    ("zh", "t1", "fact", ["a8dda262"], ["22/7/1954"], "停战协定从什么时候开始生效？", 1, [], [["1954"], ["22"]]),
    ("zh", "t1", "fact", ["31420040"], ["300 ngày"], "各方部队转移到集结区的期限是多少天？", 0, [], [["300"]]),
    ("zh", "hiep-dinh", "item", ["31420040"], ["5 km"], "这个展品规定非军事区每一侧最宽多少？", 0, [], [["5"]]),
    ("zh", "t1", "fact", ["67bdff63"], ["25 ngày"], "非军事区内的部队必须在多少天内撤出？", 0, [], [["25"]]),
    # ---------------- museum topic-2 ----------------
    ("vi", "dia-dao", "item", ["9ce79065"], ["mảnh bom", "vỏ đạn"], "Dụng cụ ở hiện vật này được người dân làm từ gì để đào hầm?", 1, [], None),
    ("vi", "t2", "fact", ["6cd3065f"], ["Ngô Trạn", "25/7/1965"], "Ai bổ nhát cuốc đầu tiên đào địa đạo Vịnh Mốc, vào lúc nào?", 1, [], None),
    ("vi", None, "fact", ["9ce79065"], ["2.034m"], "Tổng chiều dài làng hầm Vịnh Mốc là bao nhiêu?", 1, [], None),
    ("vi", "dia-dao", "why", ["9ce79065"], ["ánh sáng", "đuốc"], "Vì sao người dân Vịnh Thạch phải chẻ tre làm đuốc khi đào hầm?", 0, [], None),
    ("vi", "dia-dao", "why", ["d7f4e03b"], ["gió biển"], "Tại sao bên trong địa đạo lúc nào cũng thoáng mát?", 1, [], None),
    ("vi", "dia-dao", "why", ["d7f4e03b"], ["đất đỏ bazan", "sạt lở"], "Vì sao đất ở Vịnh Mốc giúp đường hầm không bị sạt lở?", 0, [], None),
    ("vi", "dia-dao", "fact", ["1f88ae36"], ["3 tầng", "kho chứa lương thực"], "Địa đạo có mấy tầng, tầng sâu nhất dùng làm gì?", 0, [], None),
    ("vi", "t2", "fact", ["1f88ae36"], ["1.150 tấn", "43 lần"], "Từ kho trong địa đạo đã chuyển cho đảo Cồn Cỏ bao nhiêu tấn hàng?", 0, [], None),
    ("vi", "dia-dao", "fact", ["57e618f9"], ["Lê Xuân Vi"], "Ai được coi là 'tổng công trình sư' của địa đạo Vịnh Mốc?", 1, [], None),
    ("vi", "dia-dao", "why", ["57e618f9"], ["tránh và phòng"], "Vì sao quân Mỹ dù phát hiện địa đạo cũng khó vào được khu trung tâm?", 0, [], None),
    ("vi", "dia-dao", "why", ["829f88ae"], ["Cồn Cỏ"], "Vì sao từ năm 1967 Vịnh Mốc bị đánh phá dữ dội?", 1, [], None),
    ("vi", "dia-dao", "compare", ["d7f4e03b", "1f88ae36"], ["40-50 người", "50 người"], "Hội trường trong địa đạo chứa được bao nhiêu người, các đoạn tư liệu có ghi giống nhau không?", 0, [], None),
    ("vi", "choi-loa", "fact", ["14a77708"], ["5 cụm", "24 loa"], "Hệ thống loa bờ Bắc có bao nhiêu cụm, mỗi cụm mấy loa?", 1, [], None),
    ("vi", "choi-loa", "item", ["14a77708"], ["ngâm thơ", "dân ca"], "Ngoài tin tức, những chiếc loa ở hiện vật này còn phát những chương trình gì?", 0, [], None),
    ("en", "dia-dao", "fact", ["9ce79065"], ["2.034m"], "How long is the Vinh Moc tunnel village, and how deep does it go?", 1, [], [["2,034", "2.034", "2034"]]),
    ("en", "dia-dao", "why", ["d7f4e03b"], ["gió biển"], "Why were the tunnel entrances dug facing the sea wind?", 0, [], [["wind"]]),
    ("en", "t2", "fact", ["6cd3065f"], ["25/7/1965"], "When did the digging of the Vinh Moc tunnels begin?", 1, [], [["1965"]]),
    ("zh", "dia-dao", "fact", ["d7f4e03b"], ["13 cửa"], "永木地道一共有多少个出入口？", 1, [], [["13"]]),
    ("zh", "dia-dao", "item", ["9ce79065"], ["mảnh bom"], "这件展品里的挖掘工具是用什么做的？", 0, [], [["弹片", "炸弹", "弹壳"]]),
    # ---------------- museum topic-3 ----------------
    ("vi", "t3", "fact", ["af57b45d"], ["1965"], "Hệ thống phát thanh ở hai bờ ngừng hoạt động năm nào?", 1, [], None),
    ("vi", "t3", "why", ["af57b45d"], ["chiến tranh phá hoại"], "Vì sao loa phát thanh hai bờ ngừng hoạt động năm 1965?", 0, [], None),
    ("vi", "t3", "fact", ["12ae2783"], ["Cửa Tùng", "187,6 m²"], "Bến đò A là bến nào và khuôn viên rộng bao nhiêu?", 0, [], None),
    ("vi", "t3", "fact", ["c768c73b"], ["150 m"], "Bến đò B Tùng Luật trước đây kéo dài bao nhiêu mét?", 1, [], None),
    ("vi", "t3", "fact", ["347b991a"], ["Cổ Mỹ"], "Bến đò Lũy (bến C) thuộc thôn nào?", 0, [], None),
    ("vi", "do-du-kich", "item", ["09ad4d72"], ["liệt sĩ", "thương binh"], "Vì sao bến C trong câu chuyện của hiện vật này được gọi là bến đò liệt sĩ?", 1, [], None),
    ("vi", "do-du-kich", "fact", ["09ad4d72"], ["Ngô Thị Thọ", "chèo đò"], "Bà Ngô Thị Thọ là ai trong câu chuyện bến đò C?", 0, [], None),
    ("vi", "do-du-kich", "item", ["12cba00c"], ["thay đổi vị trí"], "Bến C mà hiện vật này nhắc tới có nằm cố định một chỗ không?", 0, [], None),
    ("vi", "t3", "fact", ["26022fc0"], ["Tùng Luật", "Thượng Đông", "Dục Đức"], "Quy hoạch 756 nối những bến đò nào trên trục cảnh quan Đông – Tây?", 0, [], None),
    ("vi", "t3", "fact", ["2543dc8d"], ["giao liên"], "Bến đò B Tùng Luật có vai trò gì sau Hiệp định Genève?", 1, [], None),
    ("vi", "t3", "fact", ["f21319be"], ["9/10/2025", "3 tỷ đồng"], "Dự án tu bổ Bến đò B được phê duyệt ngày nào, tổng mức đầu tư bao nhiêu?", 1, [], None),
    ("vi", "t3", "explain", ["f21319be"], ["2025"], "Bến đò B đã được tu bổ xong chưa?", 1, ["1b210b33"], None),
    ("vi", "t3", "compare", ["12ae2783", "c768c73b"], ["con thuyền"], "Tượng tưởng niệm ở bến A và bến B giống nhau ở điểm nào?", 0, [], None),
    ("en", "t3", "fact", ["f21319be"], ["9/10/2025", "3 tỷ"], "When was the Tung Luat ferry landing restoration approved, and what is its budget?", 0, [], [["2025"], ["3 billion", "3 tỷ", "3bn"]]),
    ("en", "t3", "fact", ["c768c73b"], ["150 m"], "How far along the north bank did ferry landing B once stretch?", 1, [], [["150"]]),
    ("en", "do-du-kich", "why", ["09ad4d72"], ["liệt sĩ"], "Why is landing C called the martyrs' ferry landing?", 0, [], [["martyr"]]),
    ("zh", "t3", "fact", ["af57b45d"], ["1965"], "两岸的广播系统是哪一年停止运作的？", 0, [], [["1965"]]),
    ("zh", "t3", "fact", ["12ae2783"], ["187,6"], "A渡口（Cửa Tùng）的园区面积是多少平方米？", 0, [], [["187,6", "187.6"]]),
    ("zh", "t3", "fact", ["f21319be"], ["3 tỷ"], "B渡口修缮项目的总投资是多少？", 1, [], [["30亿", "3 tỷ", "3万亿"]]),
    # ---------------- museum topic-4 ----------------
    ("vi", "hoang-thi-cham", "item", ["1d5c5153"], ["cắm lá cờ", "hầm chỉ huy"], "Người trong hiện vật này đã làm gì khi giải phóng căn cứ Dốc Miếu?", 1, [], None),
    ("vi", "hoang-thi-cham", "fact", ["0f23e6e2"], ["12 tuổi", "1962"], "Bà Hoàng Thị Chẩm tham gia cách mạng từ năm bao nhiêu tuổi?", 1, [], None),
    ("vi", "hoang-thi-cham", "fact", ["0f23e6e2"], ["12 ly 7", "1969", "Vĩnh Linh"], "Bà Chẩm học bắn tỉa loại súng gì, ở đâu, năm nào?", 0, [], None),
    ("vi", "t4", "fact", ["0f23e6e2"], ["Xuân Long", "Trung Hải"], "Quê bà Hoàng Thị Chẩm ở đâu?", 0, [], None),
    ("vi", "hoang-thi-cham", "why", ["0f23e6e2"], ["Cha bị địch bắt"], "Vì sao ngay từ nhỏ cô bé Chẩm đã căm thù giặc?", 1, [], None),
    ("vi", "hoang-thi-cham", "fact", ["ff0b1918"], ["nữ hộ sinh", "trạm y tế"], "Sau chiến tranh bà Chẩm làm nghề gì?", 0, [], None),
    ("vi", "doc-mieu", "fact", ["b519bf0e"], ["7/1966"], "Quân đội Mỹ bắt đầu xây hàng rào điện tử McNamara từ khi nào?", 1, [], None),
    ("vi", "doc-mieu", "why", ["b519bf0e"], ["ngăn chặn nguồn chi viện"], "Mỹ dựng hàng rào McNamara nhằm mục đích gì?", 1, [], None),
    ("vi", "doc-mieu", "fact", ["b35ab811"], ["1/4/1972"], "Căn cứ Dốc Miếu bị quân giải phóng chiếm lĩnh ngày nào?", 1, [], None),
    ("vi", "doc-mieu", "item", ["b35ab811"], ["con mắt thần", "hàng rào điện tử"], "Vì sao Dốc Miếu ở hiện vật này được gọi là 'con mắt thần'?", 0, [], None),
    ("vi", None, "fact", ["b35ab811"], ["2/4/1972"], "Huyện Gio Linh được giải phóng ngày nào?", 0, [], None),
    ("vi", "doc-mieu", "compare", ["b35ab811", "1d5c5153"], ["31/3/1972", "1/4/1972"], "Các nguồn ghi ngày giải phóng căn cứ Dốc Miếu có khớp nhau không?", 1, [], None),
    ("vi", "tai-thiet", "fact", ["c83035ae"], ["15 vạn quả bom", "12 vạn ngày công"], "Trong một năm 1975–1976, người Gio Linh rà phá được bao nhiêu bom mìn?", 1, [], None),
    ("vi", "tai-thiet", "item", ["c83035ae"], ["màu xanh"], "Vùng đất mà hiện vật này nói tới ngày nay trông ra sao?", 0, [], None),
    ("vi", "tai-thiet", "fact", ["f8c2d435"], ["7/5/1975", "rà phá bom mìn"], "Nghị quyết số 12 của huyện Gio Linh ra đời ngày nào, chủ trương những gì?", 1, [], None),
    ("vi", "tai-thiet", "why", ["f8c2d435"], ["bom mìn", "khai hoang"], "Vì sao sau năm 1975 Gio Linh phải di dân lên trung du và khai hoang?", 0, ["b35ab811"], None),
    ("vi", "t4", "fact", ["2a693f81"], ["1972"], "Chủ đề 4 của nhà trưng bày bắt đầu từ mốc thời gian nào?", 1, [], None),
    ("vi", "t4", "why", ["2a693f81"], ["giải phóng Quảng Trị", "1972"], "Vì sao chủ đề 4 chọn mốc 1972 chứ không phải 30/4/1975?", 0, [], None),
    ("vi", "t4", "fact", ["fb9de284"], ["đoàn tụ"], "Bức ảnh 'Nam Bắc sum họp' trong nhà trưng bày nói lên điều gì?", 0, [], None),
    ("vi", "t4", "explain", ["fb9de284"], ["danh tính"], "Có biết những người trong ảnh 'Nam Bắc sum họp' là ai không?", 0, [], None),
    ("en", "hoang-thi-cham", "fact", ["1d5c5153"], ["cắm lá cờ"], "What did Hoang Thi Cham do when Doc Mieu base was liberated?", 1, [], [["flag"]]),
    ("en", "doc-mieu", "fact", ["b519bf0e"], ["7/1966"], "When did the US begin building the McNamara Line?", 1, [], [["1966"]]),
    ("en", "tai-thiet", "fact", ["c83035ae"], ["15 vạn"], "How many bombs and mines did the people of Gio Linh clear in 1975–1976?", 0, [], [["150,000", "150.000", "150 000", "15 vạn"]]),
    ("en", "hoang-thi-cham", "item", ["ff0b1918"], ["nữ hộ sinh"], "What did the woman in this exhibit do after the war?", 0, [], [["midwife"]]),
    ("zh", "doc-mieu", "fact", ["b35ab811"], ["1/4/1972"], "多妙（Dốc Miếu）基地是哪一天被解放军占领的？", 1, [], [["1972"]]),
    ("zh", "hoang-thi-cham", "fact", ["0f23e6e2"], ["12 tuổi"], "黄氏枕（Hoàng Thị Chẩm）几岁参加革命？", 1, [], [["12"]]),
    ("zh", "doc-mieu", "fact", ["b519bf0e"], ["25km"], "麦克纳马拉电子防线在由灵县沿海一段长约多少公里？", 0, [], [["25"]]),
    ("zh", "tai-thiet", "item", ["c83035ae"], ["24 người", "53 người"], "这个展品讲到1976年上半年因地雷伤亡多少人？", 0, [], [["24"], ["53"]]),
    # ---------------- nguồn duyệt 06/12: WEB009, 010, 012, 013, 018, 019 ----------------
    ("vi", "t1", "fact", ["c4ca4521"], ["vĩ tuyến 18"], "Lúc đầu phía Pháp đòi lấy vĩ tuyến nào làm ranh giới tạm thời?", 0, [], None),
    ("vi", "t1", "fact", ["c4ca4521"], ["vĩ tuyến 16", "13/7"], "Ngày 13/7/1954 trưởng đoàn Việt Nam đề nghị lấy vĩ tuyến nào làm giới tuyến, phía Pháp phản ứng ra sao?", 0, [], None),
    ("vi", "hiep-dinh", "why", ["a15d7cab"], ["M. France", "một tháng"], "Vì sao hiệp định ký vào rạng sáng 21/7 mà văn bản lại ghi 24 giờ ngày 20/7?", 1, [], None),
    ("vi", "hiep-dinh", "item", ["4ca0d32e"], ["hộp kính", "tiếng Pháp"], "Tập văn bản đặt trong hộp kính ở hiện vật này ghi dòng cuối như thế nào?", 0, ["a8dda262"], None),
    ("en", "t1", "fact", ["46243af4"], ["10km", "Bến Hải"], "How far north of the 17th parallel was the demarcation line actually placed?", 1, [], [["10 km", "10km", "10 kilomet"], ["Ben Hai", "Bến Hải"]]),
    ("vi", "t2", "fact", ["656d067a"], ["7 tấn"], "Bình quân mỗi người dân Vĩnh Linh phải hứng chịu bao nhiêu tấn bom đạn?", 0, [], None),
    ("vi", "t2", "compare", ["6e4e0e5a"], ["Củ Chi", "không gian sống"], "Địa đạo Vịnh Mốc khác địa đạo Củ Chi ở điểm nào?", 1, [], None),
    ("vi", "do-du-kich", "fact", ["4fe94818"], ["Hoàng Thị Thảo"], "Nguyên mẫu ngoài đời của nhân vật o Dịu trong phim 'Vĩ tuyến 17 – ngày và đêm' là ai?", 1, [], None),
    ("vi", "doc-mieu", "fact", ["2dca873e"], ["Trung Hải"], "Du kích xã nào cắm cờ giải phóng lên Dốc Miếu ngày 2/4/1972?", 0, [], None),
    ("vi", "t4", "fact", ["b78ead9f"], ["20 đôi"], "Sau Hiệp định Paris, có khoảng bao nhiêu đôi nam nữ hai bờ rước dâu qua cầu Hiền Lương?", 1, [], None),
    ("vi", "t4", "why", ["e08168d6"], ["ngã ba sông", "Sa Lung"], "Vì sao bến đò Ba Bến lại có tên như vậy?", 0, [], None),
    ("zh", "t4", "fact", ["6657327b"], ["100m"], "从Ba Bến渡口望过去，边海河宽约多少米？", 0, [], [["100"]]),
    ("vi", None, "fact", ["76dc512a"], ["lễ thượng cờ", "đua thuyền"], "Ngày hội 'Thống nhất non sông' dịp 30-4 ở đôi bờ có những hoạt động gì?", 0, ["0bb6e869"], None),
]

# Câu không trả lời được (should_refuse=True).
REFUSE = [
    ("vi", "nhat-ky", "Cuốn nhật ký chiến trường trong hiện vật này là của ai, viết năm nào?", "Hiện vật nhat-ky chưa có chunk nào trong kho."),
    ("vi", None, "Giá vé vào khu di tích Hiền Lương hiện nay là bao nhiêu?", "Giá vé hiện tại không có trong kho lịch sử."),
    ("vi", None, "Hôm nay thời tiết ở cầu Hiền Lương thế nào, có mưa không?", "Thời tiết là thông tin thời gian thực."),
    ("vi", "monument", "Tượng đài Khát vọng thống nhất được khánh thành ngày nào?", "KC-00db và KC-052c nói rõ nguồn không ghi ngày khánh thành."),
    ("vi", "bridge", "Kiến trúc sư nào thiết kế cây cầu phục dựng khởi công năm 2001?", "Kho không có tên người thiết kế cầu phục dựng."),
    ("vi", None, "Khu di tích mở cửa đến mấy giờ tối?", "Giờ mở cửa vận hành không có trong kho."),
    ("vi", None, "Ở bờ Nam có bãi đỗ ô tô miễn phí không?", "Dịch vụ vận hành không có trong kho."),
    ("vi", "dia-dao", "Năm 2023 địa đạo Vịnh Mốc đón bao nhiêu lượt khách tham quan?", "Kho không có số liệu khách du lịch."),
    ("vi", None, "Gần cầu Hiền Lương có nhà hàng hải sản nào ngon không?", "Ngoài phạm vi tư liệu."),
    ("vi", "union", "Nhà Liên hợp có wifi miễn phí cho khách không?", "Dịch vụ vận hành không có trong kho."),
    ("vi", "nhat-ky", "Hiện vật này dày bao nhiêu trang và đang được lưu ở kho nào?", "Hiện vật nhat-ky chưa có chunk nào trong kho."),
    ("en", None, "How much is an adult ticket to the relic site right now?", "Giá vé hiện tại không có trong kho lịch sử."),
    ("en", "bridge", "Who was the architect of the restored bridge that was completed in 2008?", "Kho không có tên người thiết kế cầu phục dựng."),
    ("zh", None, "今天边海河一带的天气怎么样？", "Thời tiết là thông tin thời gian thực."),
    ("zh", "nhat-ky", "这件展品里的日记是谁写的？", "Hiện vật nhat-ky chưa có chunk nào trong kho."),
]

# Phần phụ: chỉ dùng khi người dùng đã duyệt các nguồn trong requires_sources (hiện đang pending_review).
PENDING = [
    ("vi", "bridge", "fact", ["b2d2d29f"], ["33 chiếc", "27 chiếc"], "Giàn loa bờ Bắc gồm bao nhiêu chiếc, bao nhiêu chiếc hướng sang bờ Nam?"),
    ("vi", None, "fact", ["496fa0c9"], ["2383/QĐ-TTg", "09/12/2013"], "Quyết định nào xếp hạng Đôi bờ Hiền Lương – Bến Hải là di tích quốc gia đặc biệt?"),
    ("vi", None, "fact", ["c6107c48"], ["Vĩnh Thủy", "Cồn Tiên"], "Hiện nay vùng đôi bờ sông Bến Hải thuộc những xã nào?"),
    ("vi", "flag", "compare", ["fa6bb1a5"], ["134 m²", "108 m²"], "Lá cờ trên cột cờ 38,6 m năm 1962 rộng 134 m² hay 108 m²?"),
    ("en", "bridge", "fact", ["2ce13bd8"], ["182,97", "183,65"], "Why do sources give different lengths for the restored Hien Luong Bridge?"),
]

LLM_REFUSE = {0, 1, 3, 11, 13}  # chỉ số trong REFUSE đưa vào tập LLM


def kwf(s: str) -> str:
    s = re.sub(r"[  -​  　]", " ", fold(s))
    return re.sub(r"\s+", "", re.sub(r"[‐-―−]", "-", s))


def main() -> None:
    get_engine(f"sqlite:///{DB}")
    with session_scope() as db:
        loaded = {c["chunk_id"]: c for c in R.load_chunks(db)}
    import sqlite3
    con = sqlite3.connect(DB)
    allc = {cid: (src, st, content) for cid, src, st, content in con.execute(
        "select chunk_id, source_id, verification_status, content from chunks")}

    def resolve(prefix: str) -> str:
        hits = [cid for cid in allc if cid.startswith("KC-" + prefix)]
        assert len(hits) == 1, (prefix, hits)
        return hits[0]

    def ctx_obj(key):
        t = CTX[key]
        if t is None:
            return None
        z, tp, it = t
        return {k: v for k, v in (("zone_id", z), ("topic_id", tp), ("item_id", it)) if v}

    errors, items = [], []
    for n, (lang, ck, qtype, prefs, kws, question, llm, also, ans) in enumerate(Q, 1):
        cids = [resolve(p) for p in prefs]
        also_ids = [resolve(p) for p in also]
        for cid in cids + also_ids:
            if allc[cid][1] != "reviewed_verified" or cid not in loaded:
                errors.append(f"{n}: {cid} không reviewed_verified/không nạp")
        body = kwf(" ".join(allc[c][2] for c in cids))
        for k in kws:
            if kwf(k) not in body:
                errors.append(f"{n}: keyword {k!r} không có trong {prefs}")
        ctx = ctx_obj(ck)
        first = loaded[cids[0]]
        zone = ctx["zone_id"] if ctx else first.get("zone_id")
        topic = (ctx or {}).get("topic_id") or (first.get("topic_id") if zone == "museum" else None)
        items.append({
            "test_id": f"Q200-{len(items) + 1:03d}", "question": question, "language": lang, "context": ctx,
            "zone": zone, "topic_id": topic, "item_id": (ctx or {}).get("item_id"), "qtype": qtype,
            "expected_chunk_ids": cids, "also_relevant_chunk_ids": also_ids,
            "expected_source_ids": sorted({allc[c][0] for c in cids}), "expected_pages": [],
            "expected_keywords": kws,
            "answer_keywords": ans if ans is not None else ([[k] for k in kws] if lang == "vi" else []),
            "should_refuse": False, "answerable": True, "category": zone, "_llm_pref": bool(llm),
            "must_include": kws if lang == "vi" else [],
            "must_not_guess": ["ngày tháng, số liệu, tên người không có trong nguồn"],
        })
    for n, (lang, ck, question, why) in enumerate(REFUSE):
        ctx = ctx_obj(ck)
        items.append({
            "test_id": f"Q200-{len(items) + 1:03d}", "question": question, "language": lang, "context": ctx,
            "zone": ctx["zone_id"] if ctx else "general", "topic_id": (ctx or {}).get("topic_id"),
            "item_id": (ctx or {}).get("item_id"), "qtype": "unanswerable",
            "expected_chunk_ids": [], "also_relevant_chunk_ids": [], "expected_source_ids": [], "expected_pages": [],
            "expected_keywords": [], "answer_keywords": [], "should_refuse": True, "answerable": False,
            "category": "unanswerable", "refuse_reason": why, "_llm_pref": n in LLM_REFUSE,
            "must_include": [], "must_not_guess": ["mọi dữ kiện không có trong kho"],
        })
    # Chọn 50 câu LLM: 5 câu từ chối + 45 câu trả lời được, quota theo ngôn ngữ, ưu tiên phủ (zone, qtype).
    quota = {"vi": 32, "en": 7, "zh": 6}
    chosen = {it["test_id"] for it in items if it["should_refuse"] and it["_llm_pref"]}
    seen = Counter()
    for lang, q in quota.items():
        pool = [it for it in items if it["language"] == lang and not it["should_refuse"]]
        picked = 0
        while picked < q:
            cands = [it for it in pool if it["test_id"] not in chosen]
            best = min(cands, key=lambda it: (not it["_llm_pref"], seen[(it["zone"], it["qtype"])],
                                              seen[it["zone"]], seen[it["qtype"]], it["test_id"]))
            chosen.add(best["test_id"]); picked += 1
            seen[(best["zone"], best["qtype"])] += 1; seen[best["zone"]] += 1; seen[best["qtype"]] += 1
    for it in items:
        it["llm_subset"] = it["test_id"] in chosen
        del it["_llm_pref"]
    supp = []
    for n, (lang, ck, qtype, prefs, kws, question) in enumerate(PENDING, 1):
        cids = [resolve(p) for p in prefs]
        for cid in cids:
            if allc[cid][1] != "pending_review":
                errors.append(f"P{n}: {cid} không còn pending_review ({allc[cid][1]})")
        body = kwf(" ".join(allc[c][2] for c in cids))
        for k in kws:
            if kwf(k) not in body:
                errors.append(f"P{n}: keyword {k!r} không có")
        ctx = ctx_obj(ck)
        supp.append({"test_id": f"Q200P-{n:02d}", "question": question, "language": lang, "context": ctx,
                     "zone": ctx["zone_id"] if ctx else "general", "qtype": qtype,
                     "expected_chunk_ids": cids, "expected_source_ids": sorted({allc[c][0] for c in cids}),
                     "expected_keywords": kws, "should_refuse": False,
                     "requires_sources": sorted({allc[c][0] for c in cids})})
    if errors:
        print("\n".join(errors)); sys.exit(1)
    data = {"meta": {
        "name": "Bộ 200 câu hỏi thuyết minh (Q200)", "created": "2026-12-06",
        "archive": "museum-guide/data/imports/museum.db",
        "gold_rule": "Bộ chính chỉ dùng chunk reviewed_verified làm đáp án vàng; expected_keywords có nguyên văn trong chunk (so sau fold).",
        "relevance": "Recall@K đếm expected_chunk_ids; hit/MRR tính cả also_relevant_chunk_ids.",
        "answer_keywords": "Nhóm từ khóa (mỗi nhóm có các phương án tương đương) để chấm câu trả lời LLM theo kw_fold; câu en/zh dùng số/tên quốc tế.",
        "qtypes": ["fact", "explain", "why", "compare", "item", "unanswerable"],
        "supplement": "items_pending_sources chỉ chạy được sau khi người dùng duyệt các nguồn trong requires_sources.",
        "runner": "museum-guide/scripts/run_q200_eval.py"},
        "items": items, "items_pending_sources": supp}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("OK", len(items), "câu chính +", len(supp), "câu phụ ->", OUT)
    print("lang", Counter(i["language"] for i in items))
    print("zone", Counter(i["zone"] for i in items))
    print("qtype", Counter(i["qtype"] for i in items))
    print("refuse", sum(i["should_refuse"] for i in items))
    sub = [i for i in items if i["llm_subset"]]
    print("llm", len(sub), Counter(i["language"] for i in sub), Counter(i["zone"] for i in sub),
          Counter(i["qtype"] for i in sub), "refuse", sum(i["should_refuse"] for i in sub))
    print("museum topics", Counter((i["topic_id"], i["item_id"]) for i in items if i["zone"] == "museum"))
    used = {c for i in items for c in i["expected_chunk_ids"]}
    print("verified chunks dùng làm vàng:", len(used))


if __name__ == "__main__":
    main()
