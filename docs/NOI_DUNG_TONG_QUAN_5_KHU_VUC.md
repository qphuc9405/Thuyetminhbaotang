# NỘI DUNG TỔNG QUAN 5 KHU VỰC

> Tài liệu nguồn nội dung 3 ngôn ngữ (VI/EN/ZH) cho giao diện frontend (`frontend/src/i18n.tsx`, `frontend/src/suggestedQuestions.ts`).
> Soạn ngày 28/11/2026. Mọi dữ kiện đều lấy từ kho tư liệu của dự án và đã ghi nguồn.

## Quy ước (đọc trước khi dùng)

1. **Khuôn cố định:** mỗi khu vực có đúng 7 mục theo thứ tự `title`, `short`, `description`, `highlights`, `questions`, `sources`, `constraints`.
2. **Ánh xạ sang code:**

| Mục trong file | Đưa vào đâu |
|---|---|
| `title` | `ZONE_TEXT[id].title` trong `frontend/src/i18n.tsx` và `zones[].title` (vi) trong `data.ts`. Chỉ sửa nếu khác với code hiện tại |
| `short` | `ZONE_TEXT[id].short` (3 ngôn ngữ) và `zones[].short` (vi) |
| `description` | Key mới `ZONE_TEXT[id].description` (3 ngôn ngữ) và `zones[].description` (vi) |
| `highlights` | Tuỳ chọn: hiện dạng danh sách trong popup địa điểm, dưới `description` |
| `questions` | `suggestedQuestions[id][lang]` trong `frontend/src/suggestedQuestions.ts` |
| `sources` | Không đưa vào giao diện. Dùng để kiểm chứng |
| `constraints` | Quy tắc nội dung. **Không được viết** những điều bị cấm ở mục này |

3. **ID khu vực:** `home`, `bridge`, `flag`, `museum`, `monument`, `union`, khớp với `ZoneId` trong code.
4. **Giữ nguyên văn** câu chữ, số liệu và tên riêng ở cả 3 ngôn ngữ. Không viết thêm dữ kiện mới.
5. **Thuật ngữ thống nhất** dùng trong toàn bộ app:

| vi | en | zh |
|---|---|---|
| Cầu Hiền Lương | Hien Luong Bridge | 贤良桥 |
| Sông Bến Hải | Ben Hai River | 边海河 |
| Kỳ đài Hiền Lương | Hien Luong Flag Tower | 贤良旗台 |
| Nhà trưng bày Vĩ tuyến 17 | 17th Parallel Exhibition Hall | 十七度线展厅 |
| Tượng đài Khát vọng thống nhất | Aspiration for Reunification Monument | 渴望统一纪念碑 |
| Nhà Liên hợp | Joint Commission House | 联合委员会会所 |
| Hiệp định Genève | Geneva Agreement | 日内瓦协定 |
| giới tuyến quân sự tạm thời | provisional military demarcation line | 临时军事分界线 |
| khu phi quân sự | demilitarized zone | 非军事区 |
| Tổ Quốc tế 76 | International Team 76 | 第76国际小组 |
| Vĩnh Linh | Vinh Linh | 永灵 |

---

## home: Lời chào chung

### title
- vi: Di tích Đôi bờ Hiền Lương – Bến Hải
- en: Hien Luong – Ben Hai Relic Site
- zh: 贤良—边海两岸遗址

### description
→ thay `homeIntroText` trong `i18n.tsx`

