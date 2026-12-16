import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import App, { guessLang } from '../App';
import NarrationBar from '../Narration';
import AdminPanel from '../AdminPanel';
import MuseumAccount, { type AccountVariant } from '../MuseumAccount';
import type { Access } from '../workspace';
import { getAudio, speak, stopAll } from '../audio';
import { tr, type Key } from '../i18n';
import { audios, speech } from './setup';

const cite = { source_id: 'SRC001', source_title: 'Đôi bờ giới tuyến (1954–1967)', source_type: 'BOOK', printed_page: 188, provision: null, verified_anchor: true };
const img = (id: string) => ({ image_id: id, title: `Ảnh ${id}`, title_en: `Photo ${id}`, title_zh: `照片 ${id}`, caption: null, kind: 'archive_photo', image_url: `/api/images/${id}/file`, thumb_url: `/api/images/${id}/file?size=thumb` });
const item = (id: string, vi: string, en: string, zh: string, x: number) => ({
  id, x, y: 50, zoom: 2, side: 'r', label: { vi, en, zh }, documented: true, citations: [cite], images: [img('IMG040')],
  paragraphs: { vi: ['Đoạn một.', 'Đoạn hai.', 'Đoạn ba.'], en: ['One.', 'Two.', 'Three.'], zh: ['一。', '二。', '三。'] },
});
const titem = (id: string, vi: string, en: string, zh: string, extra: Record<string, unknown> = {}) => ({
  id, label: { vi, en, zh }, citations: [cite], images: [img('IMG040')], room: [40, 50], scene: null, needs_source: false, needs_note: null, links: [], documented: true,
  paragraphs: { vi: [`${vi} – đoạn một.`, 'Đoạn hai.', 'Đoạn ba.'], en: ['One.', 'Two.', 'Three.'], zh: ['一。', '二。', '三。'] }, ...extra,
});
const topic = (no: number, vi: string, zh: string, items: ReturnType<typeof titem>[]) => ({
  id: `topic-${no}`, no, short: { vi, en: `T${no}`, zh }, title: { vi: `Tiêu đề ${vi}`, en: `Title ${no}`, zh: `标题${zh}` }, subtitle: { vi: 'Phụ đề', en: 'Sub', zh: '副标题' },
  room: [10 + no * 18, 30], focus: [10 + no * 18, 50, 1.5], scene: null, items, cover: null,
});
const HALL = {
  zone_id: 'museum', kind: 'exhibition', title: 'Nhà trưng bày Vĩ tuyến 17', groups: {}, n_exhibits: 1,
  hall: { background: '/museum-hall.webp', width: 1672, height: 736, greeting: { vi: '' }, note: { vi: '' }, items: [] },
  topics: {
    background: '/museum-room.webp', width: 1672, height: 725, note: '', needs_label: { vi: 'Cần bổ sung nguồn', en: 'Source needed', zh: '需补充来源' },
    intro: { id: 'khanh-tiet', label: { vi: 'Tượng Chủ tịch Hồ Chí Minh', en: 'Statue of President Ho Chi Minh', zh: '胡志明主席雕像' }, room: [52, 36], focus: [52, 40, 1.8],
      paragraphs: { vi: ['Giới thiệu một.', 'Giới thiệu hai.'], en: ['Intro.', 'Two.'], zh: ['介绍。', '二。'] }, citations: [cite], images: [img('IMG035')] },
    topics: [
      {
        ...topic(1, 'Dòng sông chia cắt', '分隔的河流', [titem('hiep-dinh', 'Văn bản Hiệp định', 'Agreement text', '协定文本'),
          titem('thong-hanh', 'Giấy thông hành', 'Passes', '通行证', { needs_source: true, images: [], needs_note: { vi: 'Chưa có ảnh giấy thông hành.', en: 'No photo.', zh: '无照片。' } })]),
        overview: {
          intro: { vi: 'Giới thiệu về giới tuyến.' }, story_title: { vi: 'Một câu chuyện từ bản đồ' }, story: { vi: 'Câu chuyện qua giới tuyến.' },
          narration: { vi: 'Mời bạn xem bản đồ.' }, item_ids: ['thong-hanh'], images: [img('IMG035')], citations: [cite],
        },
      },
      topic(2, 'Lũy thép tuyến đầu', '前线钢铁堡垒', [titem('dia-dao', 'Dụng cụ đào địa đạo', 'Tunnel tools', '挖地道工具'), titem('choi-loa', 'Cuộc chiến chọi loa', 'Loudspeaker contest', '斗喇叭')]),
      topic(3, 'Nam Bắc một nhà', '南北一家', [titem('choi-co', 'Chọi cờ', 'Flag contest', '斗旗'),
        titem('me-va-co', 'Mẹ Vĩnh Linh vá cờ', 'Vinh Linh mothers mending the flag', '永灵母亲补旗', { images: [img('IMG046'), img('IMG047'), img('IMG049'), img('IMG050')] })]),
      topic(4, 'Ngày đôi bờ sum họp', '两岸团聚', [titem('sum-hop', 'Đôi bờ sum họp', 'Reunited', '团圆', { images: [], links: [{ source_id: 'WEB019', title: 'Bài', publisher: 'Báo Nhân Dân', url: 'https://example.org/a', access_status: 'read_full_article' }] })]),
    ],
    artifacts: [{ id: 'choi-loa', topic: 'topic-2', room: [86, 73], label: { vi: 'Loa phát thanh', en: 'Loudspeaker', zh: '广播喇叭' } }],
  },
};
const BRIDGE = {
  zone_id: 'bridge', kind: 'story', title: 'Cầu Hiền Lương', images: [img('IMG004')],
  events: [{ event_id: 'EV01', date_label: '1928', title: 'Xây cầu', summary: 'Tóm tắt', printed_page: 183, source_id: 'SRC001', source_title: 'Sách', title_i18n: { vi: 'Xây cầu', en: 'Bridge built', zh: '建桥' }, summary_i18n: { vi: 'Tóm tắt', en: 'Summary', zh: '摘要' } }],
  stories: [{ id: 'cau-hai-mau', period: '1958–1959', title: { vi: 'Cây cầu hai màu sơn', en: 'The two-coloured bridge', zh: '两色桥' }, teaser: { vi: '', en: '', zh: '' }, body: { vi: ['Thân bài.'], en: ['Body.'], zh: ['正文。'] }, citations: [cite], image_ids: ['IMG004'] }],
};
const PLACE = { kind: 'place', title: 'Nhà Liên hợp', subtitle: 'Phụ đề', paragraphs: ['Đoạn.'], citations: [cite], local_images: [{ url: '/union-reference.png', title: 'Ảnh', credit: '' }] };
const CHAT = { answer: 'Câu trả lời có ảnh.', mode: 'llm', insufficient_evidence: false, sources: [{ label: 'S1', source_title: 'Sách', source_type: 'BOOK', printed_page: 114, provision: null }], images: [img('IMG041'), img('IMG042')] };

function mockFetch(opts: { tts?: 'ok' | 'down' } = {}) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: any, init?: any) => {
    const url = String(input);
    const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
    if (url.endsWith('/api/zones/museum')) return json(HALL);
    if (url.endsWith('/api/zones/bridge') || url.endsWith('/api/zones/flag')) return json(BRIDGE);
    if (url.endsWith('/api/zones/monument') || url.endsWith('/api/zones/union')) return json(PLACE);
    if (url.endsWith('/api/chat')) return json(CHAT);
    if (url.endsWith('/api/narration/generate')) {
      return opts.tts === 'ok' ? json({ audio_url: '/api/narration/' + 'a'.repeat(40) }) : json({ error: { code: 'elevenlabs_key_missing' } }, 503);
    }
    if (init?.method === 'POST') return json({}, 404);
    return json({ items: [] });
  });
}

// setup.ts xoá localStorage sau mỗi test; đặt sẵn ngôn ngữ để dialog chọn ngôn ngữ lần đầu (P1.1) không chặn các test khác.
beforeEach(() => localStorage.setItem('tm-lang', 'vi'));

/** Mở khung trợ lý nổi (P0.1: không còn ô chat cuối trang). */
async function openChat(name = 'Hỏi trợ lý', dialog = 'Trợ lý AI') {
  fireEvent.click(await screen.findByRole('button', { name }));
  return screen.getByRole('dialog', { name: dialog });
}
/** 4 khu toàn màn hình (Cầu, Kỳ đài, Tượng đài, Nhà Liên hợp): chat nằm ngay trong trang. */
async function zoneChat(lang: 'vi' | 'en' | 'zh' = 'vi') {
  return screen.findByRole('region', { name: tr(lang, 'askLabel') });
}
/** Mở panel từ thanh bên trái của trang khu. */
async function openPanel(name: string) {
  fireEvent.click(await within(await screen.findByRole('navigation', { name: tr('vi', 'zoneMenu') })).findByRole('button', { name }));
  return screen.getByRole('dialog', { name });
}

it('mở trợ lý trên bản đồ, hỏi đáp và giữ hội thoại khi đóng rồi mở lại', async () => {
  mockFetch();
  render(<App />);
  const assistant = screen.getByRole('button', { name: 'Hỏi trợ lý' });
  expect(screen.queryByRole('button', { name: 'Trợ lý AI' })).toBeNull();
  expect(screen.queryByRole('textbox')).toBeNull();
  fireEvent.click(assistant);
  const panel = screen.getByRole('dialog', { name: 'Trợ lý AI' });
  const input = within(panel).getByRole('textbox', { name: 'Câu hỏi tra cứu tư liệu' });
  fireEvent.change(input, { target: { value: 'Di tích có gì nổi bật?' } });
  fireEvent.click(within(panel).getByRole('button', { name: 'Gửi câu hỏi' }));
  expect(await within(panel).findByText(CHAT.answer)).toBeTruthy();
  fireEvent.keyDown(panel, { key: 'Escape' });
  expect(screen.queryByRole('dialog')).toBeNull();
  fireEvent.click(assistant);
  expect(within(screen.getByRole('dialog', { name: 'Trợ lý AI' })).getByText(CHAT.answer)).toBeTruthy();
  expect(window.location.hash).toBe('');
});

it('mở các bảng chức năng và xem trước địa điểm ngay trên bản đồ', () => {
  mockFetch();
  render(<App />);
  for (const [label, title] of [
    ['Thuyết minh', 'Thuyết minh'],
    ['Tư liệu', 'Tất cả ảnh tư liệu trong kho'],
    ['Câu chuyện lịch sử', 'Những mẩu chuyện thú vị'],
  ]) {
    fireEvent.click(screen.getByRole('button', { name: label }));
    const panel = screen.getByRole('dialog', { name: title });
    expect(window.location.hash).toBe('');
    fireEvent.keyDown(panel, { key: 'Escape' });
  }
  fireEvent.click(screen.getByRole('button', { name: 'Địa điểm' }));
  const directory = screen.getByRole('dialog', { name: 'Chọn địa điểm tham quan' });
  expect(within(directory).getAllByRole('button')).toHaveLength(6);
  fireEvent.click(within(directory).getByRole('button', { name: /Cầu Hiền Lương/ }));
  const preview = screen.getByRole('dialog', { name: 'Cầu Hiền Lương' });
  expect(within(preview).getByRole('button', { name: 'Khám phá Cầu Hiền Lương' })).toBeTruthy();
  expect(window.location.hash).toBe('');
});

