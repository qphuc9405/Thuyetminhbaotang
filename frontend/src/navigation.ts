export function safeNext(value: string | null, fallback = '/tickets') {
  if (!value || !value.startsWith('/') || value.startsWith('//') || value.includes('\\')) return fallback;
  const url = new URL(value, window.location.origin);
  if (url.origin !== window.location.origin || !['/', '/tickets', '/admin', '/profile', '/pay'].includes(url.pathname)) return fallback;
  return url.pathname + url.search + url.hash;
}
export function go(path: string, replace = false) {
  if (replace) window.location.replace(path); else window.location.assign(path);
}