- vi: Chào mừng bạn đến Khu di tích quốc gia đặc biệt Đôi bờ Hiền Lương – Bến Hải. Theo Hiệp định Genève ký tháng 7 năm 1954, sông Bến Hải ở vĩ tuyến 17 trở thành giới tuyến quân sự tạm thời, hai bên bờ là khu phi quân sự rộng không quá 5 km mỗi bên. Giới tuyến được dự định chỉ tồn tại tạm thời, nhưng hai miền đã chia cắt hơn hai mươi năm, cho đến ngày thống nhất 30/4/1975. Ngày nay, cầu Hiền Lương là trục nối Kỳ đài ở bờ Bắc với Tượng đài Khát vọng thống nhất ở bờ Nam. Hãy chọn một địa điểm trên bản đồ để nghe câu chuyện của từng nơi.
- en: Welcome to the Hien Luong – Ben Hai Special National Relic Site. Under the Geneva Agreement signed in July 1954, the Ben Hai River at the 17th parallel became a provisional military demarcation line, with a demilitarized zone of no more than 5 km on each bank. The line was meant to be temporary, yet the two halves of the country stayed divided for more than twenty years, until reunification on 30 April 1975. Today, Hien Luong Bridge links the Flag Tower on the north bank with the Aspiration for Reunification Monument on the south bank. Choose a place on the map to hear its story.
- zh: 欢迎来到贤良—边海两岸特别国家级遗址。根据1954年7月签订的日内瓦协定，北纬17度线上的边海河成为临时军事分界线，两岸各设宽度不超过5公里的非军事区。这条分界线原本只是临时的，但南北两地却分隔了二十多年，直到1975年4月30日国家统一。如今，贤良桥连接着北岸的贤良旗台和南岸的渴望统一纪念碑。请在地图上选择一个地点，收听那里的故事。

### questions
- vi: Khu di tích Vĩ tuyến 17 có gì nổi bật? | Vì sao sông Bến Hải trở thành giới tuyến? | Tôi nên bắt đầu tham quan từ đâu?
- en: What is special about the 17th Parallel relic site? | Why did the Ben Hai River become the demarcation line? | Where should I start my visit?
- zh: 十七度线遗址有什么特别之处？ | 为什么边海河成为分界线？ | 我应该从哪里开始参观？

### sources
Hiệp định đình chỉ chiến sự ở Việt Nam, Chương I, Điều 1 · Hồ sơ di tích Cục Di sản văn hóa (trục Bắc – Nam) · TTXVN, "Cầu Hiền Lương – biểu tượng cho khát vọng thống nhất non sông".

### constraints
- Không gọi giới tuyến là "biên giới".

---

## bridge: Cầu Hiền Lương

### title
- vi: Cầu Hiền Lương
- en: Hien Luong Bridge
- zh: 贤良桥

### short
- vi: Cây cầu hai màu sơn nối đôi bờ giới tuyến
- en: The two-coloured bridge across the dividing line
- zh: 横跨分界线的双色桥

### description
- vi: Cầu Hiền Lương bắc qua sông Bến Hải, đúng nơi giới tuyến quân sự tạm thời đi qua sau năm 1954. Cây cầu chứng kiến thời chia cắt là cầu do công binh Pháp bắc lại năm 1952, dài 178 m, gồm 7 nhịp thép, mặt lát ván gỗ. Sau Hiệp định Genève, cầu bị chia đôi ở chính giữa: nửa phía Bắc có 450 tấm ván, nửa phía Nam có 444 tấm. Cuối năm 1958, phía Bắc đề nghị sơn cả cầu một màu nhưng không được đáp lại; đến tháng 1 năm 1959, mỗi nửa cầu mang một màu riêng. Trong chiến tranh, cầu bị bom Mỹ đánh sập. Cây cầu khách đi qua hôm nay được phục dựng theo thiết kế năm 1952, khánh thành năm 2008, với lan can hai màu xanh và vàng gợi lại ký ức chia cắt.
- en: Hien Luong Bridge spans the Ben Hai River exactly where the provisional military demarcation line ran after 1954. The bridge that witnessed the division was rebuilt by French army engineers in 1952: 178 m long, with 7 steel spans and a wooden plank deck. After the Geneva Agreement it was split down the middle, with 450 planks on the northern half and 444 on the southern half. In late 1958 the North proposed painting the whole bridge one colour but received no reply; by January 1959 each half had its own colour. During the war the bridge was destroyed by American bombs. The bridge visitors cross today was rebuilt to the 1952 design and opened in 2008; its blue and yellow railings recall the years of division.
- zh: 贤良桥横跨边海河，正位于1954年后临时军事分界线经过的地方。见证分裂岁月的这座桥由法国工兵于1952年重建，全长178米，共7孔钢桁架，桥面铺木板。日内瓦协定之后，桥从正中被一分为二：北半部有450块木板，南半部有444块。1958年底，北方提议将整座桥漆成同一种颜色，但未获回应；到1959年1月，两半桥各自漆上了不同的颜色。战争期间，桥被美军炸毁。游客今天走过的桥按照1952年的设计复建，于2008年落成，蓝黄两色的栏杆唤起人们对分裂岁月的记忆。

