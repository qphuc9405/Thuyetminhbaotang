import type { ZoneId } from './data';
import type { Lang } from './i18n';

type Qs = Record<Lang, string[]>;

// Nguyên văn mục `questions` trong docs/frontend/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md – không tự dịch lại.
export const suggestedQuestions: Record<ZoneId | 'home', Qs> = {
  home: {
    vi: ['Khu di tích Vĩ tuyến 17 có gì nổi bật?', 'Vì sao sông Bến Hải trở thành giới tuyến?', 'Tôi nên bắt đầu tham quan từ đâu?'],
    en: ['What is special about the 17th Parallel relic site?', 'Why did the Ben Hai River become the demarcation line?', 'Where should I start my visit?'],
    zh: ['十七度线遗址有什么特别之处？', '为什么边海河成为分界线？', '我应该从哪里开始参观？'],
  },
  bridge: {
    vi: ['Vì sao cầu Hiền Lương có hai màu?', 'Cầu Hiền Lương được xây lần đầu khi nào?', '"Đổi bờ ngày chẵn, ngày lẻ" là gì?', 'Cầu ngày nay có phải cầu gốc không?'],
    en: ['Why did Hien Luong Bridge have two colours?', 'When was Hien Luong Bridge first built?', 'What was "changing banks on even and odd days"?', "Is today's bridge the original one?"],
    zh: ['贤良桥为什么有两种颜色？', '贤良桥最早是什么时候建造的？', '什么是“逢双日、单日互换河岸”？', '现在的桥是原来的那座吗？'],
  },
  flag: {
    vi: ['Cuộc chọi cờ ở Hiền Lương diễn ra thế nào?', 'Ai đã may và vá cờ ở Kỳ đài?', 'Cột cờ cao nhất là bao nhiêu mét?', 'Chuyện gì xảy ra với cột cờ năm 1967?'],
    en: ['How did the flag contest at Hien Luong unfold?', 'Who sewed and mended the flags at the Flag Tower?', 'How tall was the highest flagpole?', 'What happened to the flagpole in 1967?'],
    zh: ['贤良的“斗旗”是怎样进行的？', '谁为旗台缝制和缝补国旗？', '最高的旗杆有多少米？', '1967年旗杆发生了什么？'],
  },
  museum: {
    vi: ['Nhà trưng bày có những chủ đề nào?', 'Hiệp định Genève quy định gì về vĩ tuyến 17?', 'Loa phát thanh ở hai bờ dùng để làm gì?', 'Bến đò trên sông Bến Hải có vai trò gì?'],
    en: ['What themes does the exhibition hall cover?', 'What did the Geneva Agreement set out for the 17th parallel?', 'What were the loudspeakers on both banks used for?', 'What role did the ferry landings on the Ben Hai play?'],
    zh: ['展厅有哪些主题？', '日内瓦协定对十七度线作了哪些规定？', '两岸的广播喇叭有什么用途？', '边海河上的渡口起了什么作用？'],
  },
  monument: {
    vi: ['Tượng đài Khát vọng thống nhất có ý nghĩa gì?', 'Tượng được làm bằng chất liệu gì?', 'Vì sao tượng hướng về bờ Bắc?', 'Bờ Nam được tôn tạo khi nào?'],
    en: ['What does the Aspiration for Reunification Monument mean?', 'What is the statue made of?', 'Why does the statue face the north bank?', 'When was the south bank restored?'],
    zh: ['渴望统一纪念碑有什么意义？', '雕像是用什么材料做的？', '雕像为什么面向北岸？', '南岸是什么时候修缮的？'],
  },
  union: {
    vi: ['Nhà Liên hợp dùng để làm gì?', 'Tổ Quốc tế 76 là gì?', 'Muốn qua giới tuyến thời đó cần điều kiện gì?', 'Nhà Liên hợp ngày nay có phải nhà gốc không?'],
    en: ['What was the Joint Commission House used for?', 'What was International Team 76?', 'What did people need to cross the line at that time?', "Is today's Joint Commission House the original building?"],
    zh: ['联合委员会会所是做什么用的？', '第76国际小组是什么？', '当时越过分界线需要什么条件？', '现在的会所是原来的建筑吗？'],
  },
};

// Nguyên văn mục `questions_by_topic` (Nhà trưng bày). Chỉ giữ câu đã kiểm chứng trả lời đúng trọng tâm bằng /api/chat
// ở cả 3 ngôn ngữ (kiểm ngày 28/11/2026, context.topic_id tương ứng). Câu không đạt bị bỏ hẳn, không sửa nội dung:
//  topic-1 "Muốn qua giới tuyến cần giấy tờ gì?" (lạc đề cả 3 ngôn ngữ)
//  topic-2 "Cuộc "chọi loa" diễn ra thế nào?" (en: thiếu căn cứ) · "Cuộc "chọi màu sơn" trên cầu là gì?" (zh: trả lời sai)
//  topic-3 cả 3 câu (zh: thiếu căn cứ; vi/en lạc đề)
//  topic-4 cả 3 câu (en/zh: thiếu căn cứ, hoặc 3 ngôn ngữ đưa ra mốc năm khác nhau)
// Chủ đề không còn câu nào dùng gợi ý chung của Nhà trưng bày.
export const questionsByTopic: Record<string, Qs> = {
  'topic-1': {
    vi: ['Hiệp định Giơ-ne-vơ được ký khi nào?', 'Khu phi quân sự rộng bao nhiêu?'],
    en: ['When was the Geneva Agreement signed?', 'How wide was the demilitarized zone?'],
    zh: ['日内瓦协定是什么时候签订的？', '非军事区有多宽？'],
  },
  'topic-2': {
    vi: ['Người dân Vĩnh Linh đào địa đạo để làm gì?'],
    en: ['Why did the people of Vinh Linh dig tunnels?'],
    zh: ['永灵人民为什么挖地道？'],
  },
};

/** Câu xã giao: trả lời ngay ở frontend, không gọi backend. */
const SMALL_TALK = /^(xin chào|chào( bạn)?|hello|hi|hey|你好|您好|bạn là ai|bạn là gì|who are you|你是谁|cảm ơn( bạn)?|cám ơn( bạn)?|thanks?( you)?|谢谢(你|您)?)$/i;
export const isSmallTalk = (q: string) => SMALL_TALK.test(q.trim().replace(/[\s!.?？！。,，~]+$/u, '').trim());

/** Gợi ý chưa hỏi (so sánh không phân biệt hoa thường và khoảng trắng). */
export function remainingQuestions(list: string[] | undefined, asked: string[], n?: number): string[] {
  const norm = (s: string) => s.trim().toLowerCase().replace(/\s+/g, ' ');
  const seen = new Set(asked.map(norm));
  const left = (list ?? []).filter(q => !seen.has(norm(q)));
  return n === undefined ? left : left.slice(0, n);
}
