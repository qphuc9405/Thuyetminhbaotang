import type { L3, MgImage } from './mg';

/**
 * Thông tin kiểm chứng của từng ảnh tư liệu, lấy từ hồ sơ ảnh của kho (/api/images/{id}), không suy đoán thêm:
 * `null` nghĩa là "chưa rõ". Chỉ ảnh có nguồn và giấy phép đối chiếu được mới đặt `verified: true`.
 * Danh sách để bảo tàng duyệt: docs/ui-mau/ANH_TU_LIEU.md.
 */
export type ArchiveInfo = {
  year: string | null; author: string | null; source: string; license: string | null; verified: boolean;
  /** Năm theo chú thích của bài viết kèm ảnh, chưa xác minh. */
  yearClaim?: string;
  /** Ảnh còn dấu chìm: không dùng làm ảnh đầu trang. */
  watermark?: boolean;
  /** Ảnh chụp thời nay: không dùng cho câu chuyện thời chia cắt. */
  modern?: boolean;
  /** object-position khi cắt vào khung ngang. */
  position?: string;
  /** Bản quét còn viền trắng quanh ảnh: phóng thêm chừng này để viền nằm ngoài khung. */
  trim?: string;
  /** Ảnh dọc: hiện trọn chủ thể giữa khung ngang, hai bên là nền mờ của chính ảnh. */
  tall?: boolean;
  /** Ảnh minh hoạ tìm trên Internet, không phải hiện vật của nhà trưng bày. */
  illustration?: boolean;
};