### highlights
- vi: Vạch giữa cầu, nơi từng là ranh giới hai miền | Câu chuyện "cây cầu hai màu sơn" (1958–1959) | Đổi bờ ngày chẵn, ngày lẻ giữa đồn Hiền Lương và đồn Xuân Hòa | Bưu thiếp "năm dòng chữ" gửi người thân qua cầu
- en: The line in the middle of the bridge that once divided the two zones | The story of the two-coloured bridge (1958–1959) | Changing banks on even and odd days between the Hien Luong and Xuan Hoa posts | The five-line postcards sent to relatives across the bridge
- zh: 桥中央曾划分南北的分界线 | “双色桥”的故事（1958–1959） | 贤良哨所与春和哨所逢双日、单日互换河岸 | 经桥传递给亲人的“五行字”明信片

### questions
- vi: Vì sao cầu Hiền Lương có hai màu? | Cầu Hiền Lương được xây lần đầu khi nào? | "Đổi bờ ngày chẵn, ngày lẻ" là gì? | Cầu ngày nay có phải cầu gốc không?
- en: Why did Hien Luong Bridge have two colours? | When was Hien Luong Bridge first built? | What was "changing banks on even and odd days"? | Is today's bridge the original one?
- zh: 贤良桥为什么有两种颜色？ | 贤良桥最早是什么时候建造的？ | 什么是“逢双日、单日互换河岸”？ | 现在的桥是原来的那座吗？

### sources
Sách *Đôi bờ giới tuyến (1954–1967)*, tr. 98, 155, 183–186 · Hồ sơ di tích Cục Di sản văn hóa · CSDL Cục Du lịch Quốc gia Việt Nam · Minh Vượng, *Về lịch sử cầu Hiền Lương*.

### constraints
- **Không** ghi năm cầu bị đánh sập (sách ghi 9/1966, hồ sơ Cục Di sản ghi 1967).
- **Không** ghi nửa nào màu gì trong thời chia cắt (các nguồn mâu thuẫn). Chỉ cầu phục dựng là có lan can xanh và vàng.
- Kích thước 178 m là của cầu năm 1952. Không dùng con số này cho cầu phục dựng.

---

## flag: Kỳ đài Hiền Lương

### title
- vi: Kỳ đài Hiền Lương
- en: Hien Luong Flag Tower
- zh: 贤良旗台

### short
- vi: Cột cờ bờ Bắc và cuộc chọi cờ trên giới tuyến
- en: The north-bank flagpole and the flag contest
- zh: 北岸旗杆与分界线上的“斗旗”

