import { ZONE_TEXT } from './i18n';

export type ZoneId = 'bridge' | 'museum' | 'flag' | 'monument' | 'union';

/** Chữ tiếng Việt lấy từ ZONE_TEXT (một nguồn duy nhất, nguyên văn file nội dung). */
export type Zone = {
  id: ZoneId;
  title: string;
  href: string;
  camera: { x: number; y: number; zoom: number };
  short: string;
  description: string;
  accent: string;
  image: string;
  /** Ảnh nhỏ cắt từ ảnh flycam của bản đồ tổng quan. */
  thumb: string;
  /** Bờ sông: cầu nối cả hai bờ. */
  bank: 'north' | 'south' | 'both';
  hotspot: {
    // Toạ độ % trên ảnh flycam 1790 × 1029 (public/map/flycam.webp); tâm ghim đặt tại đây.
    x: number;
    y: number;
    /** Phía đặt nhãn tên cạnh ghim (mặc định bên phải). */
    side?: 'left' | 'right';
  };
};

export const zones: Zone[] = [
  {
    id: 'bridge',
    href: '#bridge',
    camera: { x: 32.4, y: 44.7, zoom: 2.4 },
    title: ZONE_TEXT.bridge.title.vi,
    short: ZONE_TEXT.bridge.short.vi,
    description: ZONE_TEXT.bridge.description.vi,
    accent: '#d7b26b',
    image: '/bridge-3d.png',
    thumb: '/map/bridge.webp',
    bank: 'both',
    hotspot: { x: 32.4, y: 44.7 },
  },
  {
    id: 'museum',
    href: '#museum',
    camera: { x: 32.7, y: 88.9, zoom: 2.6 },
    title: ZONE_TEXT.museum.title.vi,
    short: ZONE_TEXT.museum.short.vi,
    description: ZONE_TEXT.museum.description.vi,
    accent: '#e8cb92',
    image: '/museum-3d.png',
    thumb: '/map/museum.webp',
    bank: 'north',
    hotspot: { x: 32.7, y: 88.9 },
  },
  {
    id: 'flag',
    href: '#flag',
    camera: { x: 81.8, y: 74.3, zoom: 2.6 },
    title: ZONE_TEXT.flag.title.vi,
    short: ZONE_TEXT.flag.short.vi,
    description: ZONE_TEXT.flag.description.vi,
    accent: '#e2b46b',
    image: '/flag-3d.png',
    thumb: '/map/flag.webp',
    bank: 'north',
    hotspot: { x: 81.8, y: 74.3, side: 'left' },
  },
  {
    id: 'monument',
    href: '#monument',
    camera: { x: 8.7, y: 24.8, zoom: 2.8 },
    title: ZONE_TEXT.monument.title.vi,
    short: ZONE_TEXT.monument.short.vi,
    description: ZONE_TEXT.monument.description.vi,
    accent: '#dcb87b',
    image: '/monument-3d.png',
    thumb: '/map/monument.webp',
    bank: 'south',
    hotspot: { x: 8.7, y: 24.8 },
  },
  {
    id: 'union',
    href: '#union',
    camera: { x: 67, y: 59.3, zoom: 2.8 },
    title: ZONE_TEXT.union.title.vi,
    short: ZONE_TEXT.union.short.vi,
    description: ZONE_TEXT.union.description.vi,
    accent: '#e8cb92',
    image: '/union-reference.png',
    thumb: '/map/union.webp',
    bank: 'north',
    hotspot: { x: 67, y: 59.3 },
  },
];

/** Lộ trình tham quan gợi ý: xem bối cảnh ở Nhà trưng bày trước, rồi ra Kỳ đài, cầu, Nhà Liên hợp và kết thúc ở bờ Nam. */
export const tourOrder: ZoneId[] = ['museum', 'flag', 'bridge', 'union', 'monument'];
export const nextZoneId = (id: ZoneId): ZoneId | null => tourOrder[tourOrder.indexOf(id) + 1] ?? null;