export const archiveInfo: Record<string, ArchiveInfo> = {
  BKFIG02: { year: '1954', author: 'Freddy Bertrand', source: 'Sách “Đôi bờ giới tuyến”, tr.19', license: null, verified: false },
  BKFIG03: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.37 (sách ghi nguồn: www.panoramio.com)', license: null, verified: false },
  BKFIG04: { year: '1957', author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.53 (sách ghi nguồn: Trung tâm Lưu trữ Quốc gia II, Tp. Hồ Chí Minh)', license: null, verified: false },
  BKFIG05: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.61 (sách ghi nguồn: dulichquangtri.gov.vn)', license: null, verified: false },
  BKFIG06: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.81 (sách ghi nguồn: http://s1150.photobucket.com)', license: null, verified: false },
  BKFIG07: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.87 (sách ghi nguồn: Tư liệu của ông Huỳnh)', license: null, verified: false },
  BKFIG08: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.112 (sách ghi nguồn: Trung tâm Lưu trữ Quốc gia)', license: null, verified: false },
  BKFIG09: { year: '20-7-1964', author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.135', license: null, verified: false, position: '50% 50%' },
  BKFIG10: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.153 (sách ghi nguồn: Tư liệu của Nhà sưu tập tem Trần Trọng Khải, ở Thành phố Hồ Chí Minh gửi cho tác giả)', license: null, verified: false, position: '50% 22%' },
  BKFIG11: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.187 (sách ghi nguồn: http://s1150.photobucket.com)', license: null, verified: false, position: '50% 45%', trim: '1.06' },
  BKFIG12: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.197', license: null, verified: false, position: '50% 35%' },
  BKFIG13: { year: null, author: null, source: 'Sách “Đôi bờ giới tuyến”, tr.241', license: null, verified: false },
  IMG001: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG002: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG003: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG004: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG005: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG006: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG007: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG008: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG009: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG010: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG011: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG012: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG013: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG014: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG015: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG016: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG017: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG018: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG019: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG020: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG021: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG022: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG023: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG024: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG025: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG026: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG027: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG028: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG029: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG030: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG031: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG032: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG033: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG034: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 2), nguồn gốc chưa rõ', license: null, verified: false, watermark: true },
  IMG035: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, position: '50% 40%' },
  IMG036: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false, yearClaim: '1956–1964', watermark: true },
  IMG037: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false, yearClaim: '1967', position: '50% 38%' },
  IMG038: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false, position: '50% 78%' },
  IMG039: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false, yearClaim: '1964', position: '50% 62%' },
  IMG040: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false, modern: true },
  IMG041: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false },
  IMG042: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false },
  IMG043: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false },
  IMG044: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ; chú thích theo bài viết kèm bộ ảnh', license: null, verified: false, yearClaim: '2-9-1959', position: '50% 55%' },
  IMG045: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, modern: true },
  IMG046: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, modern: true },
  IMG047: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, modern: true },
  IMG048: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, modern: true },
  IMG049: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, watermark: true, modern: true },
  IMG050: { year: null, author: null, source: 'Bộ ảnh nhóm dự án sưu tầm (Archive 4), nguồn gốc chưa rõ', license: null, verified: false, position: '50% 42%' },
  IMG_FIVE_BRIDGE_2010: { year: '18-11-2010', author: 'ChieuTimViet', source: 'Wikimedia Commons', license: 'CC BY 3.0', verified: true, modern: true },
  KYDAI2016: { year: '30-9-2016', author: 'Linhcandng', source: 'Wikimedia Commons', license: 'CC BY-SA 3.0', verified: true, modern: true, tall: true, position: '50% 28%' },
  KYDAI2010: { year: '18-11-2010', author: 'ChieuTimViet', source: 'Wikimedia Commons', license: 'CC BY 3.0', verified: true, modern: true, tall: true, position: '50% 30%' },
  // Ảnh minh hoạ bổ sung 18-12-2026 (museum-guide/knowledge_base/anh_bo_sung_web.json). Ảnh báo chí: license null = bản quyền của báo.
  WIMG01: { year: null, author: 'LÊ TẤN LỘC', source: 'Wikimedia Commons', license: 'CC BY-SA 3.0', verified: false, modern: true, illustration: true },
  WIMG02: { year: null, author: 'Margrethe Store', source: 'Wikimedia Commons', license: 'CC BY 2.0', verified: false, modern: true, illustration: true, tall: true, position: '50% 45%' },
  WIMG03: { year: null, author: 'Rolf Müller', source: 'Wikimedia Commons', license: 'CC BY-SA 3.0', verified: false, modern: true, illustration: true },
  WIMG04: { year: '2026', author: 'Lam Giang', source: 'Báo Nhân Dân', license: null, verified: false, modern: true, illustration: true },
  WIMG05: { year: null, author: 'Bút Chiến', source: 'Wikimedia Commons', license: 'CC BY-SA 3.0', verified: false, modern: true, illustration: true },
  WIMG06: { year: '30-4-2021', author: 'Nguyễn Hoàng', source: 'Báo Sài Gòn Giải Phóng', license: null, verified: false, modern: true, illustration: true },
  WIMG07: { year: '2026', author: 'Thanh Thủy (TTXVN)', source: 'TTXVN / VietnamPlus', license: null, verified: false, modern: true, illustration: true, watermark: true },
  WIMG08: { year: null, author: 'Sergeev Pavel', source: 'Wikimedia Commons', license: 'CC0', verified: false, modern: true, illustration: true },
  WIMG09: { year: null, author: 'Hieunguyen.e4', source: 'Wikimedia Commons', license: 'CC BY-SA 4.0', verified: false, modern: true, illustration: true, tall: true, position: '50% 70%' },
};

/** Ảnh Kỳ đài ngày nay từ Wikimedia Commons, đặt sẵn trong frontend/public/archive. */
const localPhoto = (id: string, file: string, year: string): MgImage => ({
  image_id: id, kind: 'contemporary_photo', caption: null, image_url: file, thumb_url: file,
  title: `Kỳ đài Hiền Lương ngày nay (ảnh chụp năm ${year})`, title_en: `Hien Luong Flag Tower today (photographed in ${year})`, title_zh: `今日贤良旗台（摄于${year}年）`,
});
const kyDai2016 = localPhoto('KYDAI2016', '/archive/ky-dai-2016.webp', '2016');
const kyDai2010 = localPhoto('KYDAI2010', '/archive/ky-dai-2010.webp', '2010');
export const flagPhotos: MgImage[] = [kyDai2010, kyDai2016];