### description
- vi: Kỳ đài Hiền Lương nằm ở bờ Bắc sông Bến Hải, sát đầu cầu. Từ năm 1954, hai bờ giới tuyến diễn ra một cuộc "chọi cờ" bền bỉ. Phía Bắc dựng cột cờ đầu tiên cao 12 m ngày 8/10/1954. Phía Nam xây cột thép 25 m năm 1956, phía Bắc lắp trụ thép 32 m năm 1957, năm 1961 phía Nam nâng cột lên 35 m. Năm 1962, phía Bắc dựng trụ thép ống cao 38,6 m, treo lá cờ rộng 134 m², và sách kể người bờ Nam ở cách 6–8 km vẫn nhìn thấy lá cờ. Gió biển làm cờ rách liên tục: từ năm 1956 đến 1967, phía Bắc đã dùng 267 lá cờ. Ngày 2/8/1967, cột cờ bị bom đạn Mỹ đánh gãy, nhưng ngay hôm sau một cột cờ bằng gỗ đã được dựng lên để cờ tiếp tục tung bay.
- en: Hien Luong Flag Tower stands on the north bank of the Ben Hai River, right by the bridge. From 1954 the two banks waged a long-running "flag contest". The North raised its first flagpole, 12 m tall, on 8 October 1954. The South built a 25 m steel pole in 1956, the North put up a 32 m steel mast in 1957, and in 1961 the South raised its pole to 35 m. In 1962 the North erected a 38.6 m steel-tube mast flying a flag of 134 m²; the book says people on the south bank could see it from 6–8 km away. Sea winds kept tearing the flags: between 1956 and 1967 the North used 267 flags. On 2 August 1967 the mast was brought down by American bombing, but the very next day a wooden pole went up so the flag could keep flying.
- zh: 贤良旗台位于边海河北岸，紧挨桥头。从1954年起，分界线两岸展开了一场持久的“斗旗”。1954年10月8日，北方竖起第一根旗杆，高12米。南方于1956年建起25米高的钢旗杆，北方于1957年立起32米高的钢管旗杆，1961年南方又把旗杆加高到35米。1962年，北方竖起高38.6米的钢管旗杆，悬挂面积134平方米的国旗；书中记载，南岸6至8公里外的人们仍能看见这面旗。海风不断把旗吹破：1956年至1967年间，北方共用了267面国旗。1967年8月2日，旗杆被美军炸断，但第二天一根木制旗杆就立了起来，让国旗继续飘扬。

### highlights
- vi: Cuộc chọi cờ: từ 12 m lên 38,6 m (1954–1962) | Mẹ Ngô Thị Diệm ở lại khâu vá cờ, được phong Anh hùng Lực lượng vũ trang nhân dân năm 2007 | Ông Nguyễn Đức Lãng may gần 30 lá cờ mỗi năm, từ năm 1965 may trong hầm trú ẩn | Đêm cột cờ gãy (2–3/8/1967)
- en: The flag contest: from 12 m to 38.6 m (1954–1962) | Mother Ngô Thị Diệm, who stayed to mend the flags, named Hero of the People's Armed Forces in 2007 | Mr Nguyễn Đức Lãng, who sewed nearly 30 flags a year, working in a shelter from 1965 | The night the flagpole fell (2–3 August 1967)
- zh: “斗旗”：从12米到38.6米（1954–1962） | 吴氏艳母亲留下来缝补国旗，2007年被授予人民武装力量英雄称号 | 阮德朗先生每年缝制近30面国旗，1965年起在防空洞里缝制 | 旗杆倒下的那一夜（1967年8月2–3日）

### questions
- vi: Cuộc chọi cờ ở Hiền Lương diễn ra thế nào? | Ai đã may và vá cờ ở Kỳ đài? | Cột cờ cao nhất là bao nhiêu mét? | Chuyện gì xảy ra với cột cờ năm 1967?
- en: How did the flag contest at Hien Luong unfold? | Who sewed and mended the flags at the Flag Tower? | How tall was the highest flagpole? | What happened to the flagpole in 1967?
- zh: 贤良的“斗旗”是怎样进行的？ | 谁为旗台缝制和缝补国旗？ | 最高的旗杆有多少米？ | 1967年旗杆发生了什么？

### sources
Sách *Đôi bờ giới tuyến (1954–1967)*, tr. 188–192 · Hồ sơ di tích Cục Di sản văn hóa · Báo Quân đội nhân dân · Báo Văn Hóa, *Người may cờ kết nối hàng triệu trái tim* · Báo Nhân Dân (longform về cột cờ).

### constraints
- **Không** ghi chiều cao kỳ đài hiện nay (hồ sơ ghi phần cột 28 m, khác cột lịch sử 38,6 m).
- Cột năm 1957 dùng số **32 m** theo sách. Không dùng 34,5 m.
- Tên người vá cờ: **Ngô Thị Diệm** (sách lưu ý một số tài liệu cũ ghi là Nguyễn Thị Diệm).

---

## museum: Nhà trưng bày Vĩ tuyến 17

### title
- vi: Nhà trưng bày Vĩ tuyến 17
- en: 17th Parallel Exhibition Hall
- zh: 十七度线展厅

### short
- vi: Tư liệu, hiện vật về hơn hai mươi năm giới tuyến
- en: Documents and artefacts from two decades of division
- zh: 二十余年分界岁月的资料与文物

