// Chuỗi thuyết minh CỐ ĐỊNH (không phải câu trả lời chat) – một nguồn duy nhất cho giao diện và cho manifest
// tạo sẵn âm thanh (scripts/narrationManifest.ts). Backend băm (văn bản đã làm sạch, ngôn ngữ, giọng) làm khoá cache,
// nên chỉ cần lệch một dấu cách hay một cách nối tiêu đề là âm thanh tạo sẵn không được dùng.
// File này thuần TypeScript, không dùng DOM/React component: chạy được dưới node bằng vite-node.
import { LANGS, pick, tr, type Lang } from './i18n';
import type { ZoneId } from './data';
import { ZONE_INTRO } from './zoneIntros';
import { narrators } from './guides';
import type { Anecdote, L3, MuseumZone, PlaceZone, StoryZone, Topic, TopicItem, TopicsHall, ZoneEvent } from './mg';

/** Giới hạn ký tự gửi lên POST /api/narration/generate. */
export const NARRATION_MAX_CHARS = 7900;

/** Đúng bước làm sạch speak() thực hiện trước khi gửi lên backend: bỏ [S#]/[I#], gộp khoảng trắng, cắt 7900 ký tự. */
export function cleanForNarration(text: string): string {
  return text.replace(/\[(?:S|I)\d+\]/g, '').replace(/\s+/g, ' ').trim().slice(0, NARRATION_MAX_CHARS);
}

/** Chọn bản dịch {vi, en, zh}, thiếu thì lùi về vi; null → ''. */
export const l3 = (m: L3 | null | undefined, lang: Lang): string => (m ? pick(m, lang) ?? m.vi : '');

/** Cách nối "Tiêu đề. Đoạn 1 Đoạn 2" dùng cho mọi thanh thuyết minh có tiêu đề. */
export const titledText = (title: string | undefined, paras: string[]): string => `${title}. ${paras.join(' ')}`;

/* ---------------------------------------------------------------- trang chủ */
/** Bài giới thiệu trang chủ. Tiếng Việt phát tệp âm thanh có sẵn (App.tsx), chỉ en/zh gọi TTS. */
export const homeIntroText = (lang: Lang) => tr(lang, 'homeIntroText');
export const HOME_INTRO_TTS_LANGS: Lang[] = ['en', 'zh'];

/** "Những mẩu chuyện thú vị" (GET /api/anecdotes). */
export const anecdoteText = (a: Anecdote, lang: Lang) => `${pick(a.title, lang)}. ${(pick(a.body, lang) ?? []).join(' ')}`;

/* ---------------------------------------------------------------- Cầu / Kỳ đài */
export const storyTitle = (a: Anecdote, lang: Lang) => pick(a.title, lang) ?? a.title.vi;
export const storyParas = (a: Anecdote, lang: Lang) => pick(a.body, lang) ?? a.body.vi;
export const eventTitle = (e: ZoneEvent, lang: Lang) => pick(e.title_i18n, lang) ?? e.title;
export const eventParas = (e: ZoneEvent, lang: Lang) => [pick(e.summary_i18n, lang) ?? e.summary];

/* ---------------------------------------------------------------- Tượng đài / Nhà Liên hợp */
export const placeTitle = (d: PlaceZone, lang: Lang) => pick(d.title_i18n, lang) ?? d.title;
export const placeParas = (d: PlaceZone, lang: Lang) => pick(d.paragraphs_i18n, lang) ?? d.paragraphs;
export const placeText = (d: PlaceZone, lang: Lang) => titledText(placeTitle(d, lang), placeParas(d, lang));