it('gửi ID hiện vật và bỏ phản hồi cũ khi khách đổi hiện vật', async () => {
  const request = mockFetch();
  const defaultFetch = request.getMockImplementation()!;
  let pending: ((response: Response) => void) | undefined;
  request.mockImplementation((input, init) => {
    if (String(input).includes('/api/chat')) return new Promise(resolve => { pending = resolve; });
    return defaultFetch(input, init);
  });
  window.location.hash = '#museum/topic-1';
  render(<App />);
  await screen.findByRole('navigation', { name: 'Hiện vật trong chủ đề' });
  const chat = await zoneChat();
  const box = within(chat).getByRole('textbox', { name: /Câu hỏi tra cứu/ });
  fireEvent.change(box, { target: { value: 'Hiện vật này có ý nghĩa gì?' } });
  fireEvent.submit(box.closest('form')!);
  const requestOptions = request.mock.calls.find(([url]) => String(url).includes('/api/chat'))?.[1];
  expect(JSON.parse(String(requestOptions?.body)).context).toEqual({
    zone_id: 'museum', topic_id: 'topic-1', item_id: HALL.topics.topics[0].items[0].id,
  });
  const list = screen.getByRole('navigation', { name: 'Hiện vật trong chủ đề' });
  fireEvent.click(within(list).getByRole('button', { name: /Giấy thông hành/ }));
  expect(requestOptions?.signal?.aborted).toBe(true);
  await act(async () => { pending?.(new Response(JSON.stringify(CHAT))); });
  expect(screen.queryByText(CHAT.answer)).toBeNull();
});