### description
- vi: Nhà trưng bày "Vĩ tuyến 17 và khát vọng thống nhất" kể lại lịch sử đôi bờ Hiền Lương – Bến Hải qua ảnh, tài liệu và hiện vật. Ở gian khánh tiết có tượng Chủ tịch Hồ Chí Minh và mảng phù điêu. Gian trưng bày chính chia thành bốn chủ đề nối tiếp nhau: Hiệp định Genève và sự hình thành giới tuyến; cuộc đấu tranh của quân dân Vĩnh Linh nơi tuyến đầu; cuộc đấu tranh của đồng bào phía Nam vĩ tuyến 17; và vùng giới tuyến sau ngày giải phóng Quảng Trị năm 1972. Trong số hiện vật có hình ảnh người mẹ vá cờ, một ngôi sao bằng đồng và chiếc loa phát thanh gợi lại "cuộc chiến âm thanh" hai bờ. Đây là nơi nên ghé đầu tiên để nắm bối cảnh trước khi ra cầu và kỳ đài.
- en: The exhibition "The 17th Parallel and the Aspiration for Reunification" tells the history of the Hien Luong – Ben Hai banks through photographs, documents and artefacts. The reception hall holds a statue of President Hồ Chí Minh and a relief panel. The main hall follows four themes in sequence: the Geneva Agreement and the creation of the demarcation line; the struggle of the people and soldiers of Vinh Linh on the front line; the struggle of the people south of the 17th parallel; and the border area after the liberation of Quang Tri in 1972. Among the artefacts are an image of a mother mending the flag, a bronze star and a loudspeaker that recalls the "battle of sound" between the two banks. It is the best place to start, to understand the background before visiting the bridge and the Flag Tower.
- zh: 展览“十七度线与统一的渴望”通过照片、文献和文物讲述贤良—边海两岸的历史。礼宾厅内有胡志明主席塑像和浮雕。主展厅依次分为四个主题：日内瓦协定与分界线的形成；永灵军民在前线的斗争；十七度线以南人民的斗争；以及1972年广治解放后的分界地区。展品中有母亲缝补国旗的画面、一颗铜星和一只广播喇叭，让人回想起两岸之间的“声音之战”。建议首先参观这里，了解历史背景后再去桥和旗台。

### highlights
- vi: Gian khánh tiết với tượng Chủ tịch Hồ Chí Minh và phù điêu | Bốn chủ đề: Chia cắt, Lũy thép Vĩnh Linh, Khát vọng thống nhất của đồng bào bờ Nam, Sau giải phóng 1972 | Hệ thống loa: bờ Bắc có 5 cụm trên khoảng 1.500 m, mỗi cụm 24 loa, hoạt động đến năm 1965 | Đò vượt sông và du kích bờ Nam (chủ đề 3)
- en: The reception hall with the statue of President Hồ Chí Minh and a relief | Four themes: Division, Vinh Linh's steel rampart, the South's aspiration for reunification, after liberation in 1972 | The loudspeakers: 5 clusters of 24 speakers each along about 1,500 m of the north bank, in use until 1965 | Ferries and southern guerrillas (theme 3)
- zh: 设有胡志明主席塑像与浮雕的礼宾厅 | 四个主题：分裂、永灵钢铁堡垒、南岸同胞的统一渴望、1972年解放之后 | 广播喇叭：北岸约1500米内设5组，每组24只，一直使用到1965年 | 渡船与南岸游击队（主题3）

### questions
- vi: Nhà trưng bày có những chủ đề nào? | Hiệp định Genève quy định gì về vĩ tuyến 17? | Loa phát thanh ở hai bờ dùng để làm gì? | Bến đò trên sông Bến Hải có vai trò gì?
- en: What themes does the exhibition hall cover? | What did the Geneva Agreement set out for the 17th parallel? | What were the loudspeakers on both banks used for? | What role did the ferry landings on the Ben Hai play?
- zh: 展厅有哪些主题？ | 日内瓦协定对十七度线作了哪些规定？ | 两岸的广播喇叭有什么用途？ | 边海河上的渡口起了什么作用？

