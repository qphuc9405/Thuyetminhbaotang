// Lớp nối sang API của museum-guide (kho tư liệu có trích nguồn + chatbot RAG).
// Vite chuyển tiếp /mg/* -> http://127.0.0.1:8077/* (xem vite.config.ts; đổi bằng biến MG_API).
import { tr, type Lang } from './i18n';

export const MG = '/mg';
/** Ảnh trong kho lấy qua backend; ảnh ở /archive/ nằm sẵn trong frontend. */
export const mgUrl = (path: string | null | undefined) => (!path ? '' : path.startsWith('/archive/') ? path : `${MG}${path}`);

export type L3<T = string> = { vi: T; en?: T; zh?: T };
export type Citation = {
  source_id: string; source_title: string; source_type: string;
  printed_page: number | null; provision: string | null; url?: string | null; verified_anchor: boolean | null;
};
export type MgImage = {
  image_id: string; title: string; title_en?: string | null; title_zh?: string | null; caption: string | null; kind: string; time_period?: string;
  image_url: string; medium_url?: string; thumb_url: string;
};
export type Anecdote = {
  id: string; period: string; title: L3; teaser: L3; body: L3<string[]>; citations: Citation[]; image_ids: string[]; images?: MgImage[];
};
export type ZoneEvent = {
  event_id: string; date_label: string; title: string; summary: string; printed_page: number | null; source_id: string; source_title: string;
  title_i18n?: L3; summary_i18n?: L3;
};
export type StoryZone = { kind: 'story'; title: string; events: ZoneEvent[]; stories: Anecdote[]; images: MgImage[] };
export type PlaceZone = {
  kind: 'place'; title: string; subtitle: string; paragraphs: string[]; citations: Citation[];
  title_i18n?: L3; subtitle_i18n?: L3; paragraphs_i18n?: L3<string[]>;
  local_images: { url: string; title: string; credit: string }[];
};
export type HallItem = {
  id: string; x: number; y: number; zoom: number; side?: 'l' | 'r'; label: L3; paragraphs: L3<string[]>; citations: Citation[]; images: MgImage[]; documented: boolean;
};
export type Hall = { background: string; width: number; height: number; items: HallItem[]; greeting: L3; note: L3 };
export type WebLink = { source_id: string; title: string; publisher: string; url: string; access_status: string };
export type TopicItem = {
  id: string; label: L3; paragraphs: L3<string[]>; citations: Citation[]; images: MgImage[];
  room: [number, number] | null; scene: [number, number] | null;
  needs_source: boolean; needs_note: L3 | null; links: WebLink[]; documented: boolean;
};
export type TopicOverview = {
  intro: L3; story_title: L3; story: L3; narration: L3;
  item_ids: string[]; images: MgImage[]; citations: Citation[];
};
export type Topic = {
  id: string; no: number; short: L3; title: L3; subtitle: L3; room: [number, number]; focus: [number, number, number];
  scene: { src: string; width: number; height: number } | null; items: TopicItem[]; cover: MgImage | null;
  overview?: TopicOverview;
};
export type TopicsHall = {
  background: string; width: number; height: number;
  intro: { id: string; label: L3; room: [number, number]; focus: [number, number, number]; paragraphs: L3<string[]>; citations: Citation[]; images: MgImage[] };
  topics: Topic[]; artifacts: { id: string; topic: string; room: [number, number]; label: L3 }[]; needs_label: L3; note: string;
};
export type MuseumZone = { kind: 'exhibition'; title: string; groups: Record<string, string>; n_exhibits: number; hall: Hall; topics: TopicsHall };
export type ChatImage = { image_id: string; title: string; title_en?: string | null; title_zh?: string | null; thumb_url: string; image_url: string; caption?: string | null; time_period?: string };
export type VisitContext = { zone_id: string; topic_id?: string; item_id?: string };
export type ChatSource = {
  label: string; source_title: string; source_type: string;
  printed_page: number | null; printed_page_end?: number | null;
  pdf_page?: number | null; pdf_page_end?: number | null;
  provision: string | null; section?: string | null; content?: string;
};
/** Nút điều hướng do trợ lý trả về: href là địa chỉ trong ứng dụng (#museum/topic-2/choi-loa, #bridge/doi-bo, #flag). */
export type ChatNav = { key: string; kind: string; label: string; where: string; href: string };
export type ChatResult = {
  answer: string; mode: string; insufficient_evidence: boolean;
  /** Ngôn ngữ backend đã trả lời: theo câu người dùng gõ khi đủ rõ, nên có thể khác ngôn ngữ giao diện. */
  language?: string;
  sources: ChatSource[];
  images: ChatImage[];
  navigation?: ChatNav[];
  /** Trợ lý hỏi lại để làm rõ (mode "clarify"): các câu hỏi đầy đủ để khách bấm chọn. */
  suggestions?: string[];
  /** Mã cuộc trò chuyện đã lưu vào lịch sử của tài khoản (không có khi chưa đăng nhập). */
  conversation_id?: string;
};

