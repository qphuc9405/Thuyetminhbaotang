import { describe, expect, it } from 'vitest';
import { chatSourceLabel, citeLabel, cleanExcerpt, mergeCites, safeNavHref, type Citation } from '../mg';

const c = (x: Partial<Citation>): Citation => ({ source_id: 'SRC001', source_title: 'Đôi bờ giới tuyến (1954–1967)', source_type: 'BOOK', printed_page: null, provision: null, verified_anchor: true, ...x });

describe('citeLabel', () => {
  it('sách có trang → "Sách “Đôi bờ giới tuyến” tr.185"', () => {
    expect(citeLabel(c({ printed_page: 185 }))).toBe('Sách “Đôi bờ giới tuyến” tr.185');
    expect(citeLabel(c({ printed_page: 185 }), 'en')).toBe('Book “Đôi bờ giới tuyến” p.185');
  });
  it('bài báo → tên cơ quan đăng kèm năm, không có mã nguồn', () => {
    expect(citeLabel(c({ source_id: 'WEB001', source_type: 'WEB_ARTICLE', source_title: '“Không thể để cờ Tổ quốc ngừng tung bay trên vĩ tuyến 17” (Báo Nhân Dân, longform)' })))
      .toBe('Báo Nhân Dân');
    expect(citeLabel(c({ source_id: 'WEB019', source_type: 'WEB_ARTICLE', source_title: 'Sông Bến Hải chảy về phía tương lai (Báo Nhân Dân, chuyên đề)', provision: 'Báo Nhân Dân, 2022-04-27' })))
      .toBe('Báo Nhân Dân, 2022');
  });
  it('còn lại: tiêu đề rút gọn, bỏ "dòng N", "Chưa xác định" và source_id', () => {
    const label = citeLabel(c({ source_id: 'SRC004', source_type: 'SECONDARY_ARTICLE', provision: 'dòng 18',
      source_title: 'Những màn chọi cờ, đấu loa mang khát vọng hòa bình ở vĩ tuyến 17 (phóng sự có lời kể nhân chứng)' }));
    expect(label).toBe('Những màn chọi cờ, đấu loa mang khát vọng hòa bình ở vĩ tuyến 17');
    expect(label).not.toMatch(/SRC0|dòng /);
    expect(citeLabel(c({ source_id: 'X', source_type: 'OTHER', source_title: 'A'.repeat(90), provision: 'Chưa xác định' })).length).toBeLessThanOrEqual(61);
    expect(citeLabel(c({ source_id: 'DOC001', source_type: 'HISTORICAL_DOCUMENT', source_title: 'Hiệp định đình chỉ chiến sự', provision: 'Chương I, Điều 1' })))
      .toBe('Hiệp định đình chỉ chiến sự – Chương I, Điều 1');
  });
  it('gộp trích dẫn trùng nguồn', () => {
    const merged = mergeCites([c({ printed_page: 186 }), c({ printed_page: 185 }), c({ printed_page: 186 }),
      c({ source_id: 'SRC004', source_type: 'SECONDARY_ARTICLE', source_title: 'Bài (mô tả)', provision: 'dòng 1' }),
      c({ source_id: 'SRC004', source_type: 'SECONDARY_ARTICLE', source_title: 'Bài (mô tả)', provision: 'dòng 9' })]);
    expect(merged.map(x => x.label)).toEqual(['Sách “Đôi bờ giới tuyến” tr.185, 186', 'Bài']);
  });
});

