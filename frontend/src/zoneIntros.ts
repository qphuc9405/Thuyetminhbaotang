import type { ZoneId } from './data';
import type { Lang } from './i18n';

/**
 * Bài thuyết minh giới thiệu của từng khu (khoảng 1 phút – 1 phút 30), lời của người hướng dẫn.
 * Bản tiếng Việt đã được duyệt ngày 15/12/2026. Mọi tên, năm, con số lấy từ ZONE_TEXT[zone].description
 * (nội dung đã có nguồn); không thêm sự kiện mới. Bản en/zh dịch sát bản tiếng Việt, dùng cùng thuật ngữ với ZONE_TEXT.
 * Sửa ở đây thì chạy lại `./run.sh precompute-audio` để tạo âm thanh mới.
 */
export const ZONE_INTRO: Record<ZoneId, Record<Lang, string>> = {
  museum: {
    vi: 'Xin chào các bạn, chào mừng các bạn đến với Nhà trưng bày “Vĩ tuyến 17 và khát vọng thống nhất”. Chúng ta bắt đầu hành trình từ đây, vì đây là nơi giúp các bạn nắm được bối cảnh trước khi ra Kỳ đài và cầu Hiền Lương. '
      + 'Qua ảnh, tài liệu và hiện vật, nhà trưng bày kể lại lịch sử đôi bờ Hiền Lương – Bến Hải. Ở gian khánh tiết, các bạn sẽ gặp tượng Chủ tịch Hồ Chí Minh cùng mảng phù điêu. '
      + 'Bước vào gian trưng bày chính, câu chuyện được chia thành bốn chủ đề nối tiếp nhau. Chủ đề thứ nhất nói về Hiệp định Genève và sự hình thành giới tuyến. Chủ đề thứ hai là cuộc đấu tranh của quân dân Vĩnh Linh nơi tuyến đầu. Chủ đề thứ ba kể về cuộc đấu tranh của đồng bào phía Nam vĩ tuyến 17. Và chủ đề cuối cùng là vùng giới tuyến sau ngày giải phóng Quảng Trị năm 1972. '
      + 'Trên đường đi, xin các bạn để ý vài hiện vật đặc biệt: hình ảnh người mẹ vá cờ, một ngôi sao bằng đồng, và chiếc loa phát thanh gợi lại “cuộc chiến âm thanh” giữa hai bờ. '
      + 'Bây giờ, mời các bạn chạm vào một chủ đề để chúng ta bắt đầu nhé.',
    en: 'Hello everyone, and welcome to the exhibition “The 17th Parallel and the Aspiration for Reunification”. We begin our journey here, because this is the place to understand the background before we go out to the Flag Tower and Hien Luong Bridge. '
      + 'Through photographs, documents and artefacts, the exhibition tells the history of the two banks of Hien Luong and Ben Hai. In the reception hall you will find a statue of President Hồ Chí Minh and a relief panel. '
      + 'In the main hall, the story is divided into four themes that follow one another. The first theme is the Geneva Agreement and the creation of the demarcation line. The second is the struggle of the people and soldiers of Vinh Linh on the front line. The third tells of the struggle of the people south of the 17th parallel. And the last theme is the border area after the liberation of Quang Tri in 1972. '
      + 'Along the way, please look out for a few special artefacts: an image of a mother mending the flag, a bronze star, and a loudspeaker that recalls the “battle of sound” between the two banks. '
      + 'Now, tap a theme and let us begin.',
    zh: '大家好，欢迎来到“十七度线与统一的渴望”展览。我们的旅程从这里开始，因为在前往旗台和贤良桥之前，这里能帮助大家了解历史背景。'
      + '展览通过照片、文献和文物，讲述贤良—边海两岸的历史。在礼宾厅，大家会看到胡志明主席塑像和浮雕。'
      + '走进主展厅，故事分为四个依次相连的主题。第一个主题是日内瓦协定与分界线的形成。第二个主题是永灵军民在前线的斗争。第三个主题讲述十七度线以南人民的斗争。最后一个主题是1972年广治解放后的分界地区。'
      + '参观途中，请留意几件特别的展品：母亲缝补国旗的画面、一颗铜星，以及让人回想起两岸“声音之战”的广播喇叭。'
      + '现在，请点击一个主题，我们开始吧。',
  },
  flag: {
    vi: 'Chào các bạn, trước mặt chúng ta là Kỳ đài Hiền Lương, nằm ở bờ Bắc sông Bến Hải, sát đầu cầu. Nơi đây gắn với một cuộc đấu tranh rất đặc biệt: cuộc “chọi cờ” bền bỉ giữa hai bờ giới tuyến, bắt đầu từ năm 1954. '
      + 'Ngày 8 tháng 10 năm 1954, phía Bắc dựng cột cờ đầu tiên, cao 12 mét. Năm 1956, phía Nam xây cột thép cao 25 mét. Năm 1957, phía Bắc lắp trụ thép cao 32 mét. Năm 1961, phía Nam nâng cột của mình lên 35 mét. Rồi đến năm 1962, phía Bắc dựng trụ thép ống cao 38,6 mét, treo lá cờ rộng 134 mét vuông. Sách kể rằng người dân bờ Nam, ở cách xa sáu đến tám cây số, vẫn nhìn thấy lá cờ ấy. '
      + 'Giữ cho lá cờ tung bay không hề dễ dàng. Gió biển làm cờ rách liên tục: từ năm 1956 đến năm 1967, phía Bắc đã phải dùng tới 267 lá cờ. '
      + 'Ngày 2 tháng 8 năm 1967, cột cờ bị bom đạn Mỹ đánh gãy. Nhưng ngay hôm sau, một cột cờ bằng gỗ đã được dựng lên, để lá cờ tiếp tục tung bay trên bờ Bắc. '
      + 'Còn rất nhiều câu chuyện quanh những lá cờ ở đây. Mời các bạn chọn một câu chuyện để nghe tiếp nhé.',
    en: 'Hello everyone. In front of us is Hien Luong Flag Tower, on the north bank of the Ben Hai River, right by the bridge. This place is linked to a very special struggle: the long-running “flag contest” between the two banks of the demarcation line, which began in 1954. '
      + 'On 8 October 1954, the North raised its first flagpole, 12 metres tall. In 1956, the South built a steel pole 25 metres tall. In 1957, the North put up a steel mast 32 metres tall. In 1961, the South raised its pole to 35 metres. Then in 1962, the North erected a steel-tube mast 38.6 metres tall, flying a flag of 134 square metres. The book says that people on the south bank, six to eight kilometres away, could still see that flag. '
      + 'Keeping the flag flying was not easy. Sea winds kept tearing it: from 1956 to 1967, the North used as many as 267 flags. '
      + 'On 2 August 1967, the mast was brought down by American bombing. But the very next day, a wooden pole was raised so the flag could keep flying over the north bank. '
      + 'There are many more stories about the flags here. Please choose a story to hear next.',
    zh: '大家好，我们面前就是贤良旗台，位于边海河北岸，紧挨桥头。这里与一场非常特别的斗争紧密相连：从1954年开始，分界线两岸展开了一场持久的“斗旗”。'
      + '1954年10月8日，北方竖起第一根旗杆，高12米。1956年，南方建起高25米的钢旗杆。1957年，北方立起高32米的钢管旗杆。1961年，南方把自己的旗杆加高到35米。到了1962年，北方竖起高38.6米的钢管旗杆，悬挂面积134平方米的国旗。书中记载，南岸六到八公里外的人们仍能看见这面旗。'
      + '让国旗一直飘扬并不容易。海风不断把旗吹破：从1956年到1967年，北方一共用了267面国旗。'
      + '1967年8月2日，旗杆被美军炸断。但就在第二天，一根木制旗杆又立了起来，让国旗继续在北岸飘扬。'
      + '关于这里的国旗，还有许多故事。请选择一个故事继续收听吧。',
  },
  bridge: {
    vi: 'Chào các bạn, chúng ta đang đứng ở cầu Hiền Lương, cây cầu bắc qua sông Bến Hải, đúng nơi giới tuyến quân sự tạm thời đi qua sau năm 1954. '
      + 'Cây cầu chứng kiến những năm tháng chia cắt do công binh Pháp bắc lại năm 1952. Cầu dài 178 mét, gồm bảy nhịp thép, mặt cầu lát ván gỗ. Sau Hiệp định Genève, cầu bị chia đôi ngay ở chính giữa: nửa phía Bắc có 450 tấm ván, nửa phía Nam có 444 tấm. Ngày ấy, ai muốn qua giới tuyến đều phải được Ban Liên hợp cho phép. '
      + 'Ngay cả màu sơn của cây cầu cũng trở thành chuyện đấu tranh. Cuối năm 1958, phía Bắc đề nghị sơn cả cây cầu một màu, nhưng đề nghị ấy không được đáp lại. Đến tháng 1 năm 1959, mỗi nửa cầu mang một màu riêng. '
      + 'Trong chiến tranh, cầu bị bom Mỹ đánh sập. Cây cầu các bạn đi qua hôm nay được phục dựng theo thiết kế năm 1952 và khánh thành năm 2008. Lan can hai màu xanh và vàng gợi lại ký ức một thời chia cắt. '
      + 'Khi bước qua cầu, các bạn hãy chậm lại một chút ở chính giữa, nơi cây cầu từng bị chia làm hai nửa. Mời các bạn chọn một câu chuyện để nghe tiếp nhé.',
    en: 'Hello everyone. We are standing at Hien Luong Bridge, which spans the Ben Hai River exactly where the provisional military demarcation line ran after 1954. '
      + 'The bridge that witnessed the years of division was rebuilt by French army engineers in 1952. It was 178 metres long, with seven steel spans and a wooden plank deck. After the Geneva Agreement, the bridge was split right down the middle: the northern half had 450 planks, the southern half 444. In those days, anyone wishing to cross the demarcation line needed the Joint Commission’s permission. '
      + 'Even the colour of the paint became part of the struggle. In late 1958, the North proposed painting the whole bridge one colour, but the proposal received no reply. By January 1959, each half of the bridge had its own colour. '
      + 'During the war, the bridge was destroyed by American bombs. The bridge you cross today was rebuilt to the 1952 design and opened in 2008. Its blue and yellow railings recall the years of division. '
      + 'As you cross, slow down for a moment in the middle, where the bridge was once split in two. Please choose a story to hear next.',
    zh: '大家好，我们正站在贤良桥上。这座桥横跨边海河，正位于1954年后临时军事分界线经过的地方。'
      + '见证分裂岁月的这座桥由法国工兵于1952年重建，全长178米，共七孔钢桁架，桥面铺木板。日内瓦协定之后，桥从正中被一分为二：北半部有450块木板，南半部有444块。那时，任何人要越过分界线都必须得到联合委员会的许可。'
      + '就连桥的油漆颜色也成了斗争的一部分。1958年底，北方提议将整座桥漆成同一种颜色，但未获回应。到1959年1月，两半桥各自漆上了不同的颜色。'
      + '战争期间，桥被美军炸毁。大家今天走过的桥按照1952年的设计复建，于2008年落成。蓝黄两色的栏杆唤起人们对分裂岁月的记忆。'
      + '走过桥的时候，请在桥中央稍作停留，那里就是这座桥曾被一分为二的地方。请选择一个故事继续收听吧。',
  },
  union: {
    vi: 'Xin chào các bạn, đây là Nhà Liên hợp ở bờ Bắc sông Bến Hải, công trình gắn liền với việc thi hành Hiệp định Genève năm 1954. '
      + 'Tháng 8 năm 1954, Ban Liên hiệp khu phi quân sự được thành lập, gồm đại diện quân sự của hai bên. Ban làm việc dưới sự giám sát của Tổ Quốc tế 76, để giải quyết các vụ việc xảy ra trong khu phi quân sự. Theo hiệp định, ai muốn qua giới tuyến đều phải được Ban Liên hợp cho phép. Và ngôi nhà này chính là nơi diễn ra những cuộc họp giao ban ấy. '
      + 'Công trình các bạn thấy hôm nay được phục dựng theo nguyên mẫu cũ: một ngôi nhà sàn bốn mái, mặt tiền hướng ra Quốc lộ 1A, bên trong chia làm ba khu. Khu giữa gồm bốn gian liên thông là phòng họp giao ban. Nội thất ở đây tái hiện một cuộc họp của hai bên, dưới sự giám sát của Tổ Quốc tế 76. '
      + 'Năm 2025, ngôi nhà được hạ giải từ mái đến sàn để tu bổ các cấu kiện gỗ. '
      + 'Khi vào phòng họp, các bạn hãy quan sát cách nội thất tái hiện cuộc họp, để hình dung những buổi giao ban từng diễn ra nơi đây. Mời các bạn xem tiếp phần lịch sử và hình ảnh của Nhà Liên hợp nhé.',
    en: 'Hello everyone. This is the Joint Commission House on the north bank of the Ben Hai River, a building closely tied to the implementation of the 1954 Geneva Agreement. '
      + 'In August 1954, a Joint Commission for the demilitarized zone was set up, made up of military representatives of both sides. It worked under the supervision of International Team 76 to settle incidents in the demilitarized zone. Under the agreement, anyone wishing to cross the demarcation line needed the Joint Commission’s permission. And this house is where those regular meetings took place. '
      + 'The building you see today was rebuilt to the original model: a four-roofed stilt house facing National Highway 1A, divided inside into three sections. The central section, four connected bays, was the meeting room. Its interior recreates a meeting of the two sides under the supervision of International Team 76. '
      + 'In 2025, the house was dismantled from roof to floor so its wooden parts could be repaired. '
      + 'When you enter the meeting room, look at how the interior recreates the meeting, and imagine the sessions once held here. Please go on to the history and photographs of the Joint Commission House.',
    zh: '大家好，这里是边海河北岸的联合委员会会所，这座建筑与1954年日内瓦协定的执行紧密相连。'
      + '1954年8月，非军事区联合委员会成立，由双方军事代表组成。委员会在第76国际小组的监督下工作，处理非军事区内发生的事件。根据协定，任何人要越过分界线都必须得到联合委员会的许可。而这座房子，正是举行这些例行会议的地方。'
      + '大家今天看到的建筑按原样复建：一座四坡顶高脚屋，正面朝向1A号国道，内部分为三个区域。中间区域由四间相通的房间组成，是当年的会议室。室内重现了双方在第76国际小组监督下开会的场景。'
      + '2025年，会所从屋顶到地板被拆解，以修缮木构件。'
      + '走进会议室时，请留意室内如何重现当年的会议，想象一下曾在这里举行的例会。请继续查看联合委员会会所的历史和图片吧。',
  },
  monument: {
    vi: 'Chào các bạn, chúng ta đã đến điểm cuối phía Nam của trục di tích: cụm tượng đài Khát vọng thống nhất, nằm ở bờ Nam sông Bến Hải, phía Đông Quốc lộ 1A. Đối diện nơi này, qua cầu Hiền Lương, là Kỳ đài ở bờ Bắc. '
      + 'Tượng đài nằm trên khuôn viên khoảng 2.700 mét vuông, là một hạng mục trong dự án tôn tạo bờ Nam năm 2005. Tượng được tạc bằng đá xanh Thanh Hóa, gồm hình người mẹ miền Nam cao 7,7 mét và người con cao 5,5 mét, cùng hướng về bờ Bắc. Phía sau là những tàu lá dừa nước, loài cây quen thuộc của miền Nam. Bệ đài có mảng phù điêu ghép từ nhiều khối đá. '
      + 'Hình tượng người mẹ và người con thể hiện nỗi mong chờ của những gia đình chỉ cách nhau một dòng sông chưa đầy 100 mét, mà phải xa cách hơn hai mươi năm, cùng niềm tin vào ngày đất nước thống nhất. '
      + 'Các bạn hãy dành một chút thời gian nhìn theo hướng người mẹ đang hướng về, sang bờ Bắc bên kia sông. Hành trình của chúng ta khép lại tại đây. Cảm ơn các bạn đã đồng hành cùng tôi.',
    en: 'Hello everyone. We have reached the southern end of the site’s axis: the Aspiration for Reunification Monument, on the south bank of the Ben Hai River, east of National Highway 1A. Opposite this spot, across Hien Luong Bridge, stands the Flag Tower on the north bank. '
      + 'The monument stands on grounds of about 2,700 square metres and was part of the 2005 project to restore the south bank. It is carved from Thanh Hoa blue stone and shows a southern mother 7.7 metres tall and her child 5.5 metres tall, both facing the north bank. Behind them rise nipa palm fronds, a plant familiar in the South. The base carries a relief assembled from many stone blocks. '
      + 'The mother and child express the longing of families separated for more than twenty years by a river less than 100 metres wide, and their faith in the day the country would be reunited. '
      + 'Take a moment to look where the mother is looking, across the river to the north bank. Our journey ends here. Thank you for travelling with me.',
    zh: '大家好，我们已经来到遗址轴线的南端：渴望统一纪念碑群。它位于边海河南岸、1A号国道东侧。隔着贤良桥，对面就是北岸的旗台。'
      + '纪念碑占地约2700平方米，是2005年南岸修缮工程的一部分。雕像以清化青石雕成，表现一位高7.7米的南方母亲和高5.5米的孩子，一同面向北岸。他们身后是南方常见的水椰叶。基座上有由多块石材拼成的浮雕。'
      + '母亲和孩子的形象，表达了被一条宽不到100米的河流分隔二十多年的家庭的思念，以及对国家统一之日的信念。'
      + '请花一点时间，顺着母亲凝望的方向，看向河对岸的北岸。我们的旅程就在这里结束了。感谢大家一路同行。',
  },
};
