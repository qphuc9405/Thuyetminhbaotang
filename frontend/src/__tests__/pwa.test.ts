import { describe, expect, it, vi } from 'vitest';
// Đọc file qua ?raw / ?inline của Vite (không cần @types/node).
import swSource from '../../public/sw.js?raw';
import manifestSource from '../../public/manifest.webmanifest?raw';
import indexHtml from '../../index.html?raw';
import mainSource from '../main.tsx?raw';
import icon192 from '../../public/icons/icon-192.png?inline';
import icon512 from '../../public/icons/icon-512.png?inline';
import iconMaskable from '../../public/icons/icon-maskable-512.png?inline';

// import thành công = file icon tồn tại (kích thước pixel kiểm ở bước kiểm tra cuối bằng `file`)
const ICONS: Record<string, string> = { '/icons/icon-192.png': icon192, '/icons/icon-512.png': icon512, '/icons/icon-maskable-512.png': iconMaskable };

/** Nạp public/sw.js trong sandbox với self/caches/fetch giả, trả về listener và các mock. */
function loadWorker() {
  const listeners: Record<string, (e: any) => void> = {};
  const store = new Map<string, Response>();
  const cache = { match: vi.fn(async (k: string) => store.get(k)), put: vi.fn(async (k: string, r: Response) => { store.set(k, r); }), addAll: vi.fn(async () => {}) };
  const caches = { open: vi.fn(async () => cache), keys: vi.fn(async () => []), delete: vi.fn(), match: vi.fn(async (k: string) => store.get(k)) };
  const fetchMock = vi.fn(async () => new Response('net', { status: 200 }));
  const self = { addEventListener: (type: string, fn: (e: any) => void) => { listeners[type] = fn; }, location: { origin: 'http://app.test' },
    skipWaiting: vi.fn(), clients: { claim: vi.fn() } };
  new Function('self', 'caches', 'fetch', swSource)(self, caches, fetchMock);
  const request = (path: string, init: { method?: string; mode?: string; range?: boolean } = {}) => ({
    url: `http://app.test${path}`, method: init.method ?? 'GET', mode: init.mode ?? 'no-cors',
    // jsdom bỏ header "range" (header cấm theo chuẩn Fetch) nên dùng đối tượng giả
    headers: { has: (name: string) => !!init.range && name.toLowerCase() === 'range' },
  });
  const dispatch = (req: ReturnType<typeof request>) => { const respondWith = vi.fn(); listeners.fetch({ request: req, respondWith }); return respondWith; };
  return { listeners, dispatch, request, cache, fetchMock };
}

describe('PWA (P2.5)', () => {
  it('manifest hợp lệ, icon có thật, index.html liên kết manifest', () => {
    const manifest = JSON.parse(manifestSource);
    expect(manifest).toMatchObject({ lang: 'vi', start_url: '/', display: 'standalone' });
    for (const icon of manifest.icons) {
      expect(ICONS[icon.src], icon.src).toBeTruthy();
      expect(icon.type).toBe('image/png');
    }
    expect(indexHtml).toContain('rel="manifest" href="/manifest.webmanifest"');
  });

  it('service worker: không can thiệp /mg/api/*, cache-first cho assets/ảnh/audio, mạng trước cho trang', async () => {
    const { dispatch, request, cache, fetchMock } = loadWorker();
    for (const path of ['/mg/api/chat', '/mg/api/tickets/abc/qr', '/mg/api/images/IMG1/file', '/api/account/me']) {
      expect(dispatch(request(path)), path).not.toHaveBeenCalled();
    }
    expect(dispatch(request('/mg/api/chat', { method: 'POST' }))).not.toHaveBeenCalled();
    const pending: Promise<unknown>[] = [];
    for (const path of ['/assets/index-abc.js', '/bridge-3d.png', '/audio/home-introduction.mp3', '/icons/icon-192.png']) {
      const respondWith = dispatch(request(path));
      expect(respondWith, path).toHaveBeenCalledTimes(1);
      pending.push(respondWith.mock.calls[0][0]);
    }
    const page = dispatch(request('/', { mode: 'navigate' }));
    expect(page).toHaveBeenCalledTimes(1);
    pending.push(page.mock.calls[0][0]);
    await Promise.all(pending);
    // audio gửi Range: cache bản đầy đủ theo URL, lần sau lấy từ cache
    fetchMock.mockClear();
    const first = dispatch(request('/audio/x.mp3', { range: true }));
    await first.mock.calls[0][0];
    expect(fetchMock).toHaveBeenCalledWith('http://app.test/audio/x.mp3');
    expect(cache.put).toHaveBeenCalledWith('http://app.test/audio/x.mp3', expect.anything());
    fetchMock.mockClear();
    await dispatch(request('/audio/x.mp3', { range: true })).mock.calls[0][0];
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('chỉ đăng ký service worker ở bản build production', () => {
    expect(mainSource).toMatch(/if \(import\.meta\.env\.PROD && 'serviceWorker' in navigator\)/);
  });
});