it('stream: bản nháp hiện dần chưa có nút nghe; gói done thay bằng câu đã kiểm nguồn', async () => {
  vi.spyOn(window, 'matchMedia').mockImplementation((q: string) => ({ matches: q.includes('reduce'), media: q, onchange: null,
    addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false }) as any);
  const request = mockFetch();
  const defaultFetch = request.getMockImplementation()!;
  const encoder = new TextEncoder();
  let push!: (event: string, data: unknown) => void;
  let close!: () => void;
  const body = new ReadableStream<Uint8Array>({ start(controller) {
    push = (event, data) => controller.enqueue(encoder.encode(`event: ${event}\r\ndata: ${JSON.stringify(data)}\r\n\r\n`));
    close = () => controller.close();
  } });
  request.mockImplementation((input, init) => {
    if (String(input).endsWith('/api/chat/stream')) return Promise.resolve(new Response(body, { status: 200, headers: { 'Content-Type': 'text/event-stream' } }));
    return defaultFetch(input, init);
  });
  render(<App />);
  const chat = await openChat();
  fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu dài bao nhiêu?' } });
  fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
  // Pha tìm tư liệu (agentic RAG): dòng trạng thái thay chữ "đang tìm", không thành câu trả lời.
  await act(async () => { push('status', { text: 'Đang tìm trong kho tư liệu…' }); });
  expect(await within(chat).findByText(/Đang tìm trong kho tư liệu…/)).toBeTruthy();
  await act(async () => { push('delta', { text: 'Cầu Hiền Lương ' }); push('delta', { text: 'dài 178 m.' }); });
  expect(within(chat).queryByText(/Đang tìm trong kho tư liệu…/)).toBeNull();
  expect(await within(chat).findByText('Cầu Hiền Lương dài 178 m.')).toBeTruthy();
  expect(within(chat).getByText(/Đang viết… nguồn trích dẫn sẽ được kiểm tra/)).toBeTruthy();
  expect(within(chat).queryByRole('button', { name: 'Nghe câu trả lời' })).toBeNull();
  expect(within(chat).queryByRole('button', { name: /hữu ích/i })).toBeNull();
  expect(within(chat).queryByText(tr('vi', 'searching'))).toBeNull();
  await act(async () => {
    push('done', { answer: 'Cầu Hiền Lương dài 178 m [S1].', mode: 'llm', insufficient_evidence: false, images: [], language: 'vi',
      sources: [{ label: 'S1', source_title: 'Sách', source_type: 'BOOK', printed_page: 114, provision: null }] });
    close();
  });
  expect(await within(chat).findByText('Cầu Hiền Lương dài 178 m¹.')).toBeTruthy();
  expect(within(chat).getByText(/¹ Sách – tr\.114/)).toBeTruthy();
  expect(within(chat).getByRole('button', { name: 'Nghe câu trả lời' })).toBeTruthy();
  expect(within(chat).queryByText(/Đang viết…/)).toBeNull();
  expect(within(chat).queryByText(/\[S/)).toBeNull();
  expect(request.mock.calls.some(([url]) => String(url).endsWith('/api/chat'))).toBe(false);
});

it.each([
  { answer: 'Kho tư liệu chưa đủ căn cứ.', insufficient_evidence: true },
  { answer: '  ', insufficient_evidence: false },
])('ẩn lượt trả lời khi không có nội dung hợp lệ ($insufficient_evidence)', async (unanswered) => {
  const request = mockFetch();
  const base = request.getMockImplementation()!;
  let push!: (event: string, data: unknown) => void;
  let close!: () => void;
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({ start(controller) {
    push = (event, data) => controller.enqueue(encoder.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`));
    close = () => controller.close();
  } });
  request.mockImplementation((input, init) => String(input).endsWith('/api/chat/stream')
    ? Promise.resolve(new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }))
    : base(input, init));

  render(<App />);
  const chat = await openChat();
  const textbox = within(chat).getByRole('textbox');
  fireEvent.change(textbox, { target: { value: 'Có thông tin nào về hiện vật này?' } });
  fireEvent.submit(textbox.closest('form')!);
  await act(async () => { push('delta', { text: 'Bản nháp đang chờ kiểm tra.' }); });
  expect(await within(chat).findByText('Bản nháp đang chờ kiểm tra.')).toBeTruthy();

  await act(async () => {
    push('done', { ...CHAT, ...unanswered, sources: [], images: [] });
    close();
  });
  expect(within(chat).getByText('Có thông tin nào về hiện vật này?')).toBeTruthy();
  expect(within(chat).queryByText('Bản nháp đang chờ kiểm tra.')).toBeNull();
  expect(within(chat).queryByText('Kho tư liệu chưa đủ căn cứ.')).toBeNull();
  expect(within(chat).queryByRole('button', { name: 'Nghe câu trả lời' })).toBeNull();
});

it('hết hạn mức model: thông báo thân thiện, đếm ngược rồi mới cho thử lại', async () => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  try {
    const request = mockFetch();
    const fallback = request.getMockImplementation()!;
    request.mockImplementation((input, init) => String(input).endsWith('/api/chat')
      ? Promise.resolve(new Response(JSON.stringify({ ...CHAT, answer: 'Tôi chưa thể soạn câu trả lời lúc này.', insufficient_evidence: true,
        sources: [], images: [], mode: 'abstain', warnings: ['llm_error:llm_rate_limited'] }), { status: 200, headers: { 'Content-Type': 'application/json' } }))
      : fallback(input, init));
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu dài bao nhiêu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(tr('vi', 'rateLimited'))).toBeTruthy();
    const wait = within(chat).getByRole('button', { name: /Thử lại sau \d+ giây/ }) as HTMLButtonElement;
    expect(wait.disabled).toBe(true);
    await act(async () => { vi.advanceTimersByTime(31_000); });
    expect((within(chat).getByRole('button', { name: 'Thử lại' }) as HTMLButtonElement).disabled).toBe(false);
  } finally {
    vi.useRealTimers();
  }
});

it('chỉ đọc câu trả lời khi bấm nghe và dừng khi đổi khu vực', async () => {
  const request = mockFetch({ tts: 'ok' });
  render(<App />);
  fireEvent.click(screen.getByRole('button', { name: 'Hỏi trợ lý' }));
  const box = screen.getByRole('textbox', { name: /Câu hỏi tra cứu/ });
  fireEvent.change(box, { target: { value: 'Cầu Hiền Lương?' } });
  fireEvent.submit(box.closest('form')!);
  const listen = await screen.findByRole('button', { name: 'Nghe câu trả lời' });
  expect(request.mock.calls.filter(([url]) => String(url).endsWith('/api/narration/generate'))).toHaveLength(0);
  fireEvent.click(listen);
  await waitFor(() => expect(getAudio().key).toMatch(/^chat:/));
  await waitFor(() => expect(getAudio().status).toBe('playing'));
  await act(async () => { window.location.hash = '#bridge'; });
  await waitFor(() => expect(getAudio().key).not.toMatch(/^chat:/));
});

describe('i18n', () => {
  it('mọi chuỗi giao diện đều có đủ vi / en / zh (và tên các khu vực)', async () => {
    const { KEYS, ZONE_TEXT } = await import('../i18n');
    expect(KEYS.length).toBeGreaterThan(80);
    for (const k of KEYS) for (const l of ['en', 'zh'] as const) expect(tr(l, k).length, `${k}/${l}`).toBeGreaterThan(0);
    for (const k of KEYS.filter(k => k !== 'translationNote')) expect(tr('vi', k).length, k).toBeGreaterThan(0);
    const { suggestedQuestions, questionsByTopic } = await import('../suggestedQuestions');
    for (const z of Object.values(ZONE_TEXT)) for (const l of ['vi', 'en', 'zh'] as const) expect(z.title[l]).toBeTruthy();
    // gợi ý câu hỏi: mỗi khu vực (và trang chủ, từng chủ đề) có đủ 3 ngôn ngữ, cùng số câu
    for (const qs of [...Object.values(suggestedQuestions), ...Object.values(questionsByTopic)]) {
      expect(qs.vi.length).toBeGreaterThan(0);
      for (const l of ['en', 'zh'] as const) expect(qs[l].length).toBe(qs.vi.length);
    }
    expect(tr('zh', 'askAbout', { x: '铜星' })).toContain('铜星');
  });
});

describe('bộ điều khiển âm thanh', () => {
  it('báo thiếu khóa và thử lại ngay khi ElevenLabs đã sẵn sàng', async () => {
    const fetchMock = mockFetch({ tts: 'down' });
    render(<NarrationBar id="retry" text="Kiểm tra kết nối giọng đọc." />);
    expect((await screen.findByRole('status')).textContent).toContain('Chưa cấu hình khóa ElevenLabs');
    expect(getAudio().ttsError).toBe('elevenlabs_key_missing');
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ audio_url: '/api/narration/' + 'b'.repeat(40) }), { status: 200 }));
    fireEvent.click(screen.getByRole('button', { name: 'Thử lại giọng đọc' }));
    await waitFor(() => expect(getAudio().engine).toBe('eleven'));
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(getAudio().ttsError).toBeNull();
    expect(screen.queryByRole('status')).toBeNull();
    stopAll();
  });

  it('lỗi 503 tạm thời không ngăn lần kết nối tiếp theo', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(new Response(JSON.stringify({ error: { code: 'tts_timeout' } }), { status: 503 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ audio_url: '/api/narration/' + 'c'.repeat(40) }), { status: 200 }));
    await speak('timeout', 'Thử lại sau lỗi tạm thời.', 'vi');
    expect(getAudio().ttsError).toBe('tts_timeout');
    await speak('timeout', 'Thử lại sau lỗi tạm thời.', 'vi');
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(getAudio().engine).toBe('eleven');
    stopAll();
  });

  it('không có khoá ElevenLabs → lùi về giọng trình duyệt đúng ngôn ngữ; stopAll() dừng hẳn', async () => {
    mockFetch({ tts: 'down' });
    await speak('k1', '你好', 'zh');
    expect(speech.speak).toHaveBeenCalledTimes(1);
    expect(speech.speak.mock.calls[0][0].lang).toBe('zh-CN');
    stopAll();
    expect(speech.cancel).toHaveBeenCalled();
    expect(getAudio().status).toBe('idle');
  });
  it('có ElevenLabs → phát tệp mp3 từ museum-guide; lời mới dừng lời cũ', async () => {
    mockFetch({ tts: 'ok' });
    await speak('a', 'xin chào', 'vi');
    expect(audios).toHaveLength(1);
    expect(audios[0].src).toMatch(/^\/mg\/api\/narration\/a{40}$/);
    expect(getAudio().engine).toBe('eleven');
    await speak('b', 'tạm biệt', 'vi');
    expect(audios[0].paused).toBe(true);
    expect(getAudio().key).toBe('b');
    stopAll();
    expect(audios[1].paused).toBe(true);
  });
});

describe('Nhà trưng bày theo 4 chủ đề', () => {
  /** Lưới 4 thẻ chủ đề ở gian chính. */
  const topicCards = async () => within(await screen.findByRole('region', { name: tr('vi', 'fourTopics') })).getAllByRole('button');
  const accent = () => (document.querySelector('.mi-topic') as HTMLElement).style.getPropertyValue('--acc');

  it('đọc, nghe giới thiệu chủ đề và mở đúng mục liên quan', async () => {
    const request = mockFetch({ tts: 'ok' });
    window.location.hash = '#museum/topic-1/hiep-dinh';
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: 'Giới thiệu chủ đề' }));
    const dialog = screen.getByRole('dialog', { name: 'Giới thiệu chủ đề' });
    const panel = within(dialog);
    expect(panel.getByText('Giới thiệu về giới tuyến.')).toBeTruthy();
    expect(panel.getByRole('heading', { name: 'Một câu chuyện từ bản đồ' })).toBeTruthy();
    expect(panel.getByRole('img', { name: 'Ảnh IMG035' })).toBeTruthy();
    expect(panel.getByTitle(cite.source_title)).toBeTruthy();
    const callsForOverview = () => request.mock.calls.filter(([url, options]) =>
      String(url).endsWith('/api/narration/generate') && String(options?.body).includes('Mời bạn xem bản đồ.'));
    expect(callsForOverview()).toHaveLength(0);
    fireEvent.click(panel.getByRole('button', { name: 'Phát thuyết minh' }));
    await waitFor(() => expect(callsForOverview()).toHaveLength(1));
    fireEvent.click(panel.getByRole('button', { name: 'Giấy thông hành' }));
    expect(screen.queryByRole('dialog', { name: 'Giới thiệu chủ đề' })).toBeNull();
    expect(window.location.hash).toBe('#museum/topic-1/thong-hanh');
    expect(screen.getByRole('complementary', { name: 'Giấy thông hành' })).toBeTruthy();
    expect(getAudio().key).not.toMatch(/^overview-/);
    // khung câu chuyện chủ đề ở cột trái phát cùng bài thuyết minh tổng quan
    fireEvent.click(screen.getByRole('button', { name: 'Nghe câu chuyện chủ đề' }));
    await waitFor(() => expect(getAudio().key).toBe('overview-topic-1|vi'));
  });

  it('#museum không còn nút trợ lý nổi, chỉ một nút tài khoản; gian chính có 4 thẻ chủ đề với tên ngắn mới, bấm thẻ 2 vào #museum/topic-2', async () => {
    mockFetch();
    const access: Access = { account: { id: 'v1', email: 'khach@example.com', role: 'visitor', display_name: 'Khách tham quan' }, allowed: true, can_enter: true,
      available_today: 1, reason: 'active_visit', server_now: 1000, active: { id: 'visit1', ticket_id: 't1', started_at: 1000, expires_at: 1300, duration_seconds: 300 } };
    const account = (variant: AccountVariant) => <MuseumAccount access={access} variant={variant} onReplayIntro={() => {}} />;
    window.location.hash = '#museum';
    render(<App account={account} />);
    const cards = await topicCards();
    expect(cards.map(c => c.querySelector('small')?.textContent)).toEqual(['Dòng sông chia cắt', 'Lũy thép tuyến đầu', 'Nam Bắc một nhà', 'Ngày đôi bờ sum họp']);
    expect(screen.queryByRole('button', { name: /^Hỏi trợ lý/ })).toBeNull();
    expect(document.querySelector('.assistant-launcher')).toBeNull();
    expect(screen.getAllByRole('button', { name: /Tài khoản|khach@example\.com|Khách tham quan/ })).toHaveLength(1);
    expect(document.querySelector('.museum-account, .compact-meter')).toBeNull();
    expect(within(screen.getByRole('group', { name: tr('vi', 'tools') })).getByRole('button', { name: 'Tài khoản: Khách tham quan' })).toBeTruthy();
    // biển tên, khung tổng quan, ô hỏi và nhân vật trang trí
    expect(screen.getByRole('heading', { level: 1, name: 'Nhà trưng bày Vĩ tuyến 17' }).previousElementSibling?.textContent).toBe('Bờ Bắc · Gian trưng bày');
    expect(screen.getByRole('region', { name: 'Nhà trưng bày Vĩ tuyến 17' })).toBeTruthy();
    expect(within(await zoneChat()).getByPlaceholderText('Hỏi về Nhà trưng bày Vĩ tuyến 17…')).toBeTruthy();
    const guide = document.querySelector('.zi-guide')!;
    expect(guide.getAttribute('aria-hidden')).toBe('true');
    expect(guide.querySelector('img')?.getAttribute('alt')).toBe('');
    expect(document.querySelector('.zi-bg img')?.getAttribute('src')).toBe('/museum-3d.png');
    fireEvent.click(cards[1]);
    expect(await screen.findByRole('complementary', { name: 'Dụng cụ đào địa đạo' })).toBeTruthy();
    expect(window.location.hash).toBe('#museum/topic-2');
  });

  it('vào chủ đề: đọc câu chuyện hiện vật; Esc về gian chính thì tắt tiếng; về bản đồ cũng tắt tiếng', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    fireEvent.click((await topicCards())[0]);
    const panel = await screen.findByRole('complementary', { name: 'Văn bản Hiệp định' });
    expect(window.location.hash).toBe('#museum/topic-1');
    expect(within(panel).getByText('Văn bản Hiệp định – đoạn một.')).toBeTruthy();
    expect(within(panel).getByText('Đoạn ba.')).toBeTruthy(); // cả câu chuyện nằm trong vùng cuộn của thẻ
    expect(within(panel).getByText('Hiện vật 1/2 · Dòng sông chia cắt')).toBeTruthy();
    expect(within(panel).getByRole('button', { name: 'Sách “Đôi bờ giới tuyến” tr.188' })).toBeTruthy();
    expect(screen.getByRole('heading', { level: 1 }).previousElementSibling?.textContent).toBe('Nhà trưng bày · Bên trong');
    expect(screen.getByText('Chủ đề 1/4')).toBeTruthy();
    expect(screen.getByText('Hiện vật trưng bày (2)')).toBeTruthy();
    speech.cancel.mockClear();
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(speech.cancel).toHaveBeenCalled();
    expect(await topicCards()).toHaveLength(4);
    expect(window.location.hash).toBe('#museum');
    // nút "Gian chính" trên hàng nút cũng về gian chính
    fireEvent.click((await topicCards())[2]);
    fireEvent.click(await screen.findByRole('button', { name: 'Về phòng trưng bày' }));
    expect(await topicCards()).toHaveLength(4);
    speech.cancel.mockClear();
    fireEvent.click(screen.getByRole('button', { name: /Quay lại bản đồ/ }));
    expect(speech.cancel).toHaveBeenCalled();
    expect(getAudio().status).toBe('idle');
  });

  it('hiện vật cần bổ sung nguồn có nhãn "Một phần chưa đủ nguồn"; hiện vật không có ảnh hiện khung "chưa có ảnh"', async () => {
    mockFetch();
    window.location.hash = '#museum/topic-1';
    render(<App />);
    const list = await screen.findByRole('navigation', { name: 'Hiện vật trong chủ đề' });
    expect(within(within(list).getByRole('button', { name: /Văn bản Hiệp định/ })).getByText('1 ảnh tư liệu')).toBeTruthy();
    const pass = within(list).getByRole('button', { name: /Giấy thông hành/ });
    expect(within(pass).getByText('Đang bổ sung nguồn')).toBeTruthy();
    fireEvent.click(pass);
    expect(pass.getAttribute('aria-current')).toBe('true');
    expect(window.location.hash).toBe('#museum/topic-1/thong-hanh');
    const card = await screen.findByRole('complementary', { name: 'Giấy thông hành' });
    expect(within(card).getByText(tr('vi', 'noArchivePhoto'))).toBeTruthy();
    expect(card.querySelector('.mi-none')).toBeTruthy();
    const warn = within(card).getByRole('button', { name: 'Một phần chưa đủ nguồn' });
    expect(within(card).queryByText(/Chưa có ảnh giấy thông hành/)).toBeNull();
    fireEvent.click(warn);
    expect(warn.getAttribute('aria-expanded')).toBe('true');
    expect(within(card).getByText(/Chưa có ảnh giấy thông hành/)).toBeTruthy();
    expect(card.querySelector('.mi-more-src .zone-sources')?.textContent).toContain('tr.188');
    // hiện vật đủ nguồn thì không có nhãn
    fireEvent.click(within(list).getByRole('button', { name: /Văn bản Hiệp định/ }));
    expect(within(await screen.findByRole('complementary', { name: 'Văn bản Hiệp định' })).queryByRole('button', { name: 'Một phần chưa đủ nguồn' })).toBeNull();
  });

  it('thanh 4 chủ đề là tablist; đổi tab thì đổi màu nhấn và push hash; hiện vật không ảnh có liên kết nguồn', async () => {
    mockFetch();
    window.location.hash = '#museum/topic-2/choi-loa';
    render(<App />);
    expect(await screen.findByRole('complementary', { name: 'Cuộc chiến chọi loa' })).toBeTruthy();
    const tabs = screen.getByRole('tablist', { name: 'Hành trình tham quan' });
    expect(within(tabs).getAllByRole('tab')).toHaveLength(4);
    expect(within(tabs).getByRole('tab', { name: /Lũy thép tuyến đầu/ }).getAttribute('aria-selected')).toBe('true');
    expect(accent()).toBe('#8a4b2a');
    expect(document.querySelector('.mi-topic')?.getAttribute('data-topic')).toBe('topic-2');
    const before = history.length;
    fireEvent.click(within(tabs).getByRole('tab', { name: /Ngày đôi bờ sum họp/ }));
    const p4 = await screen.findByRole('complementary', { name: 'Đôi bờ sum họp' });
    expect(window.location.hash).toBe('#museum/topic-4');
    expect(history.length).toBe(before + 1);
    expect(accent()).toBe('#2f7a52');
    expect(within(screen.getByRole('tablist')).getByRole('tab', { name: /Ngày đôi bờ sum họp/ }).getAttribute('aria-selected')).toBe('true');
    expect(within(p4).getByRole('link', { name: /Xem ảnh tại bài báo nguồn/ }).getAttribute('href')).toBe('https://example.org/a');
    // bàn phím: mũi tên trái chuyển sang chủ đề 3
    fireEvent.keyDown(within(screen.getByRole('tablist')).getByRole('tab', { selected: true }), { key: 'ArrowLeft' });
    expect(await screen.findByRole('complementary', { name: 'Chọi cờ' })).toBeTruthy();
    expect(accent()).toBe('#9b2c2c');
  });

  it('#museum/gioi-thieu mở panel Câu chuyện của gian khánh tiết; Esc đóng và về #museum; nút "Câu chuyện" mở lại', async () => {
    mockFetch();
    window.location.hash = '#museum/gioi-thieu';
    render(<App />);
    const panel = await screen.findByRole('dialog', { name: 'Câu chuyện' });
    expect(within(panel).getByRole('heading', { name: 'Tượng Chủ tịch Hồ Chí Minh' })).toBeTruthy();
    expect(within(panel).getByText('Giới thiệu một.')).toBeTruthy();
    expect(within(panel).getByRole('img', { name: 'Ảnh IMG035' })).toBeTruthy();
    expect(within(panel).getByTitle(cite.source_title)).toBeTruthy();
    fireEvent.keyDown(panel, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Câu chuyện' })).toBeNull();
    expect(window.location.hash).toBe('#museum');
    const opener = within(screen.getByRole('navigation', { name: 'Tư liệu của khu' })).getByRole('button', { name: 'Câu chuyện' });
    opener.focus();
    fireEvent.click(opener);
    expect(window.location.hash).toBe('#museum/gioi-thieu');
    fireEvent.keyDown(screen.getByRole('dialog', { name: 'Câu chuyện' }), { key: 'Escape' });
    expect(document.activeElement).toBe(opener);
    // Ảnh tư liệu: ảnh gian khánh tiết (không thêm ảnh mới)
    fireEvent.click(within(screen.getByRole('navigation', { name: 'Tư liệu của khu' })).getByRole('button', { name: 'Ảnh tư liệu' }));
    expect(within(screen.getByRole('dialog', { name: 'Ảnh tư liệu' })).getAllByRole('button', { name: /^Xem lớn/ })).toHaveLength(1);
  });

  it('ở #museum/topic-3 chọn "Mẹ Vĩnh Linh vá cờ" rồi hỏi: /api/chat nhận đúng zone_id, topic_id, item_id; lịch sử mở trên thẻ và quay lại được', async () => {
    const request = mockFetch();
    window.location.hash = '#museum/topic-3';
    render(<App />);
    const list = await screen.findByRole('navigation', { name: 'Hiện vật trong chủ đề' });
    fireEvent.click(within(list).getByRole('button', { name: /Mẹ Vĩnh Linh vá cờ/ }));
    expect(window.location.hash).toBe('#museum/topic-3/me-va-co');
    const card = await screen.findByRole('complementary', { name: 'Mẹ Vĩnh Linh vá cờ' });
    expect(within(card).getByText('Hiện vật 2/2 · Nam Bắc một nhà')).toBeTruthy();
    expect(within(card).getByRole('button', { name: 'Xem lớn: +2 ảnh' })).toBeTruthy(); // 4 ảnh: ảnh chính + dải ảnh phụ
    fireEvent.click(within(card).getByRole('button', { name: 'Xem lớn: Ảnh IMG046' }));
    const lb = await screen.findByRole('dialog', { name: 'Ảnh IMG046' });
    expect(within(lb).getByText('1 / 4')).toBeTruthy();
    fireEvent.keyDown(lb, { key: 'Escape' });
    const chat = await zoneChat();
    const box = within(chat).getByRole('textbox');
    expect(box.getAttribute('placeholder')).toBe('Hỏi về Mẹ Vĩnh Linh vá cờ…');
    fireEvent.click(within(card).getByRole('button', { name: 'Hỏi về hiện vật' }));
    expect(document.activeElement).toBe(box);
    fireEvent.change(box, { target: { value: 'Mẹ vá cờ như thế nào?' } });
    fireEvent.submit(box.closest('form')!);
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    const body = JSON.parse(String(request.mock.calls.find(([url]) => String(url).endsWith('/api/chat'))![1]?.body));
    expect(body.context).toEqual({ zone_id: 'museum', topic_id: 'topic-3', item_id: 'me-va-co' });
    expect(document.querySelector('.mi-topic')?.hasAttribute('data-talking')).toBe(true);
    expect(card.getAttribute('aria-hidden')).toBe('true');
    fireEvent.click(screen.getByRole('button', { name: 'Quay lại hiện vật' }));
    expect(card.getAttribute('aria-hidden')).toBeNull();
    expect(screen.getByRole('button', { name: 'Xem hội thoại (1)' })).toBeTruthy();
  });

  it('Back của trình duyệt trong nhà trưng bày: từ chủ đề về gian chính, tắt tiếng', async () => {
    mockFetch();
    window.location.hash = '#museum/topic-3';
    render(<App />);
    expect(await screen.findByRole('complementary', { name: 'Chọi cờ' })).toBeTruthy();
    speech.cancel.mockClear();
    await act(async () => { window.history.pushState({}, '', '#museum'); window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(speech.cancel).toHaveBeenCalled();
    expect(await topicCards()).toHaveLength(4);
  });

  it('đổi sang tiếng Trung: chủ đề, nhãn, ô chat và nút đều đổi theo', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    await topicCards();
    fireEvent.click(screen.getByRole('button', { name: /Ngôn ngữ/ }));
    fireEvent.click(screen.getByRole('menuitemradio', { name: /中文/ }));
    const cards = within(await screen.findByRole('region', { name: tr('zh', 'fourTopics') })).getAllByRole('button');
    expect(cards.map(c => c.querySelector('small')?.textContent)).toEqual(['分隔的河流', '前线钢铁堡垒', '南北一家', '两岸团聚']);
    expect(screen.getByRole('heading', { level: 1, name: '十七度线展厅' }).previousElementSibling?.textContent).toBe('北岸 · 展厅');
    expect(within(screen.getByRole('navigation', { name: tr('zh', 'zoneMenu') })).getByRole('button', { name: '故事' })).toBeTruthy();
    expect(screen.getByRole('button', { name: /返回地图/ })).toBeTruthy();
    expect(localStorage.getItem('tm-lang')).toBe('zh');
    const chat = await zoneChat('zh');
    expect(within(chat).getByPlaceholderText('询问关于十七度线展厅…')).toBeTruthy();
    fireEvent.click(cards[2]);
    const card = await screen.findByRole('complementary', { name: '斗旗' });
    expect(within(card).getByRole('button', { name: new RegExp(`^(${tr('zh', 'listenStory')}|${tr('zh', 'pause')})$`) })).toBeTruthy();
    expect(within(screen.getByRole('tablist')).getByRole('tab', { selected: true }).textContent).toBe('3南北一家');
  });

  it('chat trả lời có ảnh: hiện ảnh rõ, bấm để xem lớn, Esc để đóng', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    await topicCards();
    const chat = await zoneChat();
    const input = within(chat).getByRole('textbox', { name: /Câu hỏi tra cứu/ });
    fireEvent.change(input, { target: { value: 'Đấu loa?' } });
    fireEvent.click(within(chat).getByRole('button', { name: 'Gửi câu hỏi' }));
    expect(await within(chat).findByText('Câu trả lời có ảnh.')).toBeTruthy();
    expect(within(chat).getByText((_, el) => !!el?.classList.contains('chat-context-chip') && el.textContent === 'Đang hỏi về: Nhà trưng bày Vĩ tuyến 17')).toBeTruthy();
    // đã hỏi: lịch sử thay chỗ khung tổng quan và lưới chủ đề
    expect(screen.queryByRole('region', { name: tr('vi', 'fourTopics') })).toBeNull();
    const thumbs = within(chat).getAllByRole('button', { name: /Xem lớn: Ảnh IMG04/ });
    expect(thumbs).toHaveLength(2);
    fireEvent.click(thumbs[1]);
    const dlg = await screen.findByRole('dialog', { name: 'Ảnh IMG042' });
    expect(within(dlg).getByText('2 / 2')).toBeTruthy();
    fireEvent.keyDown(dlg, { key: 'Escape' });
    await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Ảnh IMG042' })).toBeNull());
    fireEvent.click(within(chat).getByRole('button', { name: 'Xoá hội thoại' }));
    expect(screen.queryByText(CHAT.answer)).toBeNull();
    expect(await topicCards()).toHaveLength(4);
    expect(within(chat).getByRole('textbox', { name: /Câu hỏi tra cứu/ })).toBe(input);
  });
});

describe('Các khu khác', () => {
  it('khu Cầu có người hướng dẫn, thanh chat và câu chuyện theo ngôn ngữ', async () => {
    mockFetch();
    localStorage.setItem('tm-lang', 'en');
    window.location.hash = '#bridge';
    render(<App />);
    expect(await screen.findByRole('heading', { level: 1, name: 'Hien Luong Bridge' })).toBeTruthy();
    // nhân vật hướng dẫn: ảnh trang trí, đúng nhân vật của khu, không chặn chuột
    const guide = document.querySelector('.zi-guide')!;
    expect(guide.getAttribute('aria-hidden')).toBe('true');
    expect(guide.querySelector('img')?.getAttribute('src')).toBe('/soldier-guide-present.png');
    expect(guide.querySelector('img')?.getAttribute('alt')).toBe('');
    // câu chuyện theo ngôn ngữ nằm trong panel "Stories"
    fireEvent.click(within(screen.getByRole('navigation', { name: tr('en', 'zoneMenu') })).getByRole('button', { name: 'Stories' }));
    const panel = screen.getByRole('dialog', { name: 'Stories' });
    expect(within(panel).getByRole('heading', { name: 'The two-coloured bridge' })).toBeTruthy();
    fireEvent.keyDown(panel, { key: 'Escape' });
    const chat = await zoneChat('en');
    expect(within(chat).getByPlaceholderText('Ask about Hien Luong Bridge…')).toBeTruthy();
    fireEvent.click(within(chat).getByRole('button', { name: 'Why did Hien Luong Bridge have two colours?' }));
    // chip ngữ cảnh (tên nơi tô vàng nằm trong <b>) gồm cả câu chuyện đang chọn
    expect(await within(chat).findByText((_, el) => !!el?.classList.contains('chat-context-chip') && el.textContent === 'Asking about: Hien Luong Bridge › The two-coloured bridge')).toBeTruthy();
    speech.cancel.mockClear();
    await act(async () => { window.history.pushState({}, '', '/'); window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(speech.cancel).toHaveBeenCalled(); // Back của trình duyệt cũng tắt tiếng
  });
});

describe('Trợ lý nổi (P0.1)', () => {
  it('5 khu toàn màn hình (cả Nhà trưng bày) có chat ngay trong trang, không có nút trợ lý nổi; bản đồ vẫn có', async () => {
    mockFetch();
    for (const hash of ['#museum', '#museum/topic-1', '#bridge', '#flag', '#monument', '#union']) {
      window.location.hash = hash;
      const view = render(<App />);
      expect(await zoneChat()).toBeTruthy();
      expect(screen.queryByRole('button', { name: /^Hỏi trợ lý/ })).toBeNull();
      expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
      view.unmount();
    }
    window.location.hash = '';
    render(<App />);
    const chat = await openChat();
    fireEvent.keyDown(chat, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
  });

  it('mỗi khu giữ hội thoại riêng: sang khu khác thấy lịch sử của khu đó, quay lại vẫn còn câu đã hỏi', async () => {
    const request = mockFetch();
    window.location.hash = '#bridge';
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: 'Cầu Hiền Lương' });
    let chat = await zoneChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Vì sao cầu có hai màu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    // Sang Kỳ đài: luồng riêng, chưa có câu hỏi của khu Cầu, không có dòng phân cách
    await act(async () => { window.location.hash = '#flag'; });
    await screen.findByRole('heading', { level: 1, name: 'Kỳ đài Hiền Lương' });
    chat = await zoneChat();
    expect(within(chat).queryByText('Vì sao cầu có hai màu?')).toBeNull();
    expect(within(chat).queryByText(/Bạn đã chuyển sang/)).toBeNull();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cột cờ cao bao nhiêu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    // Quay lại Cầu: vẫn thấy câu đã hỏi ở Cầu, không thấy câu của Kỳ đài
    await act(async () => { window.location.hash = '#bridge'; });
    await screen.findByRole('heading', { level: 1, name: 'Cầu Hiền Lương' });
    chat = await zoneChat();
    expect(within(chat).getByText('Vì sao cầu có hai màu?')).toBeTruthy();
    expect(within(chat).queryByText('Cột cờ cao bao nhiêu?')).toBeNull();
    expect(within(chat).getByRole('log', { name: 'Hội thoại tại Cầu Hiền Lương' })).toBeTruthy();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu dài bao nhiêu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await waitFor(() => expect(within(chat).getAllByText(CHAT.answer)).toHaveLength(2));
    const bodies = request.mock.calls.filter(([url]) => String(url).endsWith('/api/chat')).map(([, o]) => JSON.parse(String(o?.body)));
    expect(bodies.map(b => b.context.zone_id)).toEqual(['bridge', 'flag', 'bridge']);
    expect(bodies[0].session_id).not.toBe(bodies[1].session_id);
    expect(bodies[2].session_id).toBe(bodies[0].session_id); // quay lại đúng chỗ: tiếp tục phiên của khu
    // Xoá hội thoại chỉ xoá khu đang xem
    fireEvent.click(within(chat).getByRole('button', { name: 'Xoá hội thoại' }));
    expect(within(chat).queryByText('Vì sao cầu có hai màu?')).toBeNull();
    await act(async () => { window.location.hash = '#flag'; });
    await screen.findByRole('heading', { level: 1, name: 'Kỳ đài Hiền Lương' });
    expect(within(await zoneChat()).getByText('Cột cờ cao bao nhiêu?')).toBeTruthy();
  });

  it('đổi chủ đề / hiện vật trong cùng khu không xoá hội thoại', async () => {
    const request = mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    await screen.findByRole('region', { name: tr('vi', 'fourTopics') });
    let chat = await zoneChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Đấu loa?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    expect(within(chat).getByRole('log', { name: 'Hội thoại tại Nhà trưng bày Vĩ tuyến 17' })).toBeTruthy();
    await act(async () => { window.history.pushState({}, '', '#museum/topic-3'); window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(await screen.findByRole('complementary', { name: 'Chọi cờ' })).toBeTruthy();
    // lịch sử của khu vẫn còn: thu gọn, mở lại bằng nút "Xem hội thoại"
    fireEvent.click(screen.getByRole('button', { name: 'Xem hội thoại (1)' }));
    chat = await zoneChat();
    expect(within(chat).getByText('Đấu loa?')).toBeTruthy();
    expect(within(chat).getByText(/Bạn đã chuyển sang: Nhà trưng bày Vĩ tuyến 17/)).toBeTruthy();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cột cờ?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await waitFor(() => expect(within(chat).getAllByText(CHAT.answer)).toHaveLength(2));
    const bodies = request.mock.calls.filter(([url]) => String(url).endsWith('/api/chat')).map(([, o]) => JSON.parse(String(o?.body)));
    expect(bodies.map(b => b.context.zone_id)).toEqual(['museum', 'museum']);
    expect(bodies[1].context.topic_id).toBe('topic-3');
    // Cùng khu: cùng phiên, để câu nối tiếp ở hiện vật mới vẫn hiểu câu trước; phạm vi truy xuất đi theo context.
    expect(bodies[1].session_id).toBe(bodies[0].session_id);
  });

  it('hiện chấm báo khi có câu trả lời mới lúc khung chat đang đóng', async () => {
    const request = mockFetch();
    const defaultFetch = request.getMockImplementation()!;
    let pending: ((response: Response) => void) | undefined;
    request.mockImplementation((input, init) => {
      if (String(input).includes('/api/chat')) return new Promise(resolve => { pending = resolve; });
      return defaultFetch(input, init);
    });
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Xin hỏi' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    fireEvent.keyDown(chat, { key: 'Escape' });
    await act(async () => { pending?.(new Response(JSON.stringify(CHAT))); });
    expect(await screen.findByRole('button', { name: 'Hỏi trợ lý – có câu trả lời mới' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /^Hỏi trợ lý/ }));
    expect(within(screen.getByRole('dialog', { name: 'Trợ lý AI' })).getByText(CHAT.answer)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Hỏi trợ lý' })).toBeTruthy();
  });
});

describe('Gợi ý câu hỏi (P0.2)', () => {
  it('chọn tiếng Trung ở #bridge thì thấy nhóm gợi ý bằng tiếng Trung', async () => {
    mockFetch();
    localStorage.setItem('tm-lang', 'zh');
    window.location.hash = '#bridge';
    render(<App />);
    const chat = await zoneChat('zh');
    const group = within(chat).getByRole('group', { name: '推荐问题' });
    expect(within(group).getByRole('button', { name: '贤良桥为什么有两种颜色？' })).toBeTruthy();
  });

  it('sau câu trả lời có 2 câu hỏi tiếp theo, không lặp câu đã hỏi; câu xã giao không gọi backend', async () => {
    const request = mockFetch();
    window.location.hash = '#bridge';
    render(<App />);
    const chat = await zoneChat();
    fireEvent.click(within(chat).getByRole('button', { name: 'Vì sao cầu Hiền Lương có hai màu?' }));
    const next = await within(chat).findByRole('group', { name: 'Hỏi tiếp' });
    const labels = within(next).getAllByRole('button').map(b => b.textContent);
    expect(labels).toEqual(['Cầu Hiền Lương được xây lần đầu khi nào?', '"Đổi bờ ngày chẵn, ngày lẻ" là gì?']);
    const chatCalls = () => request.mock.calls.filter(([url]) => String(url).endsWith('/api/chat')).length;
    expect(chatCalls()).toBe(1);
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Xin chào!' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(within(chat).getByText(/Tôi là trợ lý thuyết minh/)).toBeTruthy();
    expect(within(within(chat).getByRole('group', { name: 'Hỏi tiếp' })).getAllByRole('button')).toHaveLength(3);
    expect(chatCalls()).toBe(1);
  });

  it('trang chủ có gợi ý ở cả tiếng Anh', async () => {
    mockFetch();
    localStorage.setItem('tm-lang', 'en');
    render(<App />);
    const chat = await openChat('Ask the guide', 'AI assistant');
    expect(within(chat).getByRole('button', { name: 'Where should I start my visit?' })).toBeTruthy();
  });
});

describe('Ẩn mã nội bộ (P0.3)', () => {
  const article = { source_id: 'SRC004', source_title: 'Những màn chọi cờ, đấu loa (phóng sự)', source_type: 'SECONDARY_ARTICLE', printed_page: null, provision: 'dòng 18', verified_anchor: true };
  const withCodes = () => {
    const request = mockFetch();
    const base = request.getMockImplementation()!;
    request.mockImplementation(async (input, init) => {
      const url = String(input);
      const json = (b: unknown) => new Response(JSON.stringify(b), { status: 200 });
      if (url.endsWith('/api/zones/bridge')) {
        return json({ ...BRIDGE, images: [{ ...img('IMG004'), title: 'Ảnh bờ sông', time_period: 'Chưa xác định' }],
          stories: BRIDGE.stories.map(s => ({ ...s, citations: [cite, { ...cite, printed_page: 189 }, article] })) });
      }
      if (url.endsWith('/api/chat')) {
        return json({ ...CHAT, mode: 'extractive_fallback', images: [{ ...img('IMG041'), title: 'Ảnh cầu', time_period: 'Chưa xác định' }],
          sources: [{ label: 'S1', source_title: 'Về lịch sử cầu Hiền Lương (bài viết)', source_type: 'SECONDARY_ARTICLE', printed_page: null, provision: 'dòng 20–25',
            content: '[S1] [Chú thích ảnh trong bài: Cầu] Đoạn tư liệu.' }] });
      }
      return base(input, init);
    });
  };

  it('trang Cầu và câu trả lời chat không còn SRC0, "dòng ", "Chưa xác định", [S1], image_id', async () => {
    withCodes();
    window.location.hash = '#bridge';
    render(<App />);
    const panel = await openPanel('Câu chuyện');
    await within(panel).findByRole('heading', { name: 'Cây cầu hai màu sơn' });
    expect(within(panel).getByText('Sách “Đôi bờ giới tuyến” tr.188, 189')).toBeTruthy();
    fireEvent.click(within(panel).getByRole('button', { name: 'Xem lớn' }));
    const chat = await zoneChat();
    fireEvent.click(within(chat).getAllByRole('button', { name: /Vì sao cầu/ })[0]);
    // P2.2: chế độ dự phòng hiện câu thân thiện thay cho thông báo kỹ thuật của backend
    await within(chat).findByText('Trợ lý đang bận, dưới đây là các đoạn tư liệu liên quan.');
    expect(within(chat).getByText('Đoạn tư liệu.')).toBeTruthy();
    expect(within(chat).getByText('¹ Về lịch sử cầu Hiền Lương')).toBeTruthy();
    fireEvent.click(within(chat).getByRole('button', { name: /Xem lớn: Ảnh cầu/ }));
    const text = document.body.textContent ?? '';
    for (const code of ['SRC0', 'dòng ', 'Chưa xác định', '[S1]', 'IMG041', 'IMG004']) expect(text, code).not.toContain(code);
  });

  it('?debug=1 hiện lại mã gốc cho nhóm phát triển', async () => {
    withCodes();
    window.history.replaceState({}, '', '/?debug=1#bridge');
    try {
      render(<App />);
      const panel = await openPanel('Câu chuyện');
      await within(panel).findByRole('heading', { name: 'Cây cầu hai màu sơn' });
      expect(document.body.textContent).toContain('SRC004');
    } finally { window.history.replaceState({}, '', '/'); }
  });
});

describe('Nội dung tổng quan (P0.4)', () => {
  it('popup địa điểm hiện đoạn tổng quan và điểm nổi bật theo ngôn ngữ, không còn ghi chú nội bộ', async () => {
    mockFetch();
    const { ZONE_TEXT } = await import('../i18n');
    for (const lang of ['vi', 'en', 'zh'] as const) {
      localStorage.setItem('tm-lang', lang);
      const view = render(<App />);
      fireEvent.click(screen.getByRole('button', { name: tr(lang, 'mapPlaces') }));
      for (const id of ['bridge', 'union'] as const) {
        fireEvent.click(within(screen.getByRole('dialog', { name: tr(lang, 'chooseDestination') })).getByRole('button', { name: new RegExp(ZONE_TEXT[id].title[lang]) }));
        const popup = screen.getByRole('dialog', { name: ZONE_TEXT[id].title[lang] });
        expect(within(popup).getByText(ZONE_TEXT[id].description[lang])).toBeTruthy();
        expect(within(popup).getByText(ZONE_TEXT[id].highlights[lang][0])).toBeTruthy();
        expect(popup.textContent).not.toMatch(/cần đối chiếu|bản demo/);
        fireEvent.keyDown(popup, { key: 'Escape' });
        fireEvent.click(screen.getByRole('button', { name: tr(lang, 'mapPlaces') }));
      }
      view.unmount();
    }
  });
});

describe('Header gọn trên điện thoại (P0.5)', () => {
  it('trang khu: menu "⋯" chứa bản đồ, nghe, âm thanh, toàn màn hình, chia sẻ, sao chép; Esc đóng và trả focus', async () => {
    mockFetch();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    window.location.hash = '#bridge';
    render(<App />);
    await screen.findByRole('heading', { level: 1, name: 'Cầu Hiền Lương' });
    const tools = screen.getByRole('group', { name: tr('vi', 'tools') });
    const more = within(tools).getByRole('button', { name: 'Công cụ khác' });
    expect(within(tools).getByRole('button', { name: 'Ngôn ngữ: Tiếng Việt' }).textContent).toContain('VI');
    fireEvent.click(more);
    const menu = screen.getByRole('menu', { name: 'Công cụ khác' });
    const labels = [...menu.querySelectorAll('button')].map(b => b.textContent);
    expect(labels[0]).toBe('Quay lại bản đồ');
    expect(labels[1]).toMatch(/^(Nghe thuyết minh khu này|Tạm dừng thuyết minh)$/);
    expect(labels.slice(2)).toEqual(['Tắt âm thanh', 'Toàn màn hình', 'Chia sẻ', 'Sao chép liên kết']);
    expect(document.activeElement?.textContent).toBe('Quay lại bản đồ');
    fireEvent.keyDown(document.activeElement!, { key: 'ArrowDown' });
    expect(document.activeElement?.textContent).toBe(labels[1]);
    fireEvent.keyDown(document.activeElement!, { key: 'Escape' });
    expect(screen.queryByRole('menu', { name: 'Công cụ khác' })).toBeNull();
    expect(document.activeElement).toBe(more);
    fireEvent.click(more);
    fireEvent.click(within(screen.getByRole('menu', { name: 'Công cụ khác' })).getByRole('menuitem', { name: 'Sao chép liên kết' }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith(location.href));
    expect(screen.queryByRole('menu', { name: 'Công cụ khác' })).toBeNull();
  });

  it('trang chủ: menu "⋯" chứa âm thanh, toàn màn hình, chia sẻ, sao chép', async () => {
    mockFetch();
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: 'Công cụ khác' }));
    const menu = screen.getByRole('menu', { name: 'Công cụ khác' });
    // desktop CSS ẩn 4 mục data-dup vì đã có trên thanh công cụ
    expect([...menu.querySelectorAll('button')].map(b => b.textContent)).toEqual(['Tắt âm thanh', 'Toàn màn hình', 'Chia sẻ', 'Sao chép liên kết']);
  });
});

describe('Chọn ngôn ngữ lần đầu và ghim bản đồ (P1.1)', () => {
  it('đoán ngôn ngữ từ trình duyệt', () => {
    expect(guessLang('vi-VN')).toBe('vi');
    expect(guessLang('zh-TW')).toBe('zh');
    expect(guessLang('fr-FR')).toBe('en');
  });

  it('lần đầu hiện dialog chọn ngôn ngữ, chọn sẵn theo trình duyệt, lưu lại và lần sau không hỏi', () => {
    mockFetch();
    localStorage.removeItem('tm-lang');
    vi.spyOn(navigator, 'language', 'get').mockReturnValue('zh-CN');
    const view = render(<App />);
    const dialog = screen.getByRole('dialog', { name: 'Chọn ngôn ngữ · Choose your language · 选择语言' });
    const zh = within(dialog).getByRole('button', { name: /中文/ });
    expect(zh.getAttribute('aria-current')).toBe('true');
    expect(document.activeElement).toBe(zh);
    fireEvent.click(within(dialog).getByRole('button', { name: /English/ }));
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(localStorage.getItem('tm-lang')).toBe('en');
    expect(screen.getByRole('button', { name: 'Places' })).toBeTruthy();
    view.unmount();
    render(<App />);
    expect(screen.queryByRole('dialog')).toBeNull();
  });

  it('danh sách địa điểm đánh số khớp với số trên ghim', () => {
    mockFetch();
    render(<App />);
    fireEvent.click(screen.getByRole('button', { name: 'Địa điểm' }));
    const cards = within(screen.getByRole('dialog', { name: 'Chọn địa điểm tham quan' })).getAllByRole('button').filter(b => b.classList.contains('home-place-card'));
    expect(cards.map(c => c.querySelector('.home-place-no')?.textContent)).toEqual(['1', '2', '3', '4', '5']);
  });
});

describe('Micro và tự đọc câu trả lời (P1.2)', () => {
  class FakeRecognition {
    static last: FakeRecognition | null = null;
    lang = ''; interimResults = false; continuous = true;
    onresult: any; onerror: any; onend: any;
    start = vi.fn(); stop = vi.fn(() => this.onend?.()); abort = vi.fn();
    constructor() { FakeRecognition.last = this; }
  }

  it('trình duyệt không có SpeechRecognition thì ẩn nút micro', async () => {
    mockFetch();
    render(<App />);
    const chat = await openChat();
    expect(within(chat).queryByRole('button', { name: 'Nhập bằng giọng nói' })).toBeNull();
  });

  it('không có processLocally vẫn dùng được: báo một lần, chữ hiện dần, bấm lại để dừng', async () => {
    mockFetch();
    (window as any).webkitSpeechRecognition = FakeRecognition;
    try {
      render(<App />);
      const chat = await openChat();
      fireEvent.click(within(chat).getByRole('button', { name: 'Nhập bằng giọng nói' }));
      const rec = FakeRecognition.last!;
      expect(rec.start).toHaveBeenCalled();
      expect(rec.interimResults).toBe(true);
      const mic = within(chat).getByRole('button', { name: 'Dừng nghe' });
      expect(mic.getAttribute('aria-pressed')).toBe('true');
      expect(within(chat).getByText('Nhận dạng giọng nói dùng dịch vụ của trình duyệt.')).toBeTruthy();
      act(() => rec.onresult({ results: [[{ transcript: 'Cầu Hiền' }]] }));
      expect((within(chat).getByRole('textbox') as HTMLInputElement).value).toBe('Cầu Hiền');
      act(() => rec.onresult({ results: [[{ transcript: 'Cầu Hiền' }], [{ transcript: ' Lương' }]] }));
      expect((within(chat).getByRole('textbox') as HTMLInputElement).value).toBe('Cầu Hiền Lương');
      fireEvent.click(mic);
      expect(rec.stop).toHaveBeenCalled();
      expect(within(chat).getByRole('button', { name: 'Nhập bằng giọng nói' }).getAttribute('aria-pressed')).toBe('false');
      expect(localStorage.getItem('tm-speech-note')).toBe('1');
    } finally { delete (window as any).webkitSpeechRecognition; }
  });

  it('bật "Tự đọc câu trả lời" thì câu trả lời mới được đọc; câu hỏi mới dừng giọng đọc cũ', async () => {
    mockFetch({ tts: 'ok' });
    render(<App />);
    const chat = await openChat();
    const sw = within(chat).getByRole('switch', { name: 'Tự đọc câu trả lời' });
    fireEvent.click(sw);
    expect(sw.getAttribute('aria-checked')).toBe('true');
    expect(localStorage.getItem('tm-autoread')).toBe('1');
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu Hiền Lương?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await within(chat).findByText(CHAT.answer);
    // audio.ts cache URL theo nội dung (test trước có thể đã sinh), nên kiểm tra trạng thái phát thay vì đếm request
    await waitFor(() => expect(getAudio().key).toBe('chat:1'));
    await waitFor(() => expect(getAudio().status).toBe('playing'));
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Câu khác?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(getAudio().status).toBe('idle');
    stopAll();
  });
});

describe('Lộ trình và điểm tiếp theo (P1.3)', () => {
  it('bắt đầu từ 0/5 ở mỗi lần vào, không đọc số đã xem của người trước', async () => {
    mockFetch(); localStorage.setItem('tm-visited', JSON.stringify(['museum', 'flag', 'bridge', 'union', 'monument']));
    window.location.hash = '';
    const first = render(<App />);
    expect(await screen.findByText('Đã tham quan 0/5')).toBeTruthy();
    first.unmount();
    const previousEntry = render(<App initialVisited={['bridge', 'flag']} />);
    expect(await screen.findByText('Đã tham quan 2/5')).toBeTruthy();
    previousEntry.unmount();
    render(<App />);
    expect(await screen.findByText('Đã tham quan 0/5')).toBeTruthy();
  });
  it('thẻ "Điểm tiếp theo" theo lộ trình museum → flag → bridge → union → monument; ghi lại khu đã xem', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: /Điểm tiếp theo: Kỳ đài Hiền Lương/ }));
    await waitFor(() => expect(window.location.hash).toBe('#flag'));
    fireEvent.click(await screen.findByRole('button', { name: /Điểm tiếp theo: Cầu Hiền Lương/ }));
    await waitFor(() => expect(window.location.hash).toBe('#bridge'));
    expect(localStorage.getItem('tm-visited')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /Quay lại bản đồ/ }));
    expect(await screen.findByText('Đã tham quan 3/5')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Địa điểm' }));
    const list = screen.getByRole('dialog', { name: 'Chọn địa điểm tham quan' });
    expect(within(list).getByRole('button', { name: /Kỳ đài Hiền Lương ✓ \(đã tham quan\)/ })).toBeTruthy();
    expect(within(list).getByRole('button', { name: /^Nhà trưng bày/ }).textContent).toContain('✓');
    expect(within(list).getByRole('button', { name: /Nhà Liên hợp/ }).textContent).not.toContain('✓');
  });

  it('điểm cuối lộ trình (Tượng đài) không có thẻ "Điểm tiếp theo"', async () => {
    mockFetch();
    window.location.hash = '#monument';
    render(<App />);
    await screen.findByRole('heading', { level: 1 });
    expect(screen.queryByRole('button', { name: /Điểm tiếp theo/ })).toBeNull();
    window.location.hash = '';
  });
});

describe('Mã QR điểm tham quan (P1.4)', () => {
  it('mở từ QR (?from=qr) thì nhảy tới hiện vật, ô hỏi trong trang có gợi ý của chủ đề, không tự phát; bấm "Nghe câu chuyện" mới phát', async () => {
    const request = mockFetch({ tts: 'ok' });
    window.history.replaceState({}, '', '/?from=qr#museum/topic-1/hiep-dinh');
    try {
      render(<App />);
      const card = await screen.findByRole('complementary', { name: 'Văn bản Hiệp định' });
      const chat = await zoneChat();
      expect(within(chat).getByPlaceholderText('Hỏi về Văn bản Hiệp định…')).toBeTruthy();
      expect(within(chat).getByRole('button', { name: 'Hiệp định Giơ-ne-vơ được ký khi nào?' })).toBeTruthy();
      expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
      expect(window.location.search).toBe('');
      expect(window.location.hash).toBe('#museum/topic-1/hiep-dinh');
      const narrationCalls = () => request.mock.calls.filter(([url]) => String(url).endsWith('/api/narration/generate')).length;
      expect(narrationCalls()).toBe(0);
      fireEvent.click(within(card).getByRole('button', { name: 'Nghe câu chuyện' }));
      await waitFor(() => expect(getAudio().key).toMatch(/^topic-hiep-dinh/));
      stopAll();
    } finally { window.history.replaceState({}, '', '/'); }
  });

  it('không có ?from=qr thì không tự mở trợ lý', async () => {
    mockFetch();
    window.location.hash = '#museum/topic-1/hiep-dinh';
    render(<App />);
    await screen.findByRole('complementary', { name: 'Văn bản Hiệp định' });
    expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
  });

  it('AdminPanel liệt kê QR cho 5 khu vực và mọi hiện vật, có nút tải PNG và in', async () => {
    const request = mockFetch();
    const base = request.getMockImplementation()!;
    request.mockImplementation(async (input, init) => {
      const url = String(input);
      const json = (b: unknown) => new Response(JSON.stringify(b), { status: 200 });
      if (url.endsWith('/api/admin/stats')) return json({ visitors: 0, admissions: 0, demo_total_vnd: 0, tickets: {}, published: {} });
      if (url.includes('/api/tickets/day')) return json({ visit_date: '2026-11-28', orders: 0, guests: 0, admitted: 0, by_type: {}, items: [] });
      if (url.endsWith('/api/zones/museum')) {
        // như trình duyệt thật: request bị huỷ thì không trả dữ liệu (bắt lỗi effect tự huỷ request)
        await new Promise(r => setTimeout(r, 20));
        if (init?.signal?.aborted) throw new DOMException('Aborted', 'AbortError');
      }
      return base(input, init);
    });
    const print = vi.spyOn(window, 'print').mockImplementation(() => {});
    render(<AdminPanel />);
    const details = screen.getByText('In mã QR điểm tham quan').closest('details')!;
    details.open = true;
    fireEvent(details, new Event('toggle'));
    const grid = await screen.findByRole('list', { name: 'Mã QR điểm tham quan' });
    await waitFor(() => expect(within(grid).getAllByRole('img')).toHaveLength(5 + 7));
    const loa = within(grid).getByRole('img', { name: 'Mã QR: Cuộc chiến chọi loa' }).getAttribute('src')!;
    expect(decodeURIComponent(loa)).toContain('/mg/api/qr/place?path=#museum/topic-2/choi-loa');
    expect(within(grid).getByRole('img', { name: 'Mã QR: Cầu Hiền Lương' }).getAttribute('src')).toContain(encodeURIComponent('#bridge'));
    expect(within(grid).getAllByRole('link', { name: 'Tải PNG' })[0].getAttribute('download')).toBe('qr-bridge.png');
    fireEvent.click(screen.getByRole('button', { name: 'In lưới mã QR' }));
    expect(print).toHaveBeenCalled();
    expect(document.body.classList.contains('printing-qr')).toBe(true);
    window.dispatchEvent(new Event('afterprint'));
    expect(document.body.classList.contains('printing-qr')).toBe(false);
  });
});

describe('Cảnh báo lần đầu và lỗi thân thiện (P2.1, P2.2)', () => {
  it('lần đầu mở chat có câu cảnh báo; bấm "Đã hiểu" thì lần sau không hiện', async () => {
    mockFetch();
    const view = render(<App />);
    let chat = await openChat();
    const note = within(chat).getByRole('note');
    expect(note.textContent).toContain('Trợ lý trả lời dựa trên tư liệu đã kiểm chứng');
    fireEvent.click(within(note).getByRole('button', { name: 'Đã hiểu' }));
    expect(within(chat).queryByRole('note')).toBeNull();
    expect(localStorage.getItem('tm-chat-note')).toBe('1');
    view.unmount();
    render(<App />);
    chat = await openChat();
    expect(within(chat).queryByText(/Trợ lý trả lời dựa trên tư liệu/)).toBeNull();
  });

  it('chế độ extractive_fallback: câu thân thiện, đoạn tư liệu mở sẵn, nút "Thử lại" gửi lại câu hỏi', async () => {
    const request = mockFetch();
    const base = request.getMockImplementation()!;
    let calls = 0;
    request.mockImplementation(async (input, init) => {
      if (String(input).endsWith('/api/chat')) {
        calls += 1;
        return new Response(JSON.stringify(calls === 1
          ? { answer: 'LLM unavailable: ollama timeout', mode: 'extractive_fallback', insufficient_evidence: false, images: [],
              sources: [{ label: 'S1', source_title: 'Đôi bờ giới tuyến (1954–1967)', source_type: 'BOOK', printed_page: 183, provision: null, content: 'Đoạn sách về cầu.' }] }
          : CHAT), { status: 200 });
      }
      return base(input, init);
    });
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu xây năm nào?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText('Trợ lý đang bận, dưới đây là các đoạn tư liệu liên quan.')).toBeTruthy();
    expect(within(chat).queryByText(/ollama timeout/)).toBeNull();
    expect(within(chat).getByText('Đoạn sách về cầu.').closest('details')?.open).toBe(true);
    expect(within(chat).getByText(/¹ Đôi bờ giới tuyến – tr\.183/)).toBeTruthy();
    expect(within(chat).queryByRole('group', { name: 'Hỏi tiếp' })).toBeNull();
    fireEvent.click(within(chat).getByRole('button', { name: 'Thử lại' }));
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    const bodies = request.mock.calls.filter(([url]) => String(url).endsWith('/api/chat')).map(([, o]) => JSON.parse(String(o?.body)).message);
    expect(bodies).toEqual(['Cầu xây năm nào?', 'Cầu xây năm nào?']);
  });
});

describe('Đánh giá câu trả lời (P2.3)', () => {
  it('bấm 👎 gửi POST /api/chat/feedback có X-Museum-Action, kèm câu hỏi và ngữ cảnh; sau đó cảm ơn', async () => {
    const request = mockFetch();
    const base = request.getMockImplementation()!;
    request.mockImplementation(async (input, init) => {
      if (String(input).endsWith('/api/chat/feedback')) return new Response(JSON.stringify({ id: 'f1', vote: 'down' }), { status: 201 });
      return base(input, init);
    });
    window.location.hash = '#bridge';
    render(<App />);
    const chat = await zoneChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu có mấy nhịp?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await within(chat).findByText(CHAT.answer);
    fireEvent.click(within(chat).getByRole('button', { name: 'Câu trả lời chưa tốt' }));
    expect(within(chat).getByText(/Cảm ơn bạn đã góp ý!/)).toBeTruthy();
    expect(within(chat).queryByRole('button', { name: 'Câu trả lời hữu ích' })).toBeNull();
    const call = request.mock.calls.find(([url]) => String(url).endsWith('/api/chat/feedback'))!;
    expect((call[1]?.headers as Record<string, string>)['X-Museum-Action']).toBe('1');
    const body = JSON.parse(String(call[1]?.body));
    expect(body).toMatchObject({ vote: 'down', language: 'vi', question: 'Cầu có mấy nhịp?', answer: CHAT.answer, mode: 'llm' });
    expect(body.context.zone_id).toBe('bridge');
  });

  it('câu xã giao (trả lời tại frontend) không có nút đánh giá', async () => {
    mockFetch();
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'xin chào' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(within(chat).queryByRole('button', { name: 'Câu trả lời chưa tốt' })).toBeNull();
  });

  it('AdminPanel hiện các câu bị 👎 gần đây', async () => {
    const request = mockFetch();
    const base = request.getMockImplementation()!;
    request.mockImplementation(async (input, init) => {
      const url = String(input);
      const json = (b: unknown) => new Response(JSON.stringify(b), { status: 200 });
      if (url.includes('/api/admin/feedback')) return json({ items: [{ id: 'a', created_at: 1764300000, language: 'en', zone_id: 'bridge', question: 'How long is the bridge?', answer: 'Not enough evidence.', mode: 'abstain' }] });
      if (url.endsWith('/api/admin/stats')) return json({ visitors: 0, admissions: 0, demo_total_vnd: 0, tickets: {}, published: {} });
      if (url.includes('/api/tickets/day')) return json({ visit_date: '2026-11-28', orders: 0, guests: 0, admitted: 0, by_type: {}, items: [] });
      return base(input, init);
    });
    render(<AdminPanel />);
    const list = await screen.findByRole('region', { name: 'Câu trả lời bị đánh giá chưa tốt' });
    expect(await within(list).findByText('How long is the bridge?')).toBeTruthy();
    expect(within(list).getByText(/Cầu Hiền Lương · EN · abstain/)).toBeTruthy();
  });
});

describe('Trang khu dạng trợ lý ảo toàn màn hình', () => {
  const chatBodies = (request: ReturnType<typeof mockFetch>) =>
    request.mock.calls.filter(([url]) => String(url).endsWith('/api/chat')).map(([, o]) => JSON.parse(String(o?.body)));

  it('bấm câu gợi ý ở #bridge gửi /api/chat với context.zone_id = bridge và hiện câu trả lời ngay trong cột', async () => {
    const request = mockFetch();
    window.location.hash = '#bridge';
    render(<App />);
    const chat = await zoneChat();
    fireEvent.click(within(chat).getByRole('button', { name: 'Vì sao cầu Hiền Lương có hai màu?' }));
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    expect(chatBodies(request)[0]).toMatchObject({ message: 'Vì sao cầu Hiền Lương có hai màu?', context: { zone_id: 'bridge', item_id: 'cau-hai-mau' } });
    // câu trả lời vẫn có nguồn và nút nghe; khung tổng quan nhường chỗ cho hội thoại
    expect(within(chat).getByText(/¹ Sách – tr\.114/)).toBeTruthy();
    expect(within(chat).getByRole('button', { name: 'Nghe câu trả lời' })).toBeTruthy();
    expect(within(chat).queryByRole('button', { name: 'Nghe thuyết minh khu này' })).toBeNull();
  });

  it('mở panel Câu chuyện, chọn câu chuyện khác rồi hỏi: /api/chat nhận đúng item_id; Esc đóng panel và trả focus', async () => {
    const request = mockFetch();
    const base = request.getMockImplementation()!;
    const second = { ...BRIDGE.stories[0], id: 'doi-bo', period: '1954–1967', title: { vi: 'Đổi bờ ngày chẵn, ngày lẻ', en: 'Changing banks', zh: '互换河岸' } };
    request.mockImplementation(async (input, init) => String(input).endsWith('/api/zones/bridge')
      ? new Response(JSON.stringify({ ...BRIDGE, stories: [...BRIDGE.stories, second] }), { status: 200 }) : base(input, init));
    window.location.hash = '#bridge';
    render(<App />);
    const opener = await within(await screen.findByRole('navigation', { name: 'Tư liệu của khu' })).findByRole('button', { name: 'Câu chuyện' });
    opener.focus();
    fireEvent.click(opener);
    const panel = screen.getByRole('dialog', { name: 'Câu chuyện' });
    fireEvent.click(await within(panel).findByRole('button', { name: /Đổi bờ ngày chẵn, ngày lẻ/ }));
    expect(within(panel).getByRole('heading', { name: 'Đổi bờ ngày chẵn, ngày lẻ' })).toBeTruthy();
    fireEvent.keyDown(panel, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Câu chuyện' })).toBeNull();
    expect(document.activeElement).toBe(opener);
    const chat = await zoneChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Kể thêm về chuyện này?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await within(chat).findByText(CHAT.answer);
    expect(chatBodies(request)[0].context).toEqual({ zone_id: 'bridge', item_id: 'doi-bo' });
  });

  it('khung tổng quan là 2–3 câu đầu của ZONE_TEXT[...].description theo ngôn ngữ, không có lời chào', async () => {
    mockFetch();
    const { ZONE_TEXT } = await import('../i18n');
    for (const lang of ['vi', 'en', 'zh'] as const) {
      localStorage.setItem('tm-lang', lang);
      for (const id of ['bridge', 'flag', 'monument', 'union'] as const) {
        window.location.hash = `#${id}`;
        const view = render(<App />);
        const overview = await screen.findByRole('region', { name: ZONE_TEXT[id].title[lang] });
        const text = overview.querySelector('p')!.textContent!;
        const description = ZONE_TEXT[id].description[lang];
        expect(description.startsWith(text), `${id}/${lang}`).toBe(true);
        expect(text).toMatch(/[.。]$/);
        const sentences = (text.match(lang === 'zh' ? /。/g : /[.!?](?=\s|$)/g) ?? []).length;
        expect(sentences, `${id}/${lang}: ${text}`).toBeGreaterThanOrEqual(2);
        expect(sentences).toBeLessThanOrEqual(3);
        // nút nghe thuyết minh của khu (đổi thành "tạm dừng" khi thuyết minh tự phát lúc vào khu)
        expect(within(overview).getByRole('button', { name: new RegExp(`^(${tr(lang, 'listenZone')}|${tr(lang, 'pause')})$`) })).toBeTruthy();
        expect(document.querySelector('.zone-immersive')!.textContent).not.toMatch(/Xin chào|Hello!|您好/);
        view.unmount();
      }
    }
  });

  it('không có nút Đặt vé trên trang khu', async () => {
    mockFetch();
    for (const hash of ['#bridge', '#flag', '#monument', '#union']) {
      window.location.hash = hash;
      const view = render(<App />);
      await zoneChat();
      expect(screen.queryByRole('button', { name: /vé/i })).toBeNull();
      expect(screen.queryByRole('link', { name: /vé/i })).toBeNull();
      expect(screen.queryByText(/Đặt vé|Vé và tài khoản/)).toBeNull();
      view.unmount();
    }
  });

  it('nút tài khoản nằm trong hàng nút góc phải, mở popover có Đăng xuất, chỉ có một nút trên trang', async () => {
    mockFetch();
    const access: Access = { account: { id: 'v1', email: 'khach@example.com', role: 'visitor', display_name: 'Khách tham quan' }, allowed: true, can_enter: true,
      available_today: 1, reason: 'active_visit', server_now: 1000, active: { id: 'visit1', ticket_id: 't1', started_at: 1000, expires_at: 1300, duration_seconds: 300 } };
    const account = (variant: AccountVariant) => <MuseumAccount access={access} variant={variant} onReplayIntro={() => {}} />;
    window.location.hash = '#bridge';
    const view = render(<App account={account} />);
    const tools = await screen.findByRole('group', { name: tr('vi', 'tools') });
    const trigger = within(tools).getByRole('button', { name: 'Tài khoản: Khách tham quan' });
    expect(trigger.textContent).toBe('KKhách tham quan');
    expect(screen.getAllByRole('button', { name: /Tài khoản|khach@example\.com|Khách tham quan/ })).toHaveLength(1);
    expect(document.querySelector('.museum-account, .compact-meter, .visit-meter')).toBeNull();
    fireEvent.click(trigger);
    const pop = screen.getByRole('region', { name: 'Tài khoản' });
    expect(within(pop).getByText('khach@example.com')).toBeTruthy();
    expect(within(pop).getByRole('link', { name: /Thông tin cá nhân/ }).getAttribute('href')).toBe('/profile');
    expect(within(pop).getByRole('link', { name: /Vé & lượt còn lại/ }).getAttribute('href')).toBe('/tickets');
    expect(within(pop).getByRole('button', { name: /Xem lại lời chào & video/ })).toBeTruthy();
    expect(within(pop).queryByRole('link', { name: /Bảng quản trị/ })).toBeNull();
    expect(within(pop).getByRole('button', { name: 'Đăng xuất' })).toBeTruthy();
    fireEvent.keyDown(within(pop).getByRole('button', { name: 'Đăng xuất' }), { key: 'Escape' });
    expect(screen.queryByRole('region', { name: 'Tài khoản' })).toBeNull();
    expect(document.activeElement).toBe(trigger);
    view.unmount();
    // Nhà trưng bày (gian chính và bên trong chủ đề) dùng cùng viên thuốc trong hàng nút, không còn nút nổi
    for (const hash of ['#museum', '#museum/topic-2']) {
      window.location.hash = hash;
      const museum = render(<App account={account} />);
      await zoneChat();
      expect(document.querySelectorAll('.zi-account')).toHaveLength(1);
      expect(document.querySelector('.museum-account')).toBeNull();
      expect(screen.getAllByRole('button', { name: /Tài khoản|khach@example\.com|Khách tham quan/ })).toHaveLength(1);
      museum.unmount();
    }
  });

  it('bản đồ 5 khu dùng cùng viên thuốc tài khoản như 4 khu, kèm thời gian còn lại và đồng hồ trong popover', async () => {
    mockFetch();
    const access: Access = { account: { id: 'v1', email: 'khach@example.com', role: 'visitor', display_name: 'Khách tham quan' }, allowed: true, can_enter: true,
      available_today: 1, reason: 'active_visit', server_now: 1000, active: { id: 'visit1', ticket_id: 't1', started_at: 1000, expires_at: 1300, duration_seconds: 300 } };
    const account = (variant: AccountVariant) => <MuseumAccount access={access} variant={variant} onReplayIntro={() => {}} />;
    window.location.hash = '';
    const view = render(<App account={account} />);
    const header = (await screen.findByRole('heading', { level: 1, name: tr('vi', 'homeTitle') })).closest('header')!;
    const trigger = within(header).getByRole('button', { name: 'Tài khoản: Khách tham quan' });
    expect(trigger.closest('.zi-account')).toBeTruthy();
    expect(trigger.textContent).toBe('KKhách tham quanCòn 5:00');
    expect(document.querySelector('.museum-account, .compact-meter')).toBeNull();
    expect(screen.getAllByRole('button', { name: /Tài khoản|khach@example\.com|Khách tham quan/ })).toHaveLength(1);
    fireEvent.click(trigger);
    const pop = screen.getByRole('region', { name: 'Tài khoản' });
    expect(within(pop).getByLabelText('Thời gian còn lại').textContent).toBe('5:00');
    expect(within(pop).getByRole('progressbar', { name: 'Phần trăm thời gian còn lại' })).toBeTruthy();
    expect(within(pop).getByRole('link', { name: /Vé & lượt còn lại/ }).getAttribute('href')).toBe('/tickets');
    expect(within(pop).getByRole('button', { name: 'Đăng xuất' })).toBeTruthy();
    view.unmount();
    // theo ngôn ngữ đang chọn
    localStorage.setItem('tm-lang', 'en');
    render(<App account={account} />);
    const en = await screen.findByRole('button', { name: 'Account: Khách tham quan' });
    expect(en.textContent).toContain('5:00 left');
    fireEvent.click(en);
    expect(within(screen.getByRole('region', { name: 'Account' })).getByText('Current visit')).toBeTruthy();
  });
});