describe('chatSourceLabel', () => {
  const src = { label: 'S1', source_title: 'Đôi bờ giới tuyến (1954–1967)', source_type: 'BOOK', printed_page: 114, printed_page_end: 115, provision: null };
  it('dạng "¹ Tên nguồn – tr.X", không có [S1] hay "dòng"', () => {
    expect(chatSourceLabel(src, 'vi', 1)).toBe('¹ Đôi bờ giới tuyến – tr.114–115');
    expect(chatSourceLabel(src, 'zh', 12)).toBe('¹² Đôi bờ giới tuyến – 第114–115页');
    const article = chatSourceLabel({ ...src, label: 'S2', source_type: 'SECONDARY_ARTICLE', source_title: 'Về lịch sử cầu Hiền Lương (bài viết)', printed_page: null, printed_page_end: null, provision: 'dòng 20–25' }, 'vi', 2);
    expect(article).toBe('² Về lịch sử cầu Hiền Lương');
    expect(article).not.toMatch(/\[S|dòng/);
  });
  it('đoạn trích dự phòng bỏ [S1] và chú thích ảnh ở đầu', () => {
    expect(cleanExcerpt('[S1] [Chú thích ảnh trong bài: Cầu năm 1960] [Chú thích ảnh trong bài: Ảnh 2] Nội dung chính.')).toBe('Nội dung chính.');
  });
});

describe('placeLabels (P1.1)', () => {
  it('đặt nhãn cạnh ghim khi đủ chỗ, bỏ nhãn khi chồng lên ghim khác', async () => {
    const { placeLabels } = await import('../MapCamera');
    const pin = (id: string, left: number, top: number, label = 'Kỳ đài Hiền Lương') => ({ left, top, marker: { id, label } });
    expect([...placeLabels([pin('a', 100, 100)], { w: 390, h: 280 }).keys()]).toEqual(['a']);
    // hai ghim sát nhau, nhãn không còn chỗ bên phải lẫn bên trái → chỉ một nhãn
    const crowded = placeLabels([pin('a', 60, 100), pin('b', 120, 100), pin('c', 250, 100)], { w: 390, h: 280 });
    expect(crowded.has('b')).toBe(false);
  });
});

describe('groupChatSources', () => {
  it('gộp các đoạn trích cùng tài liệu thành một mục, số chú thích trỏ đúng mục', async () => {
    const { groupChatSources, inlineCites } = await import('../mg');
    const base = { source_type: 'SECONDARY_ARTICLE', printed_page: null, printed_page_end: null, provision: null };
    const srcs = [
      { ...base, label: 'S1', source_title: 'Những màn chọi cờ, đấu loa' },
      { ...base, label: 'S2', source_title: 'Hệ thống loa phóng thanh' },
      { ...base, label: 'S3', source_title: 'Những màn chọi cờ, đấu loa' },
      { ...base, label: 'S4', source_title: 'Di tích Đôi bờ Hiền Lương' },
      { ...base, label: 'S5', source_title: 'Những màn chọi cờ, đấu loa' },
      { ...base, label: 'S6', source_title: 'Di tích Đôi bờ Hiền Lương' },
    ];
    const g = groupChatSources(srcs, 'vi');
    expect(g.map(x => x.text)).toEqual(['¹ Những màn chọi cờ, đấu loa', '² Hệ thống loa phóng thanh', '³ Di tích Đôi bờ Hiền Lương']);
    expect(inlineCites('A [S5]. B [S2][S6][S4].', g.map(x => x.keys))).toBe('A¹. B²˒³.');
    const book = { ...base, source_type: 'BOOK', source_title: 'Đôi bờ giới tuyến', label: 'S1', printed_page: 114, printed_page_end: 115 };
    expect(groupChatSources([book, { ...book, label: 'S2', printed_page: 120, printed_page_end: null }], 'vi')[0].text)
      .toBe('¹ Đôi bờ giới tuyến – tr.114–115, tr.120');
  });
});

describe('inlineCites', () => {
  it('đổi [S2][S3] trong câu trả lời thành số mũ theo danh sách nguồn, bỏ nhãn lạ', async () => {
    const { inlineCites } = await import('../mg');
    expect(inlineCites('Cầu dài 178 m. [S2][S3]', ['S2', 'S3'])).toBe('Cầu dài 178 m.¹˒²');
    expect(inlineCites('Năm 1952 [S1]. Sau đó [S9] bị sập [S1].', ['S1'])).toBe('Năm 1952¹. Sau đó bị sập¹.');
    expect(inlineCites('Không có nhãn.', [])).toBe('Không có nhãn.');
  });
});

describe('safeNavHref', () => {
  it('nhận địa chỉ nội bộ của khu, chủ đề, hiện vật, câu chuyện', () => {
    for (const h of ['#bridge', '#flag/me-diem', '#museum/topic-2/choi-loa', '#museum/gioi-thieu', '#donbienphong'])
      expect(safeNavHref(h)).toBe(h);
  });
  it('từ chối liên kết ngoài, javascript và địa chỉ lạ', () => {
    for (const h of ['https://example.com', 'javascript:alert(1)', '#admin', '#museum/../../x', '', undefined, null])
      expect(safeNavHref(h)).toBeNull();
  });
});
