import { describe, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import API from './fixtures/narration-api-data.json';
import { StoryZoneView, PlaceView, type ImmersiveProps } from '../Zones';
import MuseumTopics from '../Museum';
import { AutoPlayContext } from '../Narration';
import { StoriesModal } from '../common';
import { stopAll } from '../audio';
import { narrators } from '../guides';
import { LangContext, tr, type Lang } from '../i18n';
import { ZONE_INTRO } from '../zoneIntros';
import type { ZoneId } from '../data';
import {
  buildNarrationManifest, cleanForNarration, roomGreetingText, type NarrationApiData, type NarrationManifestItem,
} from '../narrationTexts';

const data = API as unknown as NarrationApiData;
const manifest = buildNarrationManifest(data);
const sig = (x: { text: string; language: string; voice_id?: string }) => `${x.language}|${x.voice_id ?? ''}|${x.text}`;
const inManifest = new Set(manifest.items.map(sig));

type Posted = { text: string; language: Lang; voice_id?: string };
/** Giả lập API khu + TTS; trả danh sách body đã POST tới /api/narration/generate. */
function mockFetch() {
  const posted: Posted[] = [];
  let n = 0;
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: any, init?: any) => {
    const url = String(input);
    const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { 'Content-Type': 'application/json' } });
    const zone = url.match(/\/api\/zones\/(\w+)$/)?.[1];
    if (zone) return json((API.zones as Record<string, unknown>)[zone]);
    if (url.endsWith('/api/anecdotes')) return json(API.anecdotes);
    if (url.endsWith('/api/narration/generate')) {
      posted.push(JSON.parse(String(init?.body)));
      return json({ audio_url: `/api/narration/${String(++n).padStart(40, 'a')}`, provider: 'edge' });
    }
    return json({ items: [] });
  });
  return posted;
}

const immersive: ImmersiveProps = {
  tools: () => null,
  chat: { talks: [], busy: false, query: '', setQuery: () => {}, onSend: () => {}, onClear: () => {}, scope: '', placeholder: '' },
};
const wrap = (lang: Lang, node: ReactNode) => <LangContext.Provider value={lang}>{node}</LangContext.Provider>;
const lastPost = async (posted: Posted[], count: number) => { await waitFor(() => expect(posted.length).toBeGreaterThanOrEqual(count)); return posted[count - 1]; };

describe('cleanForNarration', () => {
  it('bỏ [S#]/[I#], gộp khoảng trắng, cắt 7900 ký tự – đúng như speak() gửi lên', () => {
    expect(cleanForNarration('  Câu một [S1]\n\n câu   hai [I12]. ')).toBe('Câu một câu hai .');
    expect(cleanForNarration('a'.repeat(8000))).toHaveLength(7900);
    expect(cleanForNarration(' \n ')).toBe('');
  });
});

