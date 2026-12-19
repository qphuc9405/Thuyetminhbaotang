/**
 * Đổi kí hiệu đơn vị, toán học trong văn bản tiếng Việt thành chữ trước khi đọc (giống
 * museum-guide/backend/app/services/speech_text.py): 32 m → 32 mét, 108 m² → 108 mét vuông,
 * 6-8km → 6 đến 8 ki-lô-mét, 500 W → 500 oát, 19,5% → 19,5 phần trăm, 3,2×4,8 m → 3,2 nhân 4,8 mét.
 * Chỉ đổi kí hiệu đứng ngay sau con số. Chữ hiển thị trên trang không đổi.
 */
const NUM = String.raw`\d+(?:[.,]\d+)*`;
const UNITS: [string, string][] = [
  ['km²', 'ki-lô-mét vuông'], ['km2', 'ki-lô-mét vuông'], ['m²', 'mét vuông'], ['m2', 'mét vuông'],
  ['m³', 'mét khối'], ['m3', 'mét khối'], ['km/h', 'ki-lô-mét một giờ'],
  ['km', 'ki-lô-mét'], ['cm', 'xăng-ti-mét'], ['mm', 'mi-li-mét'], ['m', 'mét'],
  ['kg', 'ki-lô-gam'], ['ha', 'héc-ta'], ['kW', 'ki-lô-oát'], ['W', 'oát'],
  ['°C', 'độ C'], ['°', 'độ'], ['%', 'phần trăm'],
];
const WORD = new Map(UNITS);
const ALT = UNITS.map(([u]) => u.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&')).join('|');
const END = String.raw`(?:(?<=[%°²³])|(?![\p{L}\p{N}]))`;
const RANGE = new RegExp(`(${NUM})\\s*[-–—]\\s*(${NUM})\\s*(${ALT})${END}`, 'gu');
const TIMES = new RegExp(`(${NUM}(?:\\s*(?:${ALT}))?)\\s*[×x]\\s*(?=${NUM})`, 'gu');
const UNIT = new RegExp(`(${NUM})\\s*(${ALT})${END}`, 'gu');
const ABOUT = new RegExp(`[~≈]\\s*(?=${NUM})`, 'gu');

export function spellUnitsVi(text: string): string {
  return text
    .replace(ABOUT, 'khoảng ')
    .replace(RANGE, (_, a, b, u) => `${a} đến ${b} ${u}`)
    .replace(TIMES, (_, a) => `${a} nhân `)
    .replace(UNIT, (m: string, n: string, u: string, at: number, all: string) =>
      `${n} ${WORD.get(u)}${/[\p{L}\p{N}]/u.test(all[at + m.length] ?? '') ? ' ' : ''}`);
}
