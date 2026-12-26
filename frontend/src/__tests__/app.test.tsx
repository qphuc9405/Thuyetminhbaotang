import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import App, { guessLang } from '../App';
import NarrationBar from '../Narration';
import AdminPanel from '../AdminPanel';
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
        ...topic(1, 'Chia cắt', '分隔', [titem('hiep-dinh', 'Văn bản Hiệp định', 'Agreement text', '协定文本'),
          titem('thong-hanh', 'Giấy thông hành', 'Passes', '通行证', { needs_source: true, images: [], needs_note: { vi: 'Chưa có ảnh giấy thông hành.', en: 'No photo.', zh: '无照片。' } })]),
        overview: {
          intro: { vi: 'Giới thiệu về giới tuyến.' }, story_title: { vi: 'Một câu chuyện từ bản đồ' }, story: { vi: 'Câu chuyện qua giới tuyến.' },
          narration: { vi: 'Mời bạn xem bản đồ.' }, item_ids: ['thong-hanh'], images: [img('IMG035')], citations: [cite],
        },
      },
      topic(2, 'Lũy thép', '钢铁堡垒', [titem('dia-dao', 'Dụng cụ đào địa đạo', 'Tunnel tools', '挖地道工具'), titem('choi-loa', 'Cuộc chiến chọi loa', 'Loudspeaker contest', '斗喇叭')]),
      topic(3, 'Khát vọng thống nhất', '统一的渴望', [titem('choi-co', 'Chọi cờ', 'Flag contest', '斗旗')]),
      topic(4, 'Giải phóng – Hồi sinh', '解放与新生', [titem('sum-hop', 'Đôi bờ sum họp', 'Reunited', '团圆', { images: [], links: [{ source_id: 'WEB019', title: 'Bài', publisher: 'Báo Nhân Dân', url: 'https://example.org/a', access_status: 'read_full_article' }] })]),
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
    if (url.endsWith('/api/zones/monument') || url.endsWith('/api/zones/union') || url.endsWith('/api/zones/donbienphong')) return json(PLACE);
    if (/\/api\/chat(\/stream)?$/.test(url)) return json(CHAT);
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
/** Nhãn nút nổi: bản đồ là "Hỏi trợ lý", trong khu vực gọi đúng nhân vật đang đứng ở khu đó. */
const LAUNCHER = /^Hỏi (trợ lý|chú bộ đội|cô bộ đội|người thuyết minh)$/;
async function openChat(name: string | RegExp = LAUNCHER, dialog = 'Trợ lý AI') {
  fireEvent.click(await screen.findByRole('button', { name }));
  return screen.getByRole('dialog', { name: dialog });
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
  expect(within(directory).getAllByRole('button')).toHaveLength(7);
  fireEvent.click(within(directory).getByRole('button', { name: /Cầu Lịch sử Hiền Lương/ }));
  const preview = screen.getByRole('dialog', { name: 'Cầu Lịch sử Hiền Lương' });
  expect(within(preview).getByRole('button', { name: 'Khám phá Cầu Lịch sử Hiền Lương' })).toBeTruthy();
  expect(window.location.hash).toBe('');
});

it('mục Địa điểm và chi tiết từng điểm đều có địa chỉ, nút mở và bản đồ nhúng Google Maps', () => {
  mockFetch();
  render(<App />);
  fireEvent.click(screen.getByRole('button', { name: 'Địa điểm' }));
  const directory = screen.getByRole('dialog', { name: 'Chọn địa điểm tham quan' });
  expect(within(directory).getByText(/Quốc lộ 1A, đôi bờ sông Bến Hải/)).toBeTruthy();
  expect(within(directory).getByRole('link', { name: 'Mở trên Google Maps' }).getAttribute('href')).toBe('https://maps.app.goo.gl/1YeKp6mfEVfQsDbz5');
  expect(within(directory).getByRole('link', { name: 'Chỉ đường' }).getAttribute('href')).toContain('google.com/maps/dir');
  expect(directory.querySelector('iframe')?.getAttribute('src')).toContain('17.0040463');

  fireEvent.click(within(directory).getByRole('button', { name: /Cầu Lịch sử Hiền Lương/ }));
  const preview = screen.getByRole('dialog', { name: 'Cầu Lịch sử Hiền Lương' });
  expect(within(preview).getByText(/Quốc lộ 1A, bắc qua sông Bến Hải/)).toBeTruthy();
  expect(within(preview).getByRole('link', { name: 'Mở trên Google Maps' }).getAttribute('href')).toBe('https://maps.app.goo.gl/E6j8EGNfM1o2KvpZ6');
  expect(preview.querySelector('iframe')?.getAttribute('src')).toContain('17.0044375');
});

