import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode, type RefObject } from 'react';
import { Check } from 'lucide-react';
import { CAMERA_MOTION, type CameraZone } from './useZoneNavigation';

type Marker = {
  /** Số thứ tự khớp với danh sách "Địa điểm" (①–⑤). */
  number: number; visited?: boolean; visitedLabel?: string; current?: boolean;
  id: string; x: number; y: number; side?: 'left' | 'right'; label: string;
  onPreview: () => void;
  /** Ghim đang được nối với dòng lộ trình cùng khu (rê chuột hoặc focus ở một trong hai nơi). */
  linked?: boolean; onLink?: (on: boolean) => void;
};
/** Ảnh flycam đã cắt bỏ phần trời mù và logo báo (1790 × 1029). */
const mapPhoto = '/map/flycam.webp';

type Props = {
  zone: CameraZone | null;
  phase: 'idle' | 'zooming' | 'return-setup' | 'returning';
  stageRef: RefObject<HTMLDivElement>;
  markers: Marker[];
  alt: string;
  /** Nhãn sông, bờ… vẽ trên ảnh, đi theo ảnh khi camera zoom. */
  overlay?: ReactNode;
  compassLabel: string;
};

// Convert percentages of the original artwork into the painted image's coordinates.
// This accounts for cover/contain crops, object-position, and the cropped toolbar bands.
export function imagePoint(image: HTMLImageElement, x: number, y: number) {
  const css = getComputedStyle(image);
  const width = image.clientWidth;
  const height = image.clientHeight;
  const naturalWidth = image.naturalWidth || 1790;
  const naturalHeight = image.naturalHeight || 1029;
  let paintedWidth = width;
  let paintedHeight = height;
  if (css.objectFit === 'cover' || css.objectFit === 'contain') {
    const scale = (css.objectFit === 'cover' ? Math.max : Math.min)(width / naturalWidth, height / naturalHeight);
    paintedWidth = naturalWidth * scale;
    paintedHeight = naturalHeight * scale;
  }
  const [positionX = '50%', positionY = '50%'] = css.objectPosition.split(' ');
  const offset = (value: string, space: number) => value.endsWith('%') ? parseFloat(value) / 100 * space : parseFloat(value) || 0;
  const left = image.offsetLeft + offset(positionX, width - paintedWidth);
  const top = image.offsetTop + offset(positionY, height - paintedHeight);
  return { x: left + paintedWidth * x / 100, y: top + paintedHeight * y / 100, left, top, width: paintedWidth, height: paintedHeight };
}

type PinPoint = { left: number; top: number };

export function visiblePins<T extends object>(pins: (T & PinPoint)[], viewport: { w: number; h: number }) {
  const displayed: (T & PinPoint)[] = [];
  // 44 px cho nút, cộng chỗ dành cho focus ring. Danh sách luôn chứa đầy đủ mục.
  for (const pin of pins) {
    if (pin.left < 26 || pin.left > viewport.w - 26 || pin.top < 26 || pin.top > viewport.h - 26) continue;
    if (displayed.some(other => Math.abs(other.left - pin.left) < 52 && Math.abs(other.top - pin.top) < 52)) continue;
    displayed.push(pin);
  }
  return displayed;
}

type Box = PinPoint & { width: number; height: number };

const overlaps = (a: Box, b: Box) =>
  a.left < b.left + b.width + 8 && b.left < a.left + a.width + 8 &&
  a.top < b.top + b.height + 8 && b.top < a.top + a.height + 8;

/** Nhãn tên cạnh ghim: đặt bên phải hoặc trái, bỏ nếu chồng lên ghim / nhãn khác (khi đó chỉ còn số; chạm ghim để xem tên). */
export function placeLabels(pins: (PinPoint & { marker: Pick<Marker, 'id' | 'label'> })[], frame: { w: number; h: number; portrait?: Box }) {
  // nhãn nằm sát ghim của chính nó, nên chỉ so với ghim khác, chân dung hướng dẫn viên và các nhãn đã đặt
  const occupied: (Box & { id?: string })[] = [
    ...(frame.portrait ? [frame.portrait] : []),
    ...pins.map(({ left, top, marker }) => ({ id: marker.id, left: left - 22, top: top - 22, width: 44, height: 44 })),
  ];
  const placed = new Map<string, PinPoint>();
  for (const { left, top, marker } of pins) {
    // ước lượng chiều rộng chữ 12.5px: chữ Hán ~13px, chữ Latin/Việt ~7.4px
    const width = Math.ceil([...marker.label].reduce((w, ch) => w + (/[\u2e80-\u9fff\uff00-\uffef]/.test(ch) ? 13 : 7.4), 0) + 16);
    const height = 26;
    for (const point of [{ left: left + 26, top: top - height / 2 }, { left: left - 26 - width, top: top - height / 2 }]) {
      const box = { ...point, width, height };
      if (box.left < 4 || box.left + width > frame.w - 4 || box.top < 4 || box.top + height > frame.h - 4) continue;
      if (occupied.some(other => other.id !== marker.id && overlaps(box, other))) continue;
      placed.set(marker.id, point);
      occupied.push(box);
      break;
    }
  }
  return placed;
}