### questions_by_topic
→ `suggestedQuestions` cho trang chủ đề `#museum/topic-N`. ID chủ đề và hiện vật khớp với `knowledge_base/zones.json`.

- **topic-1** (Hiệp định Giơ-ne-vơ và giới tuyến quân sự tạm thời)
  - vi: Hiệp định Giơ-ne-vơ được ký khi nào? | Khu phi quân sự rộng bao nhiêu? | Muốn qua giới tuyến cần giấy tờ gì?
  - en: When was the Geneva Agreement signed? | How wide was the demilitarized zone? | What papers did people need to cross the line?
  - zh: 日内瓦协定是什么时候签订的？ | 非军事区有多宽？ | 过分界线需要什么证件？
- **topic-2** (Vĩnh Linh và cuộc chiến đấu bảo vệ địa đầu giới tuyến)
  - vi: Người dân Vĩnh Linh đào địa đạo để làm gì? | Cuộc "chọi loa" diễn ra thế nào? | Cuộc "chọi màu sơn" trên cầu là gì?
  - en: Why did the people of Vinh Linh dig tunnels? | How did the loudspeaker contest unfold? | What was the paint contest on the bridge?
  - zh: 永灵人民为什么挖地道？ | “斗喇叭”是怎样进行的？ | 桥上的“斗油漆”是怎么回事？
- **topic-3** (Nhân dân vùng Nam vĩ tuyến 17 và khát vọng thống nhất)
  - vi: Thư từ qua giới tuyến được gửi thế nào? | Ai đã vá cờ ở Vĩnh Linh? | Đò vượt sông Bến Hải chở những ai?
  - en: How were letters sent across the line? | Who mended the flags in Vinh Linh? | Who did the ferries across the Ben Hai carry?
  - zh: 跨越分界线的书信是怎样寄送的？ | 谁在永灵缝补国旗？ | 边海河上的渡船运送过哪些人？
- **topic-4** (Vĩ tuyến 17 sau giải phóng Quảng Trị năm 1972)
  - vi: Chuyện gì xảy ra ở Dốc Miếu năm 1972? | Sau năm 1972, người dân tái thiết quê hương thế nào? | Đôi bờ sum họp khi nào?
  - en: What happened at Doc Mieu in 1972? | How did people rebuild after 1972? | When were the two banks reunited?
  - zh: 1972年狗庙发生了什么？ | 1972年以后人们如何重建家园？ | 两岸什么时候团圆？

### sources
Hồ sơ di tích Cục Di sản văn hóa (gian khánh tiết, bốn chủ đề) · VOV5, phóng sự ảnh 7/2025 · Phan Tuấn Dũng, *Cuộc chiến âm thanh bên cầu Hiền Lương lịch sử*, tr. 107–108 · Hiệp định đình chỉ chiến sự ở Việt Nam (HB4524).

### constraints
- **Không** ghi Nhà trưng bày nằm ở bờ Bắc hay bờ Nam (các nguồn mâu thuẫn).
- **Không** ghi con số "53 tài liệu, hiện vật" (đây không phải số kiểm kê hiện tại).
- Nhóm phát triển cần kiểm tra từng câu trong `questions_by_topic` có đoạn tư liệu trả lời được bằng `/api/chat` hoặc bộ eval. Câu nào không trả lời được thì bỏ đi, đừng sửa nội dung để câu đó trả lời được.

---

## monument: Tượng đài Khát vọng thống nhất

### title
- vi: Tượng đài Khát vọng thống nhất
- en: Aspiration for Reunification Monument
- zh: 渴望统一纪念碑

### short
- vi: Người mẹ bờ Nam hướng về phía Bắc chờ đoàn tụ
- en: A southern mother facing north, awaiting reunion
- zh: 南岸母亲面向北方，盼望团圆