/** Một cuộc trò chuyện trong lịch sử của khách. */
export type ChatSummary = { id: string; title: string; zone_id: string | null; language: string | null; created_at: number; updated_at: number; turns: number };
/** Một lượt hỏi–đáp đã lưu, đủ để vẽ lại câu trả lời như lúc hỏi. */
export type ChatTurnView = { id: number; created_at: number; question: string; answer: string; language: string | null; mode?: string;
  insufficient_evidence?: boolean; sources?: ChatSource[]; images?: ChatImage[]; navigation?: ChatNav[]; suggestions?: string[]; context?: VisitContext | null };
export type ChatDetail = ChatSummary & { turns: ChatTurnView[] };

async function accountChats<T>(path: string, method: 'GET' | 'POST' = 'GET'): Promise<T> {
  const r = await fetch(`${MG}/api/account/chats${path}`, {
    method, credentials: 'same-origin', ...(method === 'POST' && { headers: { 'X-Museum-Action': '1' } }) });
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json() as Promise<T>;
}
export const mgChatList = () => accountChats<{ items: ChatSummary[] }>('').then(x => x.items);
export const mgChatDetail = (id: string) => accountChats<Omit<ChatDetail, 'turns'> & { turns: ChatTurnView[] }>(`/${encodeURIComponent(id)}`);
export const mgChatDelete = (id: string) => accountChats<{ deleted: number }>(`/${encodeURIComponent(id)}/delete`, 'POST');
export const mgChatDeleteAll = () => accountChats<{ deleted: number }>('/delete-all', 'POST');

/** `?debug=1` (trên URL hoặc sau dấu ? của hash) hiện thêm mã gốc cho nhóm phát triển. */
export function isDebug(): boolean {
  if (typeof window === 'undefined') return false;
  const fromHash = window.location.hash.split('?')[1] ?? '';
  return new URLSearchParams(window.location.search).get('debug') === '1' || new URLSearchParams(fromHash).get('debug') === '1';
}

/** Bỏ các trích dẫn nội bộ ("dòng N", "Chưa xác định") khỏi phần hiển thị cho khách. */
export function cleanProvision(p: string | null | undefined): string {
  const v = (p ?? '').trim();
  return !v || /^dòng\s/i.test(v) || /^chưa xác định$/i.test(v) || /^ghi chú đối chiếu$/i.test(v) ? '' : v;
}
export const cleanPeriod = (p: string | null | undefined) => (p && !/^chưa xác định$/i.test(p.trim()) ? p : '');

/** Rút gọn khoảng 60 ký tự: tiêu đề ≤ 70 ký tự giữ nguyên, dài hơn thì cắt ở ranh giới từ. */
const shorten = (s: string, n = 60) => {
  if (s.length <= n + 10) return s;
  const cut = s.slice(0, n);
  const space = cut.lastIndexOf(' ');
  return `${(space > n * 0.6 ? cut.slice(0, space) : cut).replace(/[\s,;:–-]+$/, '')}…`;
};
/** Bỏ phần mô tả trong ngoặc ở cuối tiêu đề: "Về lịch sử cầu Hiền Lương (bài viết …)" → "Về lịch sử cầu Hiền Lương". */
const stripTail = (s: string) => s.replace(/\s*\([^()]*\)\s*$/, '').trim() || s;
/** Tên ngắn của cơ quan đăng bài: phần trong ngoặc cuối của tiêu đề, trước dấu phẩy ("(Báo Nhân Dân, longform)" → "Báo Nhân Dân"). */
export function publisherOf(title: string): string {
  const m = title.match(/\(([^()]*)\)\s*$/);
  return m ? m[1].split(',')[0].trim() : '';
}
const yearOf = (...xs: (string | null | undefined)[]) => xs.map(x => x?.match(/\b(1[89]\d\d|20\d\d)\b/)?.[1]).find(Boolean) ?? '';

/** Tên nguồn dễ đọc, không có mã nội bộ. */
function sourceName(type: string, title: string, provision: string | null | undefined, lang: Lang, bookPage?: string | number | null): string {
  if (type === 'BOOK' && bookPage != null && bookPage !== '') return tr(lang, 'bookPage', { x: bookPage });
  if (type === 'WEB_ARTICLE') {
    const pub = publisherOf(title);
    if (pub) { const y = yearOf(provision); return y ? `${pub}, ${y}` : pub; }
  }
  const name = shorten(stripTail(title || ''));
  const prov = type === 'HISTORICAL_DOCUMENT' ? cleanProvision(provision) : '';
  return prov ? `${name} – ${prov}` : name;
}

