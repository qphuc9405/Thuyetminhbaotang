/* Service worker đơn giản (P2.5) cho bản build production.
 * - Trang (navigate): lấy mạng trước, mất mạng thì dùng bản shell đã cache.
 * - /assets/* (tên có hash), ảnh tĩnh, /icons/*, /audio/*: cache-first.
 * - KHÔNG cache /mg/api/* (và /api/*): chat, vé, tài khoản luôn đi thẳng tới backend.
 */
const VERSION = 'tm-v1';
const SHELL_CACHE = `${VERSION}-shell`;
const STATIC_CACHE = `${VERSION}-static`;
const SHELL = ['/', '/index.html', '/manifest.webmanifest', '/icons/icon-192.png', '/icons/icon-512.png'];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(SHELL_CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(key => !key.startsWith(VERSION)).map(key => caches.delete(key))))
    .then(() => self.clients.claim()));
});

/** 'network' = không can thiệp; 'page' = mạng trước; 'static' = cache-first. */
function strategy(request) {
  if (request.method !== 'GET') return 'network';
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return 'network';
  if (url.pathname.startsWith('/mg/') || url.pathname.startsWith('/api/')) return 'network';
  if (request.mode === 'navigate') return 'page';
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/audio/') || url.pathname.startsWith('/icons/')
      || /\.(png|jpe?g|webp|svg|gif|mp3|woff2?)$/i.test(url.pathname)) return 'static';
  return 'network';
}

async function cacheFirst(request) {
  const url = new URL(request.url);
  const key = url.origin + url.pathname; // thẻ audio gửi Range: cache theo URL, lưu bản đầy đủ
  const cache = await caches.open(STATIC_CACHE);
  const hit = await cache.match(key);
  if (hit) return hit;
  const response = await fetch(request.headers.has('range') ? key : request);
  if (response.ok && response.status === 200) cache.put(key, response.clone());
  return response;
}

async function networkFirstPage(request) {
  try {
    const response = await fetch(request);
    if (response.ok) (await caches.open(SHELL_CACHE)).put('/index.html', response.clone());
    return response;
  } catch (error) {
    return (await caches.match('/index.html')) || (await caches.match('/')) || Response.error();
  }
}

self.addEventListener('fetch', event => {
  const kind = strategy(event.request);
  if (kind === 'static') event.respondWith(cacheFirst(event.request));
  else if (kind === 'page') event.respondWith(networkFirstPage(event.request));
});
