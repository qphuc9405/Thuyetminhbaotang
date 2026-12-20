import type { ZoneId } from './data';
import type { Lang } from './i18n';

type Qs = Record<Lang, string[]>;

// Nguyên văn mục `questions` trong docs/NOI_DUNG_TONG_QUAN_5_KHU_VUC.md – không tự dịch lại.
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
  donbienphong: {
    vi: ['Đổi bờ ngày chẵn, ngày lẻ là gì?', 'Đồn Công an Hiền Lương làm nhiệm vụ gì?', 'Vì sao đồn phải thay 267 lá cờ?', 'Trụ sở đồn hiện nay có phải công trình gốc không?'],
    en: ['What was changing banks on even and odd days?', 'What duties did the Hien Luong police post carry out?', 'Why did the post have to replace 267 flags?', "Is today's post building the original structure?"],
    zh: ['什么是逢双日、单日互换河岸？', '贤良公安站承担什么任务？', '为什么公安站要更换267面国旗？', '现在的站舍是原来的建筑吗？'],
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

/** Chip ngắn ở panel người hướng dẫn → câu hỏi đầy đủ gửi vào khung trợ lý. */
export type GuideChip = { label: string; question: string };
const L3 = ['vi', 'en', 'zh'] as const;
const chipsFrom = (zone: ZoneId, rows: { at: number; label: Record<Lang, string> }[]) => Object.fromEntries(L3.map(l =>
  [l, rows.map(r => ({ label: r.label[l], question: suggestedQuestions[zone][l][r.at] }))])) as Record<Lang, GuideChip[]>;
const bridgeChips = chipsFrom('bridge', [
  { at: 0, label: { vi: 'Ý nghĩa 2 màu sơn', en: 'Why two colours', zh: '两种颜色的含义' } },
  { at: 1, label: { vi: 'Khám phá lịch sử', en: 'Explore the history', zh: '探索历史' } },
]);
const event1964: Record<Lang, GuideChip> = {
  vi: { label: 'Sự kiện 1964', question: 'Năm 1964 ở đôi bờ Hiền Lương có sự kiện gì?' },
  en: { label: 'Events of 1964', question: 'What happened on the two banks at Hien Luong in 1964?' },
  zh: { label: '1964年的事件', question: '1964年贤良两岸发生了什么事件？' },
};
export const guideChips: Record<ZoneId, Record<Lang, GuideChip[]>> = {
  bridge: Object.fromEntries(L3.map(l => [l, [bridgeChips[l][0], event1964[l], bridgeChips[l][1]]])) as Record<Lang, GuideChip[]>,
  flag: chipsFrom('flag', [
    { at: 0, label: { vi: 'Cuộc chọi cờ', en: 'The flag contest', zh: '“斗旗”经过' } },
    { at: 1, label: { vi: 'Người may, vá cờ', en: 'Who sewed the flags', zh: '谁缝补国旗' } },
    { at: 3, label: { vi: 'Cột cờ năm 1967', en: 'The flagpole in 1967', zh: '1967年的旗杆' } },
  ]),
  museum: chipsFrom('museum', [
    { at: 0, label: { vi: 'Bốn chủ đề', en: 'The four themes', zh: '四个主题' } },
    { at: 1, label: { vi: 'Hiệp định Genève', en: 'Geneva Agreement', zh: '日内瓦协定' } },
    { at: 2, label: { vi: 'Loa hai bờ', en: 'The loudspeakers', zh: '两岸的喇叭' } },
  ]),
  monument: chipsFrom('monument', [
    { at: 0, label: { vi: 'Ý nghĩa tượng đài', en: 'What it means', zh: '纪念碑的意义' } },
    { at: 1, label: { vi: 'Chất liệu tượng', en: 'What it is made of', zh: '雕像材料' } },
    { at: 2, label: { vi: 'Vì sao hướng về Bắc', en: 'Why it faces north', zh: '为何面向北岸' } },
  ]),
  union: chipsFrom('union', [
    { at: 0, label: { vi: 'Công dụng ngôi nhà', en: 'What it was for', zh: '会所的用途' } },
    { at: 1, label: { vi: 'Tổ Quốc tế 76', en: 'International Team 76', zh: '第76国际小组' } },
    { at: 2, label: { vi: 'Qua giới tuyến', en: 'Crossing the line', zh: '越过分界线' } },
  ]),
  donbienphong: chipsFrom('donbienphong', [
    { at: 0, label: { vi: 'Đổi bờ chẵn, lẻ', en: 'Even & odd days', zh: '双单日交班' } },
    { at: 1, label: { vi: 'Nhiệm vụ của đồn', en: 'Duties of the post', zh: '公安站任务' } },
    { at: 3, label: { vi: 'Trụ sở phục dựng', en: 'Restored building', zh: '复建站舍' } },
  ]),
};

/** Bước Tổng quan của Nhà trưng bày; câu đầu gửi nguyên văn câu gợi ý đã kiểm chứng. */
export const museumOverviewChips = Object.fromEntries(L3.map(l => [l, [
  { label: { vi: 'Nhà trưng bày có gì?', en: 'What is in the hall?', zh: '展厅里有什么？' }[l], question: suggestedQuestions.museum[l][0] },
  ...[{ vi: 'Nên xem gian nào trước?', en: 'Which room should I see first?', zh: '应该先看哪个展室？' }[l]].map(q => ({ label: q, question: q })),
]])) as Record<Lang, GuideChip[]>;

/** Chip của từng gian lấy từ questionsByTopic; nhãn rút gọn để vừa một hàng, câu gửi đi vẫn nguyên văn. */
const shortLabels: Record<string, string> = {
  'Hiệp định Giơ-ne-vơ được ký khi nào?': 'Hiệp định ký khi nào?', 'When was the Geneva Agreement signed?': 'When was it signed?', 'How wide was the demilitarized zone?': 'How wide was the DMZ?',
};
export const topicChips = (topicId: string, lang: Lang): GuideChip[] | undefined =>
  questionsByTopic[topicId]?.[lang].map(q => ({ label: shortLabels[q] ?? q, question: q }));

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