export function citeLabel(c: Citation, lang: Lang = 'vi'): string {
  return sourceName(c.source_type, c.source_title, c.provision, lang, c.printed_page);
}

/** Gộp các trích dẫn trùng nguồn: sách cùng tên → "tr.185, 186"; nhãn trùng nhau chỉ giữ một. */
export function mergeCites(cs: Citation[], lang: Lang = 'vi'): { label: string; cite: Citation; all: Citation[] }[] {
  const out: { label: string; cite: Citation; all: Citation[] }[] = [];
  const books = new Map<string, { cite: Citation; all: Citation[]; pages: number[] }>();
  for (const c of cs) {
    if (c.source_type === 'BOOK' && c.printed_page) {
      const g = books.get(c.source_id);
      if (g) { g.all.push(c); if (!g.pages.includes(c.printed_page)) g.pages.push(c.printed_page); continue; }
      const entry = { cite: c, all: [c], pages: [c.printed_page] };
      books.set(c.source_id, entry);
      out.push({ label: '', cite: c, all: entry.all });
      continue;
    }
    const label = citeLabel(c, lang);
    const same = out.find(x => x.label === label);
    if (same) same.all.push(c); else out.push({ label, cite: c, all: [c] });
  }
  for (const x of out) {
    const g = x.cite.source_type === 'BOOK' && x.cite.printed_page ? books.get(x.cite.source_id) : undefined;
    if (g) x.label = tr(lang, 'bookPage', { x: [...g.pages].sort((a, b) => a - b).join(', ') });
  }
  return out;
}

const SUP = '⁰¹²³⁴⁵⁶⁷⁸⁹';
export const sup = (n: number) => String(n).split('').map(d => SUP[Number(d)]).join('');

function chatSourceParts(source: ChatSource, lang: Lang): { name: string; page: string } {
  const range = (start: number, end?: number | null) => end && start !== end ? `${start}–${end}` : String(start);
  let page = '';
  if (source.printed_page != null) {
    const value = range(source.printed_page, source.printed_page_end);
    page = lang === 'zh' ? `第${value}页` : `${lang === 'en' ? 'p.' : 'tr.'}${value}`;
  } else if (source.pdf_page != null) {
    page = `PDF ${range(source.pdf_page, source.pdf_page_end)}`;
  }
  return { name: sourceName(source.source_type, source.source_title, source.provision, lang), page };
}

/** "¹ Tên nguồn – tr.X": không hiện nhãn [S1] hay "dòng N" (nhãn vẫn giữ trong dữ liệu để làm key / debug). */
export function chatSourceLabel(source: ChatSource, lang: Lang, index = 1): string {
  const { name, page } = chatSourceParts(source, lang);
  return `${sup(index)} ${[name, page].filter(Boolean).join(' – ')}`;
}

/** Gộp các đoạn trích cùng một tài liệu thành một mục nguồn: "¹ Đôi bờ giới tuyến – tr.114, tr.120".
 *  `keys` giữ mọi nhãn [S#] của nhóm để số chú thích trong câu trả lời trỏ đúng mục. */
export function groupChatSources(sources: ChatSource[], lang: Lang): { key: string; keys: string[]; text: string }[] {
  const groups: { name: string; keys: string[]; pages: string[] }[] = [];
  for (const s of sources) {
    const { name, page } = chatSourceParts(s, lang);
    let g = groups.find(x => x.name === name);
    if (!g) groups.push(g = { name, keys: [], pages: [] });
    g.keys.push(s.label);
    if (page && !g.pages.includes(page)) g.pages.push(page);
  }
  return groups.map((g, i) => ({ key: g.keys[0], keys: g.keys,
    text: `${sup(i + 1)} ${[g.name, g.pages.join(', ')].filter(Boolean).join(' – ')}` }));
}

/** Nhãn trích dẫn trong thân câu trả lời: "[S2][S3]" → "²˒³" theo thứ tự danh sách nguồn; nhãn không có trong danh sách thì bỏ.
 *  Mỗi phần tử của `labels` là một mục nguồn (một nhãn hoặc nhóm nhãn đã gộp).
 *  Chỉ đổi cách hiển thị; dữ liệu gốc (và giọng đọc, vốn tự bỏ [S…]) giữ nguyên. */
export function inlineCites(text: string, labels: (string | string[])[]): string {
  const num = (label: string) => labels.findIndex(l => Array.isArray(l) ? l.includes(label) : l === label) + 1;
  return text.replace(/(?:\s*\[S\d+\])+/g, group => {
    const nums = [...group.matchAll(/\[(S\d+)\]/g)].map(m => num(m[1])).filter(n => n > 0);
    return nums.length ? [...new Set(nums)].map(sup).join('˒') : '';
  });
}