/* ---------------------------------------------------------------- Nhà trưng bày */
/** Bài thuyết minh giới thiệu của một khu (zoneIntros.ts): phát ở nút "Nghe" của khung tổng quan và khi vào khu. */
export const zoneIntroText = (zoneId: ZoneId, lang: Lang) => ZONE_INTRO[zoneId][lang];
/** Bài giới thiệu gian chính Nhà trưng bày. */
export const roomGreetingText = (lang: Lang) => zoneIntroText('museum', lang);
export const hallIntroParas = (hall: TopicsHall, lang: Lang) => pick(hall.intro.paragraphs, lang) ?? [];
export const roomIntroText = (hall: TopicsHall, lang: Lang) => titledText(tr(lang, 'introTitle'), hallIntroParas(hall, lang));
export const topicItemParas = (item: TopicItem, lang: Lang) => pick(item.paragraphs, lang) ?? [];
export const topicItemText = (item: TopicItem, lang: Lang) => titledText(l3(item.label, lang), topicItemParas(item, lang));
export const topicOverviewText = (topic: Topic, lang: Lang) => (topic.overview ? l3(topic.overview.narration, lang) : '');

/* ---------------------------------------------------------------- manifest tạo sẵn âm thanh */
export type NarrationApiData = {
  zones: { bridge?: StoryZone; flag?: StoryZone; museum?: MuseumZone; monument?: PlaceZone; union?: PlaceZone };
  /** Nguyên phản hồi GET /api/anecdotes ({items}) hoặc mảng items. */
  anecdotes?: { items: Anecdote[] } | Anecdote[];
};
export type NarrationManifestItem = { key: string; text: string; language: Lang; voice_id: string };
export type NarrationManifest = { items: NarrationManifestItem[] };

/** Mọi bài thuyết minh cố định, với khoá giống khoá âm thanh trên giao diện (`<id>|<lang>`).
 *  `text` đã làm sạch đúng như speak() gửi lên; bỏ chuỗi rỗng; gộp trùng theo (text, language, voice_id), giữ khoá đầu tiên. */
export function buildNarrationManifest(data: NarrationApiData, langs: Lang[] = LANGS.map(l => l.id)): NarrationManifest {
  const items: NarrationManifestItem[] = [];
  const seen = new Set<string>();
  const add = (id: string, raw: string, lang: Lang, voice: string) => {
    const text = cleanForNarration(raw);
    if (!text) return;
    const sig = `${lang}\u0000${voice}\u0000${text}`;
    if (seen.has(sig)) return;
    seen.add(sig);
    items.push({ key: `${id}|${lang}`, text, language: lang, voice_id: voice });
  };
  const z = data.zones ?? {};
  const anecdotes = Array.isArray(data.anecdotes) ? data.anecdotes : data.anecdotes?.items ?? [];

  for (const lang of langs) {
    if (HOME_INTRO_TTS_LANGS.includes(lang)) add('home-intro', homeIntroText(lang), lang, narrators.home.voice);
    for (const a of anecdotes) add(`story-${a.id}`, anecdoteText(a, lang), lang, narrators.home.voice);

    for (const zoneId of ['bridge', 'flag', 'monument', 'union'] as const) add(`intro-${zoneId}`, zoneIntroText(zoneId, lang), lang, narrators[zoneId].voice);

    for (const zoneId of ['bridge', 'flag'] as const) {
      const d = z[zoneId];
      if (!d) continue;
      const voice = narrators[zoneId].voice;
      for (const a of d.stories ?? []) add(`${zoneId}-${a.id}`, titledText(storyTitle(a, lang), storyParas(a, lang)), lang, voice);
      for (const e of d.events ?? []) add(`${zoneId}-${e.event_id}`, titledText(eventTitle(e, lang), eventParas(e, lang)), lang, voice);
    }

    for (const zoneId of ['monument', 'union'] as const) {
      const d = z[zoneId];
      if (d) add(`place-${zoneId}`, placeText(d, lang), lang, narrators[zoneId].voice);
    }

    const museumVoice = narrators.museum.voice;
    add('room-greeting', roomGreetingText(lang), lang, museumVoice);
    const hall = z.museum?.topics;
    if (hall) {
      add('room-intro', roomIntroText(hall, lang), lang, museumVoice);
      for (const topic of hall.topics) {
        add(`overview-${topic.id}`, topicOverviewText(topic, lang), lang, museumVoice);
        for (const item of topic.items) add(`topic-${item.id}`, topicItemText(item, lang), lang, museumVoice);
      }
    }
  }
  return { items };
}