it('gửi ID hiện vật và bỏ phản hồi cũ khi khách đổi hiện vật', async () => {
  const request = mockFetch();
  const defaultFetch = request.getMockImplementation()!;
  let pending: ((response: Response) => void) | undefined;
  request.mockImplementation((input, init) => {
    if (/\/api\/chat(\/stream)?$/.test(String(input))) return new Promise(resolve => { pending = resolve; });
    return defaultFetch(input, init);
  });
  window.location.hash = '#museum/topic-1';
  render(<App />);
  await screen.findByRole('navigation', { name: 'Nội dung trong chủ đề' });
  const chat = await openChat();
  const box = within(chat).getByRole('textbox', { name: /Câu hỏi tra cứu/ });
  fireEvent.change(box, { target: { value: 'Hiện vật này có ý nghĩa gì?' } });
  fireEvent.submit(box.closest('form')!);
  const requestOptions = request.mock.calls.find(([url]) => /\/api\/chat(\/stream)?$/.test(String(url)))?.[1];
  expect(JSON.parse(String(requestOptions?.body)).context).toEqual({
    zone_id: 'museum', topic_id: 'topic-1', item_id: HALL.topics.topics[0].items[0].id,
  });
  fireEvent.keyDown(chat, { key: 'Escape' });
  const list = screen.getByRole('navigation', { name: 'Nội dung trong chủ đề' });
  fireEvent.click(within(list).getByRole('button', { name: /Giấy thông hành/ }));
  expect(requestOptions?.signal?.aborted).toBe(true);
  await act(async () => { pending?.(new Response(JSON.stringify(CHAT))); });
  expect(screen.queryByText(CHAT.answer)).toBeNull();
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
    for (const k of KEYS) expect(tr('vi', k).length, k).toBeGreaterThan(0);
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

/** 4 ô gian ở bước Tổng quan của Nhà trưng bày. */
const roomTiles = async (name = 'Bên trong nhà trưng bày') => within(await screen.findByRole('navigation', { name })).getAllByRole('button');

describe('Nhà trưng bày: Tổng quan và 4 gian', () => {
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
  });

  it('bước Tổng quan có 4 ô gian; bấm ô → vào gian; Esc về Tổng quan thì tắt tiếng; về bản đồ cũng tắt tiếng', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    const pins = await roomTiles();
    expect(pins).toHaveLength(4);
    expect(screen.getByRole('navigation', { name: 'Hành trình tham quan' })).toBeTruthy();
    expect(screen.getByRole('img', { name: /Nữ chiến sĩ hướng dẫn/ })).toBeTruthy();
    fireEvent.click(pins[0]);
    const panel = await screen.findByRole('complementary', { name: 'Văn bản Hiệp định' }, { timeout: 3000 });
    expect(window.location.hash).toBe('#museum/topic-1');
    expect(within(panel).getByText('Văn bản Hiệp định – đoạn một.')).toBeTruthy();
    expect(within(panel).queryByText('Đoạn ba.')).toBeNull();
    fireEvent.click(within(panel).getByRole('button', { name: /Đọc tiếp/ }));
    expect(within(panel).getByText('Đoạn ba.')).toBeTruthy();
    // hàng hiện vật: chưa có ảnh thật thì ghi rõ, không lấy ảnh khác thay vào
    const list = screen.getByRole('navigation', { name: 'Nội dung trong chủ đề' });
    const pass = within(list).getByRole('button', { name: /Giấy thông hành/ });
    expect(within(pass).getByText('Mục này chưa có ảnh')).toBeTruthy();
    expect(pass.querySelector('img')).toBeNull();
    fireEvent.click(pass);
    const p2 = await screen.findByRole('complementary', { name: 'Giấy thông hành' });
    expect(within(p2).getByText(/Chưa có ảnh giấy thông hành/)).toBeTruthy();
    expect(within(p2).getByText(/Cần bổ sung nguồn/)).toBeTruthy();
    expect(pass.getAttribute('aria-current')).toBe('true');
    expect(window.location.hash).toBe('#museum/topic-1/thong-hanh');
    expect(screen.getByRole('img', { name: /Nữ chiến sĩ hướng dẫn/ })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Hỏi cô bộ đội' })).toBeTruthy();
    speech.cancel.mockClear();
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(speech.cancel).toHaveBeenCalled();
    expect(await roomTiles()).toHaveLength(4);
    speech.cancel.mockClear();
    fireEvent.click(screen.getByRole('button', { name: /Quay lại bản đồ/ }));
    expect(speech.cancel).toHaveBeenCalled();
    expect(getAudio().status).toBe('idle');
  });

  it('tab Hiện vật mở đúng gian và hiện vật; thanh bước chuyển gian; #museum/gioi-thieu vẫn mở được', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    fireEvent.click(await screen.findByRole('tab', { name: 'Nội dung (6)' }));
    fireEvent.click(screen.getByRole('button', { name: /Cuộc chiến chọi loa/ }));
    expect(await screen.findByRole('complementary', { name: 'Cuộc chiến chọi loa' }, { timeout: 3000 })).toBeTruthy();
    expect(window.location.hash).toBe('#museum/topic-2/choi-loa');
    const strip = screen.getByRole('navigation', { name: 'Hành trình tham quan' });
    expect(within(strip).getByRole('button', { name: /Lũy thép/ }).getAttribute('aria-current')).toBe('true');
    fireEvent.click(within(strip).getByRole('button', { name: /Giải phóng – Hồi sinh/ }));
    const p4 = await screen.findByRole('complementary', { name: 'Đôi bờ sum họp' });
    expect(within(p4).getByRole('link', { name: /Xem ảnh tại bài báo nguồn/ }).getAttribute('href')).toBe('https://example.org/a');
    fireEvent.click(within(screen.getByRole('navigation', { name: 'Hành trình tham quan' })).getByRole('button', { name: /Tổng quan/ }));
    expect(await screen.findByRole('complementary', { name: 'Giới thiệu nhà trưng bày' })).toBeTruthy();
    expect(window.location.hash).toBe('#museum');
    await act(async () => { window.history.pushState({}, '', '#museum/gioi-thieu'); window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(screen.getByRole('complementary', { name: 'Giới thiệu nhà trưng bày' })).toBeTruthy();
    expect(screen.getByRole('img', { name: /^Nhà trưng bày Vĩ tuyến 17, bờ Bắc/ })).toBeTruthy();
  });

  it('Back của trình duyệt trong nhà trưng bày: từ chủ đề về phòng, tắt tiếng', async () => {
    mockFetch();
    window.location.hash = '#museum/topic-3';
    render(<App />);
    expect(await screen.findByRole('complementary', { name: 'Chọi cờ' })).toBeTruthy();
    speech.cancel.mockClear();
    await act(async () => { window.history.pushState({}, '', '#museum'); window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(speech.cancel).toHaveBeenCalled();
    expect(await roomTiles()).toHaveLength(4);
  });

  it('đổi sang tiếng Trung: chủ đề, nhãn, ô chat và nút đều đổi theo', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    await roomTiles();
    fireEvent.click(screen.getByRole('button', { name: /Ngôn ngữ/ }));
    fireEvent.click(screen.getByRole('menuitemradio', { name: /中文/ }));
    expect(await roomTiles('展厅内部')).toHaveLength(4);
    expect(screen.getByRole('tab', { name: '内容 (6)' })).toBeTruthy();
    expect(screen.getByRole('button', { name: /返回地图/ })).toBeTruthy();
    expect(localStorage.getItem('tm-lang')).toBe('zh');
    const chat = await openChat(/^问(讲解员|战士讲解员|女战士讲解员)$/, 'AI 助手');
    expect(within(chat).getByPlaceholderText('询问关于十七度线展厅…')).toBeTruthy();
    expect(within(chat).queryByText(/正在询问/)).toBeNull();
  });

  it('chat trả lời có ảnh: hiện ảnh rõ, bấm để xem lớn, Esc để đóng', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    await roomTiles();
    expect(screen.queryByRole('textbox', { name: /Câu hỏi tra cứu/ })).toBeNull(); // không còn ô chat cuối trang
    await openChat();
    const input = screen.getByRole('textbox', { name: /Câu hỏi tra cứu/ });
    expect(screen.queryByText(/Đang hỏi về/)).toBeNull(); // bỏ dòng chú thích ngữ cảnh trong khung chat
    expect(screen.queryByText(/^Hội thoại/)).toBeNull();
    fireEvent.change(input, { target: { value: 'Đấu loa?' } });
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Trợ lý AI' })).getByRole('button', { name: 'Gửi câu hỏi' }));
    expect(await screen.findByText('Câu trả lời có ảnh.')).toBeTruthy();
    const thumbs = screen.getAllByRole('button', { name: /Xem lớn: Ảnh IMG04/ });
    expect(thumbs).toHaveLength(2);
    fireEvent.click(thumbs[1]);
    const dlg = await screen.findByRole('dialog', { name: 'Ảnh IMG042' });
    expect(within(dlg).getByText('2 / 2')).toBeTruthy();
    fireEvent.keyDown(dlg, { key: 'Escape' });
    await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Ảnh IMG042' })).toBeNull());
    fireEvent.click(screen.getByRole('button', { name: 'Xoá hội thoại' }));
    expect(screen.queryByText(CHAT.answer)).toBeNull();
    expect(screen.queryByText(/^Hội thoại/)).toBeNull();
    expect(screen.getByRole('textbox', { name: /Câu hỏi tra cứu/ })).toBe(input);
  });
});

describe('Các khu khác', () => {
  it('khu Cầu có người hướng dẫn, thanh chat và câu chuyện theo ngôn ngữ', async () => {
    mockFetch();
    localStorage.setItem('tm-lang', 'en');
    window.location.hash = '#bridge';
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'The two-coloured bridge' })).toBeTruthy();
    expect(screen.getByRole('img', { name: /Soldier guide at Hien Luong Bridge/ })).toBeTruthy();
    expect(screen.queryByPlaceholderText('Ask about Historic Hien Luong Bridge…')).toBeNull();
    const chat = await openChat(/^Ask the (guide|soldier guide)$/, 'AI assistant');
    expect(within(chat).getByPlaceholderText('Ask about Historic Hien Luong Bridge…')).toBeTruthy();
    expect(within(chat).queryByText(/Asking about/)).toBeNull();
    speech.cancel.mockClear();
    await act(async () => { window.history.pushState({}, '', '/'); window.dispatchEvent(new PopStateEvent('popstate')); });
    expect(speech.cancel).toHaveBeenCalled(); // Back của trình duyệt cũng tắt tiếng
  });
});

