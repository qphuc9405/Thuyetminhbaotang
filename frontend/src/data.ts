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
  hotspot: {
    // Percentage coordinates on the 1672 × 941 map; the pin tip anchors here.
    x: number;
    y: number;
  };
};

export const zones: Zone[] = [
  {
    id: 'bridge',
    href: '#bridge',
    camera: { x: 32, y: 38, zoom: 2.7 },
    title: ZONE_TEXT.bridge.title.vi,
    short: ZONE_TEXT.bridge.short.vi,
    description: ZONE_TEXT.bridge.description.vi,
    accent: '#d7b26b',
    image: '/bridge-3d.png',
    hotspot: {
      x: 32,
      y: 38,
    },
  },
  {
    id: 'museum',
    href: '#museum',
    camera: { x: 13.2, y: 60.5, zoom: 3.2 },
    title: ZONE_TEXT.museum.title.vi,
    short: ZONE_TEXT.museum.short.vi,
    description: ZONE_TEXT.museum.description.vi,
    accent: '#e8cb92',
    image: '/museum-3d.png',
    hotspot: {
      x: 13.2,
      y: 60.5,
    },
  },
  {
    id: 'flag',
    href: '#flag',
    camera: { x: 74, y: 70, zoom: 3 },
    title: ZONE_TEXT.flag.title.vi,
    short: ZONE_TEXT.flag.short.vi,
    description: ZONE_TEXT.flag.description.vi,
    accent: '#e2b46b',
    image: '/flag-3d.png',
    hotspot: {
      x: 74,
      y: 70,
    },
  },
  {
    id: 'monument',
    href: '#monument',
    camera: { x: 34.3, y: 10.8, zoom: 3.4 },
    title: ZONE_TEXT.monument.title.vi,
    short: ZONE_TEXT.monument.short.vi,
    description: ZONE_TEXT.monument.description.vi,
    accent: '#dcb87b',
    image: '/monument-3d.png',
    hotspot: {
      x: 34.3,
      y: 10.8,
    },
  },
  {
    id: 'union',
    href: '#union',
    camera: { x: 53.8, y: 49.6, zoom: 3.2 },
    title: ZONE_TEXT.union.title.vi,
    short: ZONE_TEXT.union.short.vi,
    description: ZONE_TEXT.union.description.vi,
    accent: '#e8cb92',
    image: '/union-reference.png',
    hotspot: { x: 53.8, y: 49.6 },
  },
];

/** Lộ trình tham quan gợi ý: xem bối cảnh ở Nhà trưng bày trước, rồi ra Kỳ đài, cầu, Nhà Liên hợp và kết thúc ở bờ Nam. */
export const tourOrder: ZoneId[] = ['museum', 'flag', 'bridge', 'union', 'monument'];
export const nextZoneId = (id: ZoneId): ZoneId | null => tourOrder[tourOrder.indexOf(id) + 1] ?? null;
