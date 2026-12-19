import { describe, expect, it } from 'vitest';
import { spellUnitsVi } from '../speechText';

describe('đọc kí hiệu đơn vị thành chữ (giọng dự phòng của trình duyệt)', () => {
  it.each([
    ['dài 120 m, rộng 2 m.', 'dài 120 mét, rộng 2 mét.'],
    ['lá cờ rộng 108 m².', 'lá cờ rộng 108 mét vuông.'],
    ['cách xa 6-8km đều thấy', 'cách xa 6 đến 8 ki-lô-mét đều thấy'],
    ['loa 500 W đường kính 1,72 m', 'loa 500 oát đường kính 1,72 mét'],
    ['từ 19,5% (năm 1950)', 'từ 19,5 phần trăm (năm 1950)'],
    ['15cm x 10cm', '15 xăng-ti-mét nhân 10 xăng-ti-mét'],
    ['lá cờ khổ 3,2×4,8 m;', 'lá cờ khổ 3,2 nhân 4,8 mét;'],
    ['bẻ góc 45°so với', 'bẻ góc 45 độ so với'],
    ['~30 người', 'khoảng 30 người'],
  ])('%s', (src, spoken) => expect(spellUnitsVi(src)).toBe(spoken));

  it.each(['Công văn 867-VP/M2', 'có 5 mẹ con', 'ngày 9-11-1958', 'Sau 2 Mỹ'])('giữ nguyên: %s', src => expect(spellUnitsVi(src)).toBe(src));
});