describe('Trợ lý nổi (P0.1)', () => {
  it('có nút trợ lý ở cả 6 khu vực; bấm nhân vật hướng dẫn cũng mở chat', async () => {
    mockFetch();
    for (const [hash, label] of [['#bridge', 'Hỏi chú bộ đội'], ['#flag', 'Hỏi cô bộ đội'], ['#museum', 'Hỏi cô bộ đội'], ['#donbienphong', 'Hỏi chú bộ đội'], ['#monument', 'Hỏi người thuyết minh'], ['#union', 'Hỏi người thuyết minh']]) {
      window.location.hash = hash;
      const view = render(<App />);
      expect(await screen.findByRole('button', { name: label })).toBeTruthy();
      view.unmount();
    }
    window.location.hash = '#bridge';
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: /^Hỏi Chú bộ đội hướng dẫn tại Cầu Hiền Lương/ }));
    const chat = screen.getByRole('dialog', { name: 'Trợ lý AI' });
    fireEvent.keyDown(chat, { key: 'Escape' });
    expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
  });

  it('giữ lịch sử khi đổi khu vực, chèn dòng phân cách và đổi session_id', async () => {
    const request = mockFetch();
    window.location.hash = '#bridge';
    render(<App />);
    await screen.findByRole('heading', { name: 'Cây cầu hai màu sơn' });
    let chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Vì sao cầu có hai màu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    await act(async () => { window.location.hash = '#flag'; });
    await screen.findByRole('img', { name: /Kỳ đài Hiền Lương/ });
    chat = await openChat();
    expect(within(chat).getByText('Vì sao cầu có hai màu?')).toBeTruthy();
    expect(within(chat).getByText(/Bạn đã chuyển sang: Kỳ đài Hiền Lương/)).toBeTruthy();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cột cờ cao bao nhiêu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await waitFor(() => expect(within(chat).getAllByText(CHAT.answer)).toHaveLength(2));
    const bodies = request.mock.calls.filter(([url]) => /\/api\/chat(\/stream)?$/.test(String(url))).map(([, o]) => JSON.parse(String(o?.body)));
    expect(bodies[0].context.zone_id).toBe('bridge');
    expect(bodies[1].context.zone_id).toBe('flag');
    expect(bodies[0].session_id).not.toBe(bodies[1].session_id);
    fireEvent.click(within(chat).getByRole('button', { name: 'Xoá hội thoại' }));
    expect(within(chat).queryByText(/Bạn đã chuyển sang/)).toBeNull();
  });

  it('giữ nguyên session_id khi đổi hiện vật trong cùng khu vực để hiểu câu hỏi nối tiếp', async () => {
    const request = mockFetch();
    window.location.hash = '#museum/topic-2/choi-loa';
    render(<App />);
    await screen.findByRole('heading', { name: 'Cuộc chiến chọi loa' });
    let chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Hệ thống loa ở đâu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    fireEvent.click(within(chat).getByRole('button', { name: 'Đóng' }));
    fireEvent.click(screen.getAllByRole('button', { name: /Dụng cụ đào địa đạo/ })[0]);
    await screen.findByRole('heading', { name: 'Dụng cụ đào địa đạo' });
    chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Còn dụng cụ này dùng ở đâu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await waitFor(() => expect(within(chat).getAllByText(CHAT.answer)).toHaveLength(2));
    const bodies = request.mock.calls.filter(([url]) => /\/api\/chat(\/stream)?$/.test(String(url))).map(([, o]) => JSON.parse(String(o?.body)));
    expect(bodies[0].context.zone_id).toBe('museum');
    expect(bodies[1].context.zone_id).toBe('museum');
    expect(bodies[0].context.item_id).toBe('choi-loa');
    expect(bodies[1].context.item_id).toBe('dia-dao');
    expect(bodies[0].session_id).toBe(bodies[1].session_id);
  });

  it('hiện chấm báo khi có câu trả lời mới lúc khung chat đang đóng', async () => {
    const request = mockFetch();
    const defaultFetch = request.getMockImplementation()!;
    let pending: ((response: Response) => void) | undefined;
    request.mockImplementation((input, init) => {
      if (/\/api\/chat(\/stream)?$/.test(String(input))) return new Promise(resolve => { pending = resolve; });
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

  it('stream: hiện bản nháp dần theo từng token rồi thay bằng câu trả lời đã kiểm nguồn', async () => {
    const request = mockFetch();
    const defaultFetch = request.getMockImplementation()!;
    let push: ((chunk: string) => void) | undefined;
    let end: (() => void) | undefined;
    request.mockImplementation((input, init) => {
      if (!String(input).endsWith('/api/chat/stream')) return defaultFetch(input, init);
      const enc = new TextEncoder();
      const body = new ReadableStream<Uint8Array>({ start(c) { push = s => c.enqueue(enc.encode(s)); end = () => c.close(); } });
      return Promise.resolve(new Response(body, { headers: { 'Content-Type': 'text/event-stream' } }));
    });
    const sse = (event: string, data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Cầu dài bao nhiêu?' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    await waitFor(() => expect(push).toBeDefined());
    await act(async () => { push!(sse('status', { text: 'Đang tìm trong kho tư liệu…' })); });
    expect(await within(chat).findByText(/Đang tìm trong kho tư liệu…/)).toBeTruthy();
    // Một sự kiện bị cắt đôi giữa hai gói mạng vẫn phải ghép lại đúng.
    await act(async () => { push!(sse('delta', { text: 'Cầu Hiền ' }).slice(0, 12)); });
    await act(async () => { push!(sse('delta', { text: 'Cầu Hiền ' }).slice(12)); });
    await act(async () => { push!(sse('delta', { text: 'Lương dài' })); });
    expect(await within(chat).findByText('Cầu Hiền Lương dài')).toBeTruthy();
    await act(async () => { push!(sse('reset', { text: 'Bản nháp mới' })); });
    expect(await within(chat).findByText('Bản nháp mới')).toBeTruthy();
    await act(async () => { push!(sse('done', CHAT)); end!(); });
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    expect(within(chat).queryByText('Bản nháp mới')).toBeNull();
  });

  it('trợ lý hỏi lại: hiện các việc để bấm chọn, bấm là gửi câu đầy đủ', async () => {
    const request = mockFetch();
    const defaultFetch = request.getMockImplementation()!;
    const full = 'Phía Nam điều bao nhiêu thợ sơn cầu Hiền Lương?';
    let asked = 0;
    request.mockImplementation((input, init) => /\/api\/chat(\/stream)?$/.test(String(input))
      ? Promise.resolve(new Response(JSON.stringify(asked++ ? CHAT : { ...CHAT, mode: 'clarify', answer: 'Bạn muốn hỏi về việc nào?',
        sources: [], images: [], suggestions: [full] }), { headers: { 'Content-Type': 'application/json' } }))
      : defaultFetch(input, init));
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'tốn bao nhiêu nhân lực' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    const picks = await within(chat).findByRole('group', { name: 'Bạn muốn hỏi về' });
    fireEvent.click(within(picks).getByRole('button', { name: full }));
    expect(await within(chat).findByText(CHAT.answer)).toBeTruthy();
    const bodies = request.mock.calls.filter(([url]) => /\/api\/chat(\/stream)?$/.test(String(url))).map(([, o]) => JSON.parse(String(o?.body)).message);
    expect(bodies[bodies.length - 1]).toBe(full);
  });

  it('máy tính: trên bản đồ chat ngay trong panel Trợ lý thuyết minh, không mở hộp thoại', async () => {
    mockFetch();
    const original = window.matchMedia;
    window.matchMedia = ((q: string) => ({ matches: q === '(min-width: 1024px)', media: q, onchange: null, addListener() {}, removeListener() {},
      addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false })) as any;
    try {
      render(<App />);
      const panel = await screen.findByRole('region', { name: 'Trợ lý thuyết minh' });
      const box = within(panel).getByRole('textbox');
      fireEvent.change(box, { target: { value: 'Xin hỏi về cầu' } });
      fireEvent.submit(box.closest('form')!);
      expect(await within(panel).findByText(CHAT.answer)).toBeTruthy();
      expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
      expect(screen.queryByRole('button', { name: /có câu trả lời mới/ })).toBeNull();
    } finally {
      window.matchMedia = original;
    }
  });

  it('máy tính: trong khu vực chat ngay ở panel người hướng dẫn, đặt con trỏ vào ô hỏi thì dừng thuyết minh', async () => {
    mockFetch({ tts: 'ok' });
    const original = window.matchMedia;
    window.matchMedia = ((q: string) => ({ matches: q === '(min-width: 1024px)', media: q, onchange: null, addListener() {}, removeListener() {},
      addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false })) as any;
    try {
      window.location.hash = '#bridge';
      render(<App />);
      const panel = await screen.findByRole('region', { name: LAUNCHER });
      await speak('narration-test', 'Đoạn thuyết minh đang đọc.', 'vi');
      expect(['playing', 'loading']).toContain(getAudio().status);
      const box = within(panel).getByRole('textbox');
      fireEvent.focus(box);
      expect(getAudio().status).toBe('idle');
      fireEvent.change(box, { target: { value: 'Cầu dài bao nhiêu?' } });
      fireEvent.submit(box.closest('form')!);
      expect(await within(panel).findByText(CHAT.answer)).toBeTruthy();
      expect(screen.queryByRole('dialog')).toBeNull();
    } finally {
      window.matchMedia = original;
      stopAll();
    }
  });

  it('stream: sự kiện error hiện thông báo lỗi', async () => {
    const request = mockFetch();
    const defaultFetch = request.getMockImplementation()!;
    request.mockImplementation((input, init) => String(input).endsWith('/api/chat/stream')
      ? Promise.resolve(new Response('event: delta\ndata: {"text":"Nháp"}\n\nevent: error\ndata: {"error":{"code":"llm_unavailable","message":"x"}}\n\n',
        { headers: { 'Content-Type': 'text/event-stream' } }))
      : defaultFetch(input, init));
    render(<App />);
    const chat = await openChat();
    fireEvent.change(within(chat).getByRole('textbox'), { target: { value: 'Xin hỏi' } });
    fireEvent.submit(within(chat).getByRole('textbox').closest('form')!);
    expect(await within(chat).findByText(tr('vi', 'chatError'))).toBeTruthy();
    expect(within(chat).queryByText('Nháp')).toBeNull();
  });
});

describe('Gợi ý câu hỏi (P0.2)', () => {
  it('chọn tiếng Trung ở #bridge thì thấy nhóm gợi ý bằng tiếng Trung', async () => {
    mockFetch();
    localStorage.setItem('tm-lang', 'zh');
    window.location.hash = '#bridge';
    render(<App />);
    const chat = await openChat(/^问(讲解员|战士讲解员|女战士讲解员)$/, 'AI 助手');
    const group = within(chat).getByRole('group', { name: '推荐问题' });
    expect(within(group).getByRole('button', { name: '贤良桥为什么有两种颜色？' })).toBeTruthy();
  });

  it('sau câu trả lời có 2 câu hỏi tiếp theo, không lặp câu đã hỏi; câu xã giao không gọi backend', async () => {
    const request = mockFetch();
    window.location.hash = '#bridge';
    render(<App />);
    const chat = await openChat();
    fireEvent.click(within(chat).getByRole('button', { name: 'Vì sao cầu Hiền Lương có hai màu?' }));
    const next = await within(chat).findByRole('group', { name: 'Hỏi tiếp' });
    const labels = within(next).getAllByRole('button').map(b => b.textContent);
    expect(labels).toEqual(['Cầu Hiền Lương được xây lần đầu khi nào?', '"Đổi bờ ngày chẵn, ngày lẻ" là gì?']);
    const chatCalls = () => request.mock.calls.filter(([url]) => /\/api\/chat(\/stream)?$/.test(String(url))).length;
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
    const chat = await openChat(/^Ask the (guide|soldier guide)$/, 'AI assistant');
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
        return json({ ...BRIDGE, images: [{ ...img('IMG004'), title: 'Ảnh bờ sông', time_period: 'Chưa xác định' }, { ...img('IMG038'), title: 'Ảnh cầu 1952', time_period: 'Chưa xác định' }],
          stories: BRIDGE.stories.map(s => ({ ...s, image_ids: ['IMG004', 'IMG038'], citations: [cite, { ...cite, printed_page: 189 }, article] })) });
      }
      if (/\/api\/chat(\/stream)?$/.test(url)) {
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
    await screen.findByRole('heading', { name: 'Cây cầu hai màu sơn' });
    expect(screen.getByText('Sách “Đôi bờ giới tuyến” tr.188, 189')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Xem lớn' }));
    const chat = await openChat();
    fireEvent.click(within(chat).getAllByRole('button', { name: /Vì sao cầu/ })[0]);
    // P2.2: chế độ dự phòng hiện câu thân thiện thay cho thông báo kỹ thuật của backend
    await within(chat).findByText('Trợ lý đang bận, dưới đây là các đoạn tư liệu liên quan.');
    expect(within(chat).getByText('Đoạn tư liệu.')).toBeTruthy();
    expect(within(chat).getByText('¹ Về lịch sử cầu Hiền Lương')).toBeTruthy();
    fireEvent.click(within(chat).getByRole('button', { name: /Xem lớn: Ảnh cầu/ }));
    const text = document.body.textContent ?? '';
    for (const code of ['SRC0', 'dòng ', 'Chưa xác định', '[S1]', 'IMG041', 'IMG004', 'IMG038']) expect(text, code).not.toContain(code);
  });

  it('?debug=1 hiện lại mã gốc cho nhóm phát triển', async () => {
    withCodes();
    window.history.replaceState({}, '', '/?debug=1#bridge');
    try {
      render(<App />);
      await screen.findByRole('heading', { name: 'Cây cầu hai màu sơn' });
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
  it('menu "⋯" chứa âm thanh, toàn màn hình, chia sẻ, sao chép; Esc đóng và trả focus', async () => {
    mockFetch();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    window.location.hash = '#bridge';
    render(<App />);
    await screen.findByRole('heading', { name: 'Cây cầu hai màu sơn' });
    const more = screen.getByRole('button', { name: 'Công cụ khác' });
    expect(screen.getByRole('button', { name: 'Ngôn ngữ: Tiếng Việt' }).textContent).toContain('VI');
    fireEvent.click(more);
    const menu = screen.getByRole('menu', { name: 'Công cụ khác' });
    // desktop CSS ẩn 5 mục data-dup vì đã có trên thanh công cụ
    expect([...menu.querySelectorAll('button')].map(b => b.textContent)).toEqual(['Tự đọc câu trả lời', 'Tắt âm thanh', 'Toàn màn hình', 'Chia sẻ', 'Sao chép liên kết']);
    expect(document.activeElement?.textContent).toBe('Tự đọc câu trả lời');
    fireEvent.keyDown(document.activeElement!, { key: 'ArrowDown' });
    expect(document.activeElement?.textContent).toBe('Tắt âm thanh');
    fireEvent.keyDown(document.activeElement!, { key: 'Escape' });
    expect(screen.queryByRole('menu', { name: 'Công cụ khác' })).toBeNull();
    expect(document.activeElement).toBe(more);
    fireEvent.click(more);
    fireEvent.click(within(screen.getByRole('menu', { name: 'Công cụ khác' })).getByRole('menuitem', { name: 'Sao chép liên kết' }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith(location.href));
    expect(screen.queryByRole('menu', { name: 'Công cụ khác' })).toBeNull();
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
    expect(cards.map(c => c.querySelector('.home-place-no')?.textContent)).toEqual(['1', '2', '3', '4', '5', '6']);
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
    expect(within(chat).queryByRole('switch')).toBeNull(); // nút tự đọc đã lên thanh công cụ trên cùng
    const sw = within(screen.getByRole('group', { name: 'Công cụ tham quan' })).getByRole('button', { name: 'Tự đọc câu trả lời' });
    fireEvent.click(sw);
    expect(sw.getAttribute('aria-pressed')).toBe('true');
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
  it('trỏ vào dòng lộ trình thì ghim cùng khu trên bản đồ sáng lên, và ngược lại', async () => {
    mockFetch(); window.location.hash = '';
    const { container } = render(<App />);
    const row = await screen.findByRole('button', { name: /^Khám phá Cầu Lịch sử Hiền Lương/ });
    const pin = container.querySelector<HTMLElement>('.home-map-pin[data-zone="bridge"]')!;
    fireEvent.mouseEnter(row);
    expect(pin.classList.contains('is-linked')).toBe(true);
    fireEvent.mouseLeave(row);
    expect(pin.classList.contains('is-linked')).toBe(false);
    fireEvent.focus(pin);
    expect(row.hasAttribute('data-linked')).toBe(true);
    fireEvent.blur(pin);
    expect(row.hasAttribute('data-linked')).toBe(false);
  });

  it('thẻ "Điểm tiếp theo" theo lộ trình museum → flag → bridge → donbienphong → union → monument và không hiện nhãn "Đã xem" hay bộ đếm tiến độ', async () => {
    mockFetch();
    window.location.hash = '#museum';
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: /Điểm tiếp theo: Kỳ đài Hiền Lương/ }));
    await waitFor(() => expect(window.location.hash).toBe('#flag'));
    fireEvent.click(await screen.findByRole('button', { name: /Điểm tiếp theo: Cầu Lịch sử Hiền Lương/ }));
    await waitFor(() => expect(window.location.hash).toBe('#bridge'));
    fireEvent.click(await screen.findByRole('button', { name: /Điểm tiếp theo: Đồn Công an Hiền Lương/ }));
    await waitFor(() => expect(window.location.hash).toBe('#donbienphong'));
    fireEvent.click(await screen.findByRole('button', { name: /Điểm tiếp theo: Nhà Liên hợp/ }));
    await waitFor(() => expect(window.location.hash).toBe('#union'));
    fireEvent.click(screen.getByRole('button', { name: /Quay lại bản đồ/ }));
    const routeList = await screen.findByRole('list', { name: 'Chọn địa điểm tham quan' });
    expect(within(routeList).queryByText('Đã xem')).toBeNull();
    expect(document.body.textContent).not.toMatch(/đã tham quan \d+\/5/i);
    fireEvent.click(screen.getByRole('button', { name: 'Địa điểm' }));
    const list = screen.getByRole('dialog', { name: 'Chọn địa điểm tham quan' });
    expect(within(list).getByRole('button', { name: /Kỳ đài Hiền Lương/ }).textContent).not.toContain('✓');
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
  it('mở từ QR (?from=qr) thì nhảy tới hiện vật, tự mở trợ lý với gợi ý của chủ đề, không tự phát; bấm "Nghe thuyết minh" mới phát', async () => {
    const request = mockFetch({ tts: 'ok' });
    window.history.replaceState({}, '', '/?from=qr#museum/topic-1/hiep-dinh');
    try {
      render(<App />);
      const chat = await screen.findByRole('dialog', { name: 'Trợ lý AI' });
      expect(await within(chat).findByRole('button', { name: 'Hiệp định Giơ-ne-vơ được ký khi nào?' })).toBeTruthy();
      expect(window.location.search).toBe('');
      expect(window.location.hash).toBe('#museum/topic-1/hiep-dinh');
      const narrationCalls = () => request.mock.calls.filter(([url]) => String(url).endsWith('/api/narration/generate')).length;
      expect(narrationCalls()).toBe(0);
      fireEvent.click(within(chat).getByRole('button', { name: 'Nghe thuyết minh' }));
      expect(screen.queryByRole('dialog', { name: 'Trợ lý AI' })).toBeNull();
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

  it('AdminPanel liệt kê QR cho 6 khu vực và mọi hiện vật, có nút tải PNG và in', async () => {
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
    window.history.replaceState({}, '', '/admin');
    render(<AdminPanel />);
    const details = screen.getByText('In mã QR điểm tham quan').closest('details')!;
    details.open = true;
    fireEvent(details, new Event('toggle'));
    const grid = await screen.findByRole('list', { name: 'Mã QR điểm tham quan' });
    await waitFor(() => expect(within(grid).getAllByRole('img')).toHaveLength(6 + 6));
    const loa = within(grid).getByRole('img', { name: 'Mã QR: Cuộc chiến chọi loa' }).getAttribute('src')!;
    expect(decodeURIComponent(loa)).toContain('/mg/api/qr/place?path=#museum/topic-2/choi-loa');
    expect(decodeURIComponent(loa)).toContain(`origin=${window.location.origin}/`);
    expect(decodeURIComponent(loa)).not.toContain('/admin');
    window.history.replaceState({}, '', '/');
    expect(within(grid).getByRole('img', { name: 'Mã QR: Cầu Lịch sử Hiền Lương' }).getAttribute('src')).toContain(encodeURIComponent('#bridge'));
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
      if (/\/api\/chat(\/stream)?$/.test(String(input))) {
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
    const bodies = request.mock.calls.filter(([url]) => /\/api\/chat(\/stream)?$/.test(String(url))).map(([, o]) => JSON.parse(String(o?.body)).message);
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
    const chat = await openChat();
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
    expect(within(list).getByText(/Cầu Lịch sử Hiền Lương · EN · abstain/)).toBeTruthy();
  });
});