describe('buildNarrationManifest', () => {
  it('liệt kê đủ bài thuyết minh cố định cho vi/en/zh, đúng giọng nhân vật, đã làm sạch và không trùng', () => {
    const keys = manifest.items.map(i => i.key);
    for (const lang of ['vi', 'en', 'zh'] as const) {
      for (const k of ['story-cau-hai-mau', 'story-thu-nam-dong', 'bridge-EV-1952', 'flag-choi-co', 'place-monument', 'place-union',
        'room-greeting', 'room-intro', 'overview-topic-1', 'topic-hiep-dinh', 'topic-thong-hanh']) expect(keys).toContain(`${k}|${lang}`);
    }
    // Tiếng Việt phát tệp âm thanh có sẵn, chỉ en/zh gọi TTS cho bài giới thiệu trang chủ.
    expect(keys).not.toContain('home-intro|vi');
    expect(manifest.items.find(i => i.key === 'home-intro|en')).toEqual({ key: 'home-intro|en', text: cleanForNarration(tr('en', 'homeIntroText')), language: 'en', voice_id: 'male' });

    // Câu chuyện của Cầu trùng nguyên văn với mẩu chuyện trang chủ, cùng giọng nam → chỉ giữ một bản.
    expect(keys).not.toContain('bridge-cau-hai-mau|vi');
    const voices = Object.fromEntries(manifest.items.map(i => [i.key.split('|')[0], i.voice_id]));
    expect(voices).toMatchObject({
      'story-thu-nam-dong': narrators.home.voice, 'flag-choi-co': 'female', 'place-monument': 'male', 'place-union': 'female',
      'room-greeting': narrators.museum.voice, 'topic-hiep-dinh': 'female',
    });
    expect(manifest.items.find(i => i.key === 'story-cau-hai-mau|vi')!.text)
      .toBe('Cây cầu hai màu sơn. Cuối năm 1958 phía Bắc đề nghị sơn cả cầu một màu . Đến tháng 1 năm 1959, mỗi nửa cầu mang một màu riêng.');
    // Thiếu bản dịch thì lùi về tiếng Việt nhưng vẫn gửi ngôn ngữ giao diện (như component).
    expect(manifest.items.find(i => i.key === 'place-union|zh')!.text).toBe('联合委员会会所. Nhà Liên hợp ở bờ Bắc. Năm 2025 nhà được hạ giải để tu bổ.');

    expect(new Set(manifest.items.map(sig)).size).toBe(manifest.items.length);
    for (const i of manifest.items) {
      expect(i.text).toBe(cleanForNarration(i.text));
      expect(i.text).not.toBe('');
      expect(['vi', 'en', 'zh']).toContain(i.language);
    }
  });

  it('bỏ qua khu thiếu dữ liệu và chuỗi rỗng; nhận anecdotes dạng mảng', () => {
    const empty = buildNarrationManifest({ zones: {} }, ['vi']);
    expect(empty.items.map((i: NarrationManifestItem) => i.key)).toEqual(
      ['intro-bridge|vi', 'intro-flag|vi', 'intro-monument|vi', 'intro-union|vi', 'room-greeting|vi']);
    expect(empty.items[empty.items.length - 1].text).toBe(cleanForNarration(roomGreetingText('vi')));
    const arr = buildNarrationManifest({ zones: {}, anecdotes: (API.anecdotes as any).items }, ['vi']);
    expect(arr.items.map(i => i.key)).toContain('story-thu-nam-dong|vi');
  });
});