### description
- vi: Cụm tượng đài Khát vọng thống nhất nằm ở bờ Nam sông Bến Hải, phía Đông Quốc lộ 1A, trên khuôn viên khoảng 2.700 m². Đây là điểm cuối phía Nam của trục di tích, đối diện Kỳ đài qua cầu Hiền Lương. Tượng tạc bằng đá xanh Thanh Hóa, gồm hình người mẹ miền Nam cao 7,7 m và người con cao 5,5 m, hướng về bờ Bắc. Phía sau là những tàu lá dừa nước, loài cây quen thuộc của miền Nam. Bệ đài có mảng phù điêu ghép từ nhiều khối đá. Tượng đài là một hạng mục trong dự án tôn tạo bờ Nam năm 2005. Hình tượng thể hiện nỗi mong chờ của những gia đình chỉ cách nhau một dòng sông chưa đầy 100 m mà phải xa cách hơn hai mươi năm, và niềm tin vào ngày đất nước thống nhất.
- en: The Aspiration for Reunification Monument stands on the south bank of the Ben Hai River, east of National Highway 1A, on grounds of about 2,700 m². It is the southern end of the site's axis, facing the Flag Tower across Hien Luong Bridge. Carved from Thanh Hoa blue stone, it shows a southern mother 7.7 m tall and her child 5.5 m tall, facing the north bank. Behind them rise nipa palm fronds, a plant familiar in the South. The base carries a relief assembled from many stone blocks. The monument was part of the 2005 project to restore the south bank. It expresses the longing of families separated for more than twenty years by a river less than 100 m wide, and their faith in the day the country would be reunited.
- zh: 渴望统一纪念碑群位于边海河南岸、1A号国道东侧，占地约2700平方米。这里是遗址轴线的南端，隔着贤良桥与北岸的旗台相望。雕像以清化青石雕成，表现一位高7.7米的南方母亲和高5.5米的孩子，面向北岸。他们身后是南方常见的水椰叶。基座上有由多块石材拼成的浮雕。纪念碑是2005年南岸修缮工程的一部分。雕像表达了被一条宽不到100米的河流分隔二十多年的家庭的思念，以及对国家统一之日的信念。

### highlights
- vi: Người mẹ và con hướng về bờ Bắc, nơi có người thân | Lá dừa nước làm nền, biểu tượng miền Nam | Phù điêu đá trên bệ đài | Từ đây nhìn qua cầu thấy Kỳ đài bờ Bắc
- en: Mother and child facing the north bank, where their loved ones were | Nipa palm fronds as a backdrop, a symbol of the South | The stone relief on the base | From here you can see the Flag Tower across the bridge
- zh: 母子面向亲人所在的北岸 | 以水椰叶为背景，象征南方 | 基座上的石浮雕 | 从这里可以隔桥望见北岸的旗台

### questions
- vi: Tượng đài Khát vọng thống nhất có ý nghĩa gì? | Tượng được làm bằng chất liệu gì? | Vì sao tượng hướng về bờ Bắc? | Bờ Nam được tôn tạo khi nào?
- en: What does the Aspiration for Reunification Monument mean? | What is the statue made of? | Why does the statue face the north bank? | When was the south bank restored?
- zh: 渴望统一纪念碑有什么意义？ | 雕像是用什么材料做的？ | 雕像为什么面向北岸？ | 南岸是什么时候修缮的？

### sources
Hồ sơ di tích Cục Di sản văn hóa · CSDL Cục Du lịch Quốc gia Việt Nam · VOV (30/4/2020) · Quyết định 756/QĐ-TTg, tr. PDF 4 · Sách *Đôi bờ giới tuyến* (sông rộng chưa đầy 100 m).

### constraints
- Năm 2005 là năm của **dự án tôn tạo**. **Không** viết "khánh thành năm 2005".
- **Không** ghi tên tác giả tượng (kho tư liệu chưa có).

---

## union: Nhà Liên hợp

### title
- vi: Nhà Liên hợp
- en: Joint Commission House
- zh: 联合委员会会所

### short
- vi: Nơi đại diện hai bên họp giao ban thời giới tuyến
- en: Where both sides held their joint meetings
- zh: 双方代表举行联席会议的地方