/** Đoạn trích ở chế độ dự phòng: bỏ tiền tố "[S1] " và các chú thích ảnh ở đầu đoạn. */
export function cleanExcerpt(text: string): string {
  return text.replace(/^\s*\[S\d+\]\s*/, '').replace(/^(\s*\[Chú thích ảnh trong bài:[^\]]*\]\s*)+/, '').trim();
}

export async function mgGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const r = await fetch(`${MG}${path}`, { signal });
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json() as Promise<T>;
}

export async function mgChat(message: string, language: Lang, sessionId: string, signal?: AbortSignal, context?: VisitContext,
  conversationId?: string | null): Promise<ChatResult> {
  const r = await fetch(`${MG}/api/chat`, {
    method: 'POST', signal, headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, language, session_id: sessionId, ...(context && { context }), ...(conversationId && { conversation_id: conversationId }) }),
  });
  if (!r.ok) throw new Error(`${r.status}`);
  return r.json() as Promise<ChatResult>;
}

export type ChatStreamHandlers = {
  /** Toàn bộ bản nháp hiện có (chưa kiểm nguồn, đã bỏ nhãn [S#]); gọi lại mỗi khi model viết thêm. */
  onDraft?: (text: string) => void;
  /** Dòng trạng thái ngắn khi backend đang tìm tư liệu (pha tool). */
  onStatus?: (text: string) => void;
};

/** Như mgChat nhưng đọc SSE từ /api/chat/stream để hiện câu trả lời dần theo từng token.
 *  `delta` nối thêm vào bản nháp, `reset` thay cả bản nháp; `done` mang payload chính thức giống /api/chat.
 *  Máy chủ trả JSON thường (bản backend cũ) thì đọc như mgChat; không có endpoint stream thì gọi mgChat. */
export async function mgChatStream(message: string, language: Lang, sessionId: string, handlers: ChatStreamHandlers = {},
  signal?: AbortSignal, context?: VisitContext, conversationId?: string | null): Promise<ChatResult> {
  const r = await fetch(`${MG}/api/chat/stream`, {
    method: 'POST', signal, headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ message, language, session_id: sessionId, ...(context && { context }), ...(conversationId && { conversation_id: conversationId }) }),
  });
  if (r.status === 404) return mgChat(message, language, sessionId, signal, context, conversationId);
  if (!r.ok) throw new Error(`${r.status}`);
  if (!r.body || !(r.headers.get('content-type') ?? '').includes('text/event-stream')) return r.json() as Promise<ChatResult>;
  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '', draft = '';
  const handle = (block: string): ChatResult | undefined => {
    let event = 'message';
    const data: string[] = [];
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim();
      else if (line.startsWith('data:')) data.push(line.slice(5).replace(/^ /, ''));
    }
    if (!data.length) return undefined;
    const value = JSON.parse(data.join('\n'));
    if (event === 'delta') { draft += value.text ?? ''; handlers.onDraft?.(draft); }
    else if (event === 'reset') { draft = value.text ?? ''; handlers.onDraft?.(draft); }
    else if (event === 'status') handlers.onStatus?.(value.text ?? '');
    else if (event === 'error') throw new Error(value.error?.code ?? 'stream_error');
    else if (event === 'done') return value as ChatResult;
    return undefined;
  };
  try {
    for (;;) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });
      buffer = buffer.replace(/\r\n?/g, '\n');
      let cut: number;
      while ((cut = buffer.indexOf('\n\n')) >= 0) {
        const block = buffer.slice(0, cut);
        buffer = buffer.slice(cut + 2);
        const result = handle(block);
        if (result) return result;
      }
      if (done) {
        const result = buffer.trim() ? handle(buffer) : undefined;
        if (result) return result;
        throw new Error('stream_incomplete');
      }
    }
  } finally {
    reader.cancel().catch(() => undefined);
  }
}

/** Tên ảnh theo ngôn ngữ (thiếu bản dịch thì dùng tên tiếng Việt). */
export function imgTitle(im: { title: string; title_en?: string | null; title_zh?: string | null }, lang: Lang): string {
  return (lang === 'en' && im.title_en) || (lang === 'zh' && im.title_zh) || im.title;
}

/** Chỉ đi tới địa chỉ nội bộ hợp lệ của ứng dụng (#bridge, #museum/topic-2/choi-loa…). */
export function safeNavHref(href: string | undefined | null): string | null {
  return href && /^#(?:bridge|flag|museum|monument|union|donbienphong)(?:\/[a-z0-9-]+){0,2}$/i.test(href) ? href : null;
}