describe('component gửi đúng văn bản có trong manifest', () => {
  it('Cầu Hiền Lương (en): vào khu phát bài giới thiệu; sự kiện được chọn tự phát và khớp manifest', async () => {
    stopAll();
    const posted = mockFetch();
    render(wrap('en', <StoryZoneView zoneId="bridge" background="/x.png" onBack={() => {}} immersive={immersive} />));
    const intro = await lastPost(posted, 1);
    expect(intro).toEqual({ text: manifest.items.find(i => i.key === 'intro-bridge|en')!.text, language: 'en', voice_id: 'male' });
    expect(inManifest.has(sig(intro))).toBe(true);

    fireEvent.click(screen.getByRole('button', { name: tr('en', 'tabTimeline') }));
    fireEvent.click(await screen.findByRole('button', { name: /Công binh Pháp bắc lại cầu/ }));
    const event = await lastPost(posted, 2);
    expect(event.text).toBe('Công binh Pháp bắc lại cầu. The bridge was 178 m long with 7 steel spans.');
    expect(inManifest.has(sig(event))).toBe(true);
  });

  it('Kỳ đài (zh) và Nhà Liên hợp (zh) dùng giọng nữ, văn bản khớp manifest', async () => {
    stopAll();
    const posted = mockFetch();
    const flag = render(wrap('zh', <StoryZoneView zoneId="flag" background="/x.png" onBack={() => {}} immersive={immersive} />));
    expect(inManifest.has(sig(await lastPost(posted, 1)))).toBe(true);
    flag.unmount();
    render(wrap('zh', <PlaceView zoneId="union" onBack={() => {}} immersive={immersive} />));
    const union = await lastPost(posted, 2);
    expect(union).toEqual({ text: cleanForNarration(ZONE_INTRO.union.zh), language: 'zh', voice_id: 'female' });
    expect(inManifest.has(sig(union))).toBe(true);
  });

  it('Tượng đài (vi) giọng nam', async () => {
    stopAll();
    const posted = mockFetch();
    render(wrap('vi', <PlaceView zoneId="monument" onBack={() => {}} immersive={immersive} />));
    const p = await lastPost(posted, 1);
    expect(p.voice_id).toBe('male');
    expect(inManifest.has(sig(p))).toBe(true);
  });

  it('Nhà trưng bày: lời chào, tượng Bác, hiện vật và câu chuyện chủ đề', async () => {
    stopAll();
    sessionStorage.clear();
    const posted = mockFetch();
    window.location.hash = '#museum';
    const hall = render(wrap('en', <MuseumTopics onBack={() => {}} immersive={immersive} />));
    const greeting = await lastPost(posted, 1);
    expect(greeting).toEqual({ text: cleanForNarration(roomGreetingText('en')), language: 'en', voice_id: 'female' });
    expect(inManifest.has(sig(greeting))).toBe(true);
    hall.unmount();

    window.location.hash = '#museum/gioi-thieu';
    const intro = render(wrap('vi', <MuseumTopics onBack={() => {}} immersive={immersive} />));
    const dialog = await screen.findByRole('dialog', { name: tr('vi', 'tabStories') });
    fireEvent.click(dialog.querySelector('.narration-play')!);
    const introPost = await lastPost(posted, 2);
    expect(introPost.text).toBe(manifest.items.find(i => i.key === 'room-intro|vi')!.text);
    expect(inManifest.has(sig(introPost))).toBe(true);
    intro.unmount();

    window.location.hash = '#museum/topic-1/thong-hanh';
    render(wrap('zh', <MuseumTopics onBack={() => {}} immersive={immersive} />));
    const item = await lastPost(posted, 3);
    expect(item).toEqual({ text: '通行证. Ai qua giới tuyến phải có giấy phép.', language: 'zh', voice_id: 'female' });
    expect(inManifest.has(sig(item))).toBe(true);
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: tr('zh', 'listenTopicStory') })); });
    const overview = await lastPost(posted, 4);
    expect(overview.text).toBe('请听分隔之河的故事。');
    expect(inManifest.has(sig(overview))).toBe(true);
  });

  it('Những mẩu chuyện thú vị (trang chủ) dùng giọng nhân vật trang chủ', async () => {
    stopAll();
    const posted = mockFetch();
    render(wrap('en', <StoriesModal onClose={() => {}} voice={narrators.home.voice} />));
    fireEvent.click(await screen.findByRole('button', { name: /Bưu thiếp năm dòng chữ/ }));
    const p = await lastPost(posted, 1);
    expect(p).toEqual({ text: 'Bưu thiếp năm dòng chữ. Mỗi bưu thiếp chỉ được viết năm dòng.', language: 'en', voice_id: 'male' });
    expect(inManifest.has(sig(p))).toBe(true);
  });

  it('mỗi khu có bài giới thiệu đủ ba thứ tiếng, dài khoảng 1–1,5 phút, có trong manifest với đúng giọng nhân vật', () => {
    const m = buildNarrationManifest(API as unknown as NarrationApiData);
    for (const zone of Object.keys(ZONE_INTRO) as ZoneId[]) {
      for (const lang of ['vi', 'en', 'zh'] as Lang[]) {
        const text = ZONE_INTRO[zone][lang];
        const size = lang === 'zh' ? text.replace(/[^\u3400-\u9fff]/g, '').length : text.split(/\s+/).length;
        if (lang === 'zh') expect(size).toBeGreaterThan(200); else expect(size).toBeGreaterThan(150);
        if (lang === 'vi') expect(size).toBeLessThan(260);
        const key = zone === 'museum' ? `room-greeting|${lang}` : `intro-${zone}|${lang}`;
        expect(m.items.find(i => i.key === key)).toEqual({ key, text: cleanForNarration(text), language: lang, voice_id: narrators[zone].voice });
      }
    }
    expect(roomGreetingText('vi')).toBe(ZONE_INTRO.museum.vi);
  });

  it('khu Cầu: vào khu thì phát bài giới thiệu của khu bằng giọng nam', async () => {
    stopAll();
    const posted = mockFetch();
    render(wrap('vi', <StoryZoneView zoneId="bridge" background="" onBack={() => {}} immersive={immersive} />));
    const p = await lastPost(posted, 1);
    expect(p).toEqual({ text: cleanForNarration(ZONE_INTRO.bridge.vi), language: 'vi', voice_id: 'male' });
  });

  it('Nhà trưng bày: lần vào bị chặn tự phát không làm mất bài giới thiệu ở lần sau', async () => {
    stopAll();
    sessionStorage.clear();
    const posted = mockFetch();
    window.location.hash = '#museum';
    const held = render(wrap('vi', <AutoPlayContext.Provider value={false}><MuseumTopics onBack={() => {}} immersive={immersive} /></AutoPlayContext.Provider>));
    await act(async () => {});
    expect(posted).toHaveLength(0);
    held.unmount();
    render(wrap('vi', <MuseumTopics onBack={() => {}} immersive={immersive} />));
    const greeting = await lastPost(posted, 1);
    expect(greeting.text).toBe(cleanForNarration(roomGreetingText('vi')));
  });
});