### description
- vi: Để thi hành Hiệp định Genève, tháng 8 năm 1954, Ban Liên hiệp khu phi quân sự được thành lập, gồm đại diện quân sự của hai bên, làm việc dưới sự giám sát của Tổ Quốc tế 76 để giải quyết các vụ việc trong khu phi quân sự. Theo hiệp định, ai muốn qua giới tuyến đều phải được Ban Liên hợp cho phép. Nhà Liên hợp ở bờ Bắc là nơi diễn ra những cuộc họp giao ban ấy. Công trình hiện nay được phục dựng theo nguyên mẫu cũ: nhà sàn bốn mái, mặt tiền hướng ra Quốc lộ 1A, bên trong chia ba khu. Khu giữa gồm bốn gian liên thông là phòng họp giao ban, nội thất tái hiện một cuộc họp của hai bên dưới sự giám sát của Tổ Quốc tế 76. Năm 2025, nhà được hạ giải từ mái đến sàn để tu bổ các cấu kiện gỗ.
- en: To implement the Geneva Agreement, a Joint Commission for the demilitarized zone was set up in August 1954, made up of military representatives of both sides and working under the supervision of International Team 76 to settle incidents in the zone. Under the agreement, anyone wishing to cross the demarcation line needed the Joint Commission's permission. The Joint Commission House on the north bank is where those regular meetings took place. The present building was rebuilt to the original model: a four-roofed stilt house facing National Highway 1A, divided inside into three sections. The central section, four connected bays, was the meeting room; its interior recreates a meeting of the two sides under the supervision of International Team 76. In 2025 the house was dismantled from roof to floor so its wooden parts could be repaired.
- zh: 为执行日内瓦协定，1954年8月成立了非军事区联合委员会，由双方军事代表组成，在第76国际小组的监督下处理非军事区内发生的事件。根据协定，任何人要越过分界线都必须得到联合委员会的许可。北岸的联合委员会会所就是举行这些例行会议的地方。现在的建筑按原样复建：四坡顶高脚屋，正面朝向1A号国道，内部分为三个区域。中间区域由四间相通的房间组成，是当年的会议室，室内重现了双方在第76国际小组监督下开会的场景。2025年，会所从屋顶到地板被拆解，以修缮木构件。

### highlights
- vi: Phòng họp giao ban tái hiện bàn họp của hai bên và Tổ Quốc tế 76 | Kiến trúc nhà sàn bốn mái phục dựng theo nguyên mẫu | Ban Liên hợp quyết định ai được qua giới tuyến trên cầu Hiền Lương
- en: The recreated meeting room with the two sides and International Team 76 | The four-roofed stilt house rebuilt to the original model | The Joint Commission decided who could cross the line on Hien Luong Bridge
- zh: 重现双方与第76国际小组会谈场景的会议室 | 按原样复建的四坡顶高脚屋 | 联合委员会决定谁可以经贤良桥越过分界线

### questions
- vi: Nhà Liên hợp dùng để làm gì? | Tổ Quốc tế 76 là gì? | Muốn qua giới tuyến thời đó cần điều kiện gì? | Nhà Liên hợp ngày nay có phải nhà gốc không?
- en: What was the Joint Commission House used for? | What was International Team 76? | What did people need to cross the line at that time? | Is today's Joint Commission House the original building?
- zh: 联合委员会会所是做什么用的？ | 第76国际小组是什么？ | 当时越过分界线需要什么条件？ | 现在的会所是原来的建筑吗？

### sources
Sách *Đôi bờ giới tuyến (1954–1967)*, tr. 49, 90 · Hiệp định đình chỉ chiến sự ở Việt Nam, Chương I, Điều 6 · Hồ sơ di tích Cục Di sản văn hóa · Quyết định 756/QĐ-TTg (khu bảo vệ I bờ Bắc) · Báo Nhân Dân, *Đầu tư, bảo tồn Công viên Thống nhất…* (9/2025).

### constraints
- Tên công trình viết là **"Nhà Liên hợp"** (viết hoa chữ L). Chỉ khi nói về tổ chức thành lập năm 1954 mới viết "Ban Liên hiệp khu phi quân sự".
- Sửa lại cách viết cũ "Nhà liên hợp" ở mọi chỗ trong `i18n.tsx`, `data.ts`, `guides.ts`.