export function MapCamera({ zone, phase, stageRef, markers, alt, overlay, compassLabel }: Props) {
  const imageRef = useRef<HTMLImageElement>(null);
  const [transform, setTransform] = useState('translate(0px, 0px) scale(1)');
  const zoomed = phase === 'zooming' || phase === 'return-setup';
  const update = () => {
    const image = imageRef.current;
    const stage = stageRef.current;
    if (!image || !stage) return;
    if (!zone || !zoomed) {
      setTransform('translate(0px, 0px) scale(1)');
      return;
    }
    const point = imagePoint(image, zone.camera.x, zone.camera.y);
    const scale = zone.camera.zoom;
    const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value));
    // Giữ ảnh phủ kín khung khi điểm đến nằm sát mép.
    const tx = clamp(stage.clientWidth / 2 - point.x * scale, stage.clientWidth - (point.left + point.width) * scale, -point.left * scale);
    const ty = clamp(stage.clientHeight / 2 - point.y * scale, stage.clientHeight - (point.top + point.height) * scale, -point.top * scale);
    setTransform(`translate(${tx}px, ${ty}px) scale(${scale})`);
  };
  useLayoutEffect(() => {
    update();
    const observer = new ResizeObserver(update);
    if (stageRef.current) observer.observe(stageRef.current);
    return () => observer.disconnect();
  }, [zone, zoomed]);
  const style = {
    '--camera-duration': `${CAMERA_MOTION.duration}ms`,
    '--camera-easing': CAMERA_MOTION.easing,
    transform,
  } as CSSProperties;
  // Ảnh và ghim cùng nằm trong khung có đúng tỉ lệ của ảnh, nên ghim đặt theo % là trùng vị trí thật trên ảnh.
  return (
    <div className="home-map" ref={stageRef} data-camera-phase={phase}>
      <div className={`home-map-camera ${phase === 'return-setup' ? 'camera-no-transition' : ''}`} style={style}>
        <img ref={imageRef} onLoad={update} className="home-image" src={mapPhoto} {...{ fetchpriority: 'high' }} decoding="async" alt={alt} />
        <i className="home-map-shade" aria-hidden="true" />
        {overlay}
        {phase === 'idle' && <div className="home-map-pins">
          {markers.map(marker => (
            <button key={marker.id} type="button" style={{ left: `${marker.x}%`, top: `${marker.y}%` }}
              className={`home-map-pin${marker.visited ? ' is-visited' : ''}${marker.current ? ' is-current' : ''}${marker.side === 'left' ? ' label-left' : ''}${marker.linked ? ' is-linked' : ''}`}
              data-map-pin={marker.id} data-zone={marker.id} aria-haspopup="dialog" onClick={marker.onPreview}
              onMouseEnter={() => marker.onLink?.(true)} onMouseLeave={() => marker.onLink?.(false)}
              onFocus={() => marker.onLink?.(true)} onBlur={() => marker.onLink?.(false)}
              aria-label={marker.visited && marker.visitedLabel ? `${marker.label} (${marker.visitedLabel})` : marker.label} title={marker.label}>
              <span className="home-map-pin-no" aria-hidden="true">{marker.number}
                {marker.visited && <span className="home-map-pin-check"><Check strokeWidth={3} /></span>}</span>
              <span className="home-map-pin-label" aria-hidden="true">{marker.label}</span>
            </button>
          ))}
        </div>}
      </div>
      <span className="home-compass" role="img" aria-label={compassLabel} title={compassLabel}>
        <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 4 21 24 16 20 11 24Z" /><text x="16" y="31.5" fontSize="6.5">N</text></svg>
      </span>
    </div>
  );
}
