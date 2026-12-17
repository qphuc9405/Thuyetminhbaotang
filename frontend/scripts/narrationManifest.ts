// Tạo manifest các bài thuyết minh cố định để backend tạo sẵn âm thanh TTS (cùng văn bản, ngôn ngữ, giọng như giao diện gửi).
// Cách dùng (cwd = frontend):
//   npx vite-node scripts/narrationManifest.ts <api-data.json> <manifest.json>
//   npm run narration-manifest -- <api-data.json> <manifest.json>
// <api-data.json>: {"zones": {"bridge": <GET /api/zones/bridge>, "flag": …, "museum": …, "monument": …, "union": …},
//                   "anecdotes": <GET /api/anecdotes>}
// Logic nằm trong src/narrationTexts.ts (buildNarrationManifest) – dùng chung với component nên không thể lệch.
import { readFileSync, writeFileSync } from 'node:fs';
import { buildNarrationManifest, type NarrationApiData } from '../src/narrationTexts';

const ZONES = ['bridge', 'flag', 'museum', 'monument', 'union'] as const;

function main(argv: string[]) {
  const [input, output] = argv;
  if (!input || !output) {
    console.error('Cách dùng: npx vite-node scripts/narrationManifest.ts <api-data.json> <manifest.json>');
    process.exit(2);
  }
  const data = JSON.parse(readFileSync(input, 'utf-8')) as NarrationApiData;
  const missing = ZONES.filter(z => !data.zones?.[z]);
  if (missing.length) console.warn(`Cảnh báo: thiếu dữ liệu khu ${missing.join(', ')} – bỏ qua các bài thuyết minh của khu đó.`);
  if (!data.anecdotes) console.warn('Cảnh báo: thiếu "anecdotes" – bỏ qua mục Những mẩu chuyện thú vị.');
  const manifest = buildNarrationManifest(data);
  writeFileSync(output, `${JSON.stringify(manifest, null, 2)}\n`, 'utf-8');
  const count = (l: string) => manifest.items.filter(i => i.language === l).length;
  console.log(`Đã ghi ${manifest.items.length} bài thuyết minh (vi ${count('vi')}, en ${count('en')}, zh ${count('zh')}) vào ${output}`);
}

main(process.argv.slice(2));
