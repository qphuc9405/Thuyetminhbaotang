// @ts-ignore dự án không cài @types/node
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { archiveInfo, flagPhotos, heroImage, placePhotos } from '../archiveImages';
import { mgUrl } from '../mg';
import { guideChips, suggestedQuestions } from '../suggestedQuestions';
import { KEYS, LANGS, tr, ZONE_SHORT, ZONE_TEXT } from '../i18n';

// jsdom chạy với css: false nên kiểm tra trực tiếp trên mã nguồn; kiểu thật khi rê chuột được đo bằng trình duyệt riêng.
// Vitest trả về chuỗi rỗng cho mọi file .css (kể cả ?raw) nên đọc thẳng từ đĩa.
const src = 'src/'; // vitest chạy từ thư mục frontend
const css: Record<string, string> = Object.fromEntries((readdirSync(src) as string[]).filter(f => f.endsWith('.css')).map(f => [`../${f}`, readFileSync(src + f, 'utf8') as string]));
const code = import.meta.glob('../*.{ts,tsx}', { query: '?raw', import: 'default', eager: true }) as Record<string, string>;
const strip = (s: string) => s.replace(/\/\*[\s\S]*?\*\//g, '');
const tokens = Object.fromEntries([...strip(css['../design-tokens.css']).matchAll(/(--[\w-]+):\s*([^;]+);/g)].reverse().map(m => [m[1], m[2].trim()]));
/** CSS của hệ thiết kế mới; map.css giữ nguyên giao diện cũ của bản đồ (mục 0.3 của yêu cầu). */
const themed = Object.entries(css).filter(([file]) => !/design-tokens|map\.css|fonts\.css/.test(file)).map(([file, s]) => [file, strip(s)] as const);

type RGB = [number, number, number];
const hex = (name: string): RGB => {
  const m = /^#([0-9a-f]{6})$/i.exec(tokens[name] ?? '');
  if (!m) throw new Error(`${name} không phải màu #rrggbb: ${tokens[name]}`);
  return [0, 2, 4].map(i => parseInt(m[1].slice(i, i + 2), 16)) as RGB;
};
const luminance = (c: RGB) => c.map(v => v / 255).map(v => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
const contrast = (a: string, b: string) => {
  const [hi, lo] = [luminance(hex(a)), luminance(hex(b))].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

describe('Tương phản màu (WCAG AA 4.5:1)', () => {
  it.each([
    ['--ink', '--surface'], ['--ink-muted', '--surface'], ['--ink-muted', '--surface-sunken'], ['--ink-muted', '--surface-raised'], ['--ink-muted', '--pill'], ['--ink-muted', '--pill-hover'],
    ['--on-label-chip', '--label-chip'], ['--ink', '--pill-active'], ['--ink', '--brass-tab'], ['--ink', '--brass-hover'], ['--ink', '--brass-active'],
    ['--on-brass', '--brass-bar'], ['--on-brass', '--brass-input'], ['--on-brass', '--cream'], ['--on-panel', '--panel-row-active'], ['--on-panel', '--panel-row-hover'],
    ['--on-panel', '--panel-chip-active'], ['--on-panel', '--tabs-bg'], ['--on-panel', '--topbar'], ['--on-panel', '--danger-panel'], ['--year', '--panel-row-active'], ['--year', '--panel-row-hover'],
    ['--brass', '--topbar'], ['--brass', '--panel-row-active'], ['--brass', '--send-hover'],
    ['--danger', '--danger-bg'], ['--danger', '--surface'], ['--danger', '--surface-raised'], ['--success', '--success-bg'], ['--warn', '--warn-bg'],
  ])('%s trên %s', (text, background) => {
    expect(contrast(text, background)).toBeGreaterThanOrEqual(4.5);
  });

  it('icon nút phát trên nền kem đạt 3:1', () => expect(contrast('--play-icon', '--cream')).toBeGreaterThanOrEqual(3));
});

describe('Chuỗi hiển thị', () => {
  it('mã nguồn và dữ liệu tĩnh ở dạng Unicode NFC', () => {
    for (const [file, s] of Object.entries(code)) expect(s === s.normalize('NFC'), file).toBe(true);
  });

  it('mỗi khoá i18n có đủ vi/en/zh, không dùng "..." thay cho "…"', () => {
    for (const key of KEYS) for (const { id } of LANGS) {
      const text = tr(id, key);
      expect(text.includes('...'), `${key}.${id}`).toBe(false);
      if (key !== 'translationNote') expect(text, `${key}.${id}`).not.toBe('');
    }
    for (const texts of [...Object.values(ZONE_TEXT).map(z => z.title), ...Object.values(ZONE_SHORT)]) for (const { id } of LANGS) expect(texts[id]).toBeTruthy();
  });

  it('chip gợi ý của mỗi khu gửi câu hỏi đầy đủ, đủ ba ngôn ngữ', () => {
    for (const zone of Object.keys(guideChips) as (keyof typeof guideChips)[]) for (const { id } of LANGS) {
      expect(guideChips[zone][id]).toHaveLength(3);
      for (const chip of guideChips[zone][id]) { expect(chip.label).toBeTruthy(); expect(chip.question?.length, `${zone}.${id}.${chip.label}`).toBeGreaterThan(5); }
      expect(suggestedQuestions[zone][id].length).toBeGreaterThan(0);
    }
  });
});

describe('Hệ CSS', () => {
  it('tên font chỉ khai báo trong design-tokens.css và fonts.css', () => {
    for (const [file, s] of [...Object.entries(css), ...Object.entries(code)]) if (!/design-tokens|fonts\.css/.test(file)) expect(s, file).not.toMatch(/Georgia|\bInter\b|Segoe/);
  });

  it('component chỉ dùng token màu, không chữ dưới 12px, không letter-spacing âm, không còn cơ chế sáng/tối', () => {
    for (const [file, s] of themed) {
      const rules = s.replace(/@media print[\s\S]*$/, '');
      expect(rules.match(/#[0-9a-f]{3,8}\b(?=[^{}]*[;}])|\brgba?\(/gi) ?? [], file).toEqual([]);
      for (const [, size] of s.matchAll(/font(?:-size)?:[^;]*?\b(\d+(?:\.\d+)?)px/g)) expect(Number(size), `${file}: ${size}px`).toBeGreaterThanOrEqual(12);
      expect(s, file).not.toMatch(/letter-spacing:\s*-/);
      expect(s, file).not.toMatch(/outline:\s*none|perspective/);
    }
    for (const s of [...Object.values(css), ...Object.values(code)]) expect(s).not.toMatch(/data-theme|ThemeToggle|tm-theme/);
  });

  it('mọi biến CSS được dùng đều có khai báo', () => {
    const all = [...Object.values(css), ...Object.values(code)].join('\n');
    const declared = new Set([...all.matchAll(/['"]?(--[\w-]+)['"]?\s*[:\]]/g)].map(m => m[1]));
    for (const [file, s] of themed) for (const [, name] of s.matchAll(/var\((--[\w-]+)/g)) expect(declared.has(name), `${file}: ${name}`).toBe(true);
  });

  it('hover chỉ nằm trong media query dành cho chuột, và từng loại nút đều có hover', () => {
    let hover = '';
    for (const [file, s] of themed) {
      let rest = s;
      for (let i = rest.indexOf('@media (hover: hover)'); i >= 0; i = rest.indexOf('@media (hover: hover)')) {
        let depth = 0, end = rest.indexOf('{', i);
        do { if (rest[end] === '{') depth++; if (rest[end] === '}') depth--; end++; } while (depth);
        expect(rest.slice(i, rest.indexOf('{', i)), file).toContain('(pointer: fine)');
        hover += rest.slice(i, end);
        rest = rest.slice(0, i) + rest.slice(end);
      }
      expect(rest.replace(/@media \(prefers-reduced-motion: reduce\)[\s\S]*$/, ''), file).not.toMatch(/:hover/);
    }
    for (const cls of ['topbar-back', 'visit-toolbar', 'avatar', 'toolbar-language-menu', 'zone-crumb', 'tabs', 'panel-row', 'pill-button', 'panel-chip', 'narration-play', 'narration-mute', 'ask-bar', 'mic', 'send',
      'primary', 'secondary', 'text-button', 'icon-button', 'visit-icon', 'photo-grid', 'story-tile', 'digital-ticket', 'ws-table', 'step', 'museum-tile', 'enter-room', 'next-stop', 'art-image', 'admin-sidebar', 'workspace-header', 'intro-languages', 'assistant-launcher']) {
      expect(hover, cls).toMatch(new RegExp(`\\.${cls}[^{]*:hover`));
    }
    expect(css['../base.css']).toMatch(/:focus-visible \{ outline: 2px solid var\(--focus-ring\); outline-offset: 2px; \}/);
  });
});

describe('Hồ sơ ảnh tư liệu', () => {
  it('ảnh nào cũng có nguồn; chỉ ảnh có giấy phép rõ mới ghi đã kiểm chứng', () => {
    for (const [id, info] of Object.entries(archiveInfo)) {
      expect(info.source, id).toBeTruthy();
      if (info.verified) expect(info.license && info.year && info.author, id).toBeTruthy();
    }
    expect(placePhotos['/monument-3d.png'].illustration).toBe(true);
  });
});

describe('Ảnh đầu trang Kỳ đài', () => {
  it('bài nào cũng dùng ảnh Kỳ đài hoặc người vá cờ, không lấy ảnh cầu', () => {
    const own = [{ image_id: 'IMG050', title: 'Mẹ Diệm vá cờ Tổ quốc', kind: 'archive_photo', caption: null, image_url: '/api/images/IMG050/file', thumb_url: '' }];
    for (const id of ['choi-co', 'nguoi-may-co', 'dem-2-8-1967']) expect(flagPhotos, id).toContain(heroImage(id, own));
    expect(heroImage('me-diem', own)?.image_id).toBe('IMG050');
    for (const im of flagPhotos) expect(existsSync(`public${mgUrl(im.image_url)}`), im.image_id).toBe(true);
  });
});
