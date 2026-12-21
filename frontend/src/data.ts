import { ZONE_TEXT } from './i18n';

export type ZoneId = 'bridge' | 'museum' | 'flag' | 'monument' | 'union' | 'donbienphong';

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
  /** Từ khóa hoặc tọa độ tìm kiếm trên Google Maps. */
  mapsQuery: string;
  /** Link chia sẻ Google Maps trực tiếp (nếu có). */
  mapsUrl?: string;
  hotspot: {
    // Toạ độ % trên ảnh flycam 1790 × 1029 (public/map/flycam.webp); tâm ghim đặt tại đây.
    x: number;
    y: number;
    /** Phía đặt nhãn tên cạnh ghim (mặc định bên phải). */
    side?: 'left' | 'right';
  };
};

export const SITE_LOCATION = {
  query: '17.0040463,107.0531657',
  shareUrl: 'https://maps.app.goo.gl/1YeKp6mfEVfQsDbz5',
  lat: 17.0040463,
  lng: 107.0531657,
} as const;

export const googleMapsUrl = (query: string) =>
  `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`;

export const googleMapsDirectionsUrl = (query: string) =>
  `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(query)}`;

export const googleMapsEmbedUrl = (query: string, lang: 'vi' | 'en' | 'zh', zoom = 16) =>
  `https://maps.google.com/maps?q=${encodeURIComponent(query)}&hl=${lang}&z=${zoom}&output=embed`;

export const zones: Zone[] = [
  {
    id: 'bridge',
    href: '#bridge',
    camera: { x: 32.4, y: 44.7, zoom: 2.4 },
    title: ZONE_TEXT.bridge.title.vi,
    short: ZONE_TEXT.bridge.short.vi,
    description: ZONE_TEXT.bridge.description.vi,
    accent: '#d7b26b',
    image: '/bridge-3d.webp',
    thumb: '/map/bridge.webp',
    bank: 'both',
    mapsQuery: '17.0044375,107.0516875',
    mapsUrl: 'https://maps.app.goo.gl/E6j8EGNfM1o2KvpZ6',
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
    image: '/museum-3d.webp',
    thumb: '/map/museum.webp',
    bank: 'north',
    mapsQuery: '17.0060286,107.0514071',
    mapsUrl: 'https://maps.app.goo.gl/kQWTmYmgonWv1x6fA',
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
    image: '/flag-3d.webp',
    thumb: '/map/flag.webp',
    bank: 'north',
    mapsQuery: '17.0057048,107.0502674',
    mapsUrl: 'https://maps.app.goo.gl/qngHra2p8ZkommL86',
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
    image: '/monument-3d.webp',
    thumb: '/map/monument.webp',
    bank: 'south',
    mapsQuery: '17.0022268,107.0533967',
    mapsUrl: 'https://maps.app.goo.gl/ZJwvkLXbnGUSmduB8',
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
    mapsQuery: '17.0051891,107.0505756',
    mapsUrl: 'https://maps.app.goo.gl/tT2Zrin5VqX3uUHs7',
    hotspot: { x: 67, y: 59.3 },
  },
  {
    id: 'donbienphong',
    href: '#donbienphong',
    camera: { x: 44.2, y: 61.8, zoom: 2.8 },
    title: ZONE_TEXT.donbienphong.title.vi,
    short: ZONE_TEXT.donbienphong.short.vi,
    description: ZONE_TEXT.donbienphong.description.vi,
    accent: '#d9b574',
    image: '/donbienphong/don-mat-tien.jpg',
    thumb: '/map/donbienphong.webp',
    bank: 'north',
    mapsQuery: '17.0052737,107.0512134',
    mapsUrl: 'https://maps.app.goo.gl/zZVKEin991HiKYa98',
    hotspot: { x: 44.2, y: 61.8, side: 'left' },
  },
];

/** Lộ trình tham quan gợi ý: xem bối cảnh ở Nhà trưng bày trước, rồi ra Kỳ đài, cầu, Đồn Công an, Nhà Liên hợp và kết thúc ở bờ Nam. */
export const tourOrder: ZoneId[] = ['museum', 'flag', 'bridge', 'donbienphong', 'union', 'monument'];
export const nextZoneId = (id: ZoneId): ZoneId | null => tourOrder[tourOrder.indexOf(id) + 1] ?? null;