/** Ảnh đầu trang chọn riêng cho các bài mà ảnh gốc còn dấu chìm, hoặc mốc thời gian chưa gắn ảnh. */
const heroOverride: Record<string, MgImage | { id: string; title: string; title_en: string; title_zh: string }> = {
  'doi-bo': { id: 'IMG039', title: 'Cầu Hiền Lương nhìn từ phía Nam (1964)', title_en: 'Hien Luong Bridge seen from the south (1964)', title_zh: '从南岸望贤良桥（1964年）' },
  'choi-co': kyDai2010,
  'nguoi-may-co': kyDai2016,
  'dem-2-8-1967': kyDai2010,
  'EV02': { id: 'IMG038', title: 'Cầu Hiền Lương do người Pháp xây dựng năm 1952', title_en: 'Hien Luong Bridge, built by the French in 1952', title_zh: '法国人于1952年建造的贤良桥' },
  'EV-X01': { id: 'IMG035', title: 'Hội nghị Genève 1954, phòng họp các phái đoàn', title_en: 'The 1954 Geneva Conference, delegations in session', title_zh: '1954年日内瓦会议，各代表团会场' },
  'EV23': { id: 'BKFIG12', title: 'Đón tiếp ba nhân sĩ trí thức tham gia phong trào hòa bình', title_en: 'Welcoming three intellectuals of the peace movement', title_zh: '迎接参加和平运动的三位知识分子' },
  'EV19': { id: 'BKFIG11', title: 'Cây cầu Hiền Lương có hai màu', title_en: 'Hien Luong Bridge in two colours', title_zh: '双色的贤良桥' },
};

const isModern = (im: MgImage) => archiveInfo[im.image_id]?.modern || im.kind === 'contemporary_photo';

/** Chọn ảnh đầu trang: ưu tiên ảnh đúng thời kỳ và không có dấu chìm; không có thì trả về undefined để hiện khung "Đang bổ sung tư liệu". */
export function heroImage(itemKey: string, own: MgImage[]): MgImage | undefined {
  if (itemKey in heroOverride) {
    const pick = heroOverride[itemKey];
    if ('image_id' in pick) return pick;
    const { id, ...titles } = pick;
    return own.find(im => im.image_id === id)
      ?? { image_id: id, kind: 'archive_photo', caption: null, image_url: `/api/images/${id}/file`, medium_url: `/api/images/${id}/file?size=medium`, thumb_url: `/api/images/${id}/file?size=thumb`, ...titles };
  }
  const period = own.filter(im => !isModern(im));
  return period.find(im => !archiveInfo[im.image_id]?.watermark);
}

/** Ảnh cục bộ của Tượng đài, Nhà Liên hợp: hình dựng máy không hiện; ảnh có dấu chìm chỉ làm ảnh đầu trang khi không còn ảnh nào khác, và phải ghi rõ. */
export const placePhotos: Record<string, { illustration?: boolean; watermark?: boolean; webp?: string; position?: string; note?: L3 }> = {
  '/monument-3d.png': { illustration: true },
  '/monument-reference.png': { webp: '/monument-reference.webp', position: '50% 48%' },
  '/union-reference.png': { watermark: true, webp: '/union-reference.webp', position: '50% 44%',
    note: { vi: 'Ảnh mang dấu TITC, chưa xác minh quyền sử dụng.', en: 'The photo carries a TITC mark; usage rights not yet verified.', zh: '照片带有TITC标记，使用权尚未核实。' } },
};

/** Ảnh đầu của một hiện vật trong Nhà trưng bày: đúng thời kỳ và sạch dấu chìm, rồi đúng thời kỳ, rồi ảnh thời nay. Không có ảnh thì trả về undefined. */
export function periodImage(own: MgImage[]): MgImage | undefined {
  const period = own.filter(im => !isModern(im));
  return period.find(im => !archiveInfo[im.image_id]?.watermark) ?? period[0] ?? own[0];
}

/** Ảnh mặt tiền ở bước Tổng quan của Nhà trưng bày; tác giả và giấy phép chưa rõ (docs/ui-mau/ANH_TU_LIEU.md). */
export const museumOutside = {
  src: '/museum/nha-trung-bay-mat-tien.jpg', position: '50% 50%',
  title: { vi: 'Nhà trưng bày Vĩ tuyến 17, bờ Bắc sông Bến Hải', en: '17th Parallel Exhibition Hall, north bank of the Ben Hai River', zh: '十七度线展厅，边海河北岸' } as L3,
};
