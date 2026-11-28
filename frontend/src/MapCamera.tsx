import { useLayoutEffect, useRef, useState, type CSSProperties, type ReactNode, type RefObject } from 'react';
import { ChevronRight } from 'lucide-react';
import { CAMERA_MOTION, type CameraZone } from './useZoneNavigation';

type Marker = {
  /** Số thứ tự khớp với danh sách "Địa điểm" (①–⑤). */
  number: number; visited?: boolean; visitedLabel?: string;
  id: string; x: number; y: number; label: string; description: string; image: string; actionLabel: string;
  onPreview: () => void; onSelect: () => void;
};
const mapArtwork = '/home-map-clean-toolbar.png';

type Props = {
  zone: CameraZone | null;
  phase: 'idle' | 'zooming' | 'return-setup' | 'returning';
  stageRef: RefObject<HTMLDivElement>;
  markers: Marker[];
  destinationsLabel: string;
  header: ReactNode;
  portrait: ReactNode;
  children: ReactNode;
  alt?: string;
};

// Convert percentages of the original artwork into the painted image's coordinates.
// This accounts for cover/contain crops, object-position, and the cropped toolbar bands.
export function imagePoint(image: HTMLImageElement, x: number, y: number) {
  const css = getComputedStyle(image);
  const width = image.clientWidth;
  const height = image.clientHeight;
  const naturalWidth = image.naturalWidth || 1672;
  const naturalHeight = image.naturalHeight || 941;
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
type MapFrame = Box & { w: number; h: number; portrait?: Box; cards: Map<string, { width: number; height: number }> };

const overlaps = (a: Box, b: Box) =>
  a.left < b.left + b.width + 8 && b.left < a.left + a.width + 8 &&
  a.top < b.top + b.height + 8 && b.top < a.top + a.height + 8;

function placeCards(pins: (PinPoint & { marker: Marker })[], frame: MapFrame) {
  if (!frame.portrait) return null;
  const occupied: Box[] = [
    frame.portrait,
    ...pins.map(({ left, top }) => ({ left: left - 22, top: top - 22, width: 44, height: 44 })),
  ];
  const placed = new Map<string, PinPoint>();
  const placeNext = (index: number): boolean => {
    const pin = pins[index];
    if (!pin) return true;
    const { left, top, marker } = pin;
    const size = frame.cards.get(marker.id);
    if (!size?.width || !size.height) return false;
    const { width, height } = size;
    const center = Math.max(12, Math.min(frame.h - height - 12, top - height / 2));
    const above = { left: left - width / 2, top: top - height - 34 };
    const below = { left: left - width / 2, top: top + 34 };
    const choices = [
      ...[center, center + 24, center - 24].flatMap(y => [
        { left: left + 34, top: y },
        { left: left - width - 34, top: y },
      ]),
      below, above,
    ];
    for (const point of choices) {
      const box = { ...point, width, height };
      if (box.left < 12 || box.top < 12 || box.left + width > frame.w - 12 ||
          box.top + height > frame.h - 12 || occupied.some(other => overlaps(box, other))) continue;
      placed.set(marker.id, point);
      occupied.push(box);
      if (placeNext(index + 1)) return true;
      occupied.pop();
      placed.delete(marker.id);
    }
    return false;
  };
  return placeNext(0) ? placed : null;
}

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

export function MapCamera({ zone, phase, stageRef, markers, destinationsLabel, header, portrait, children, alt }: Props) {
  const imageRef = useRef<HTMLImageElement>(null);
  const destinationsRef = useRef<HTMLElement>(null);
  const portraitRef = useRef<HTMLDivElement>(null);
  const [frame, setFrame] = useState<MapFrame>();
  const [transform, setTransform] = useState('translate(0px, 0px) scale(1)');
  const zoomed = phase === 'zooming' || phase === 'return-setup';
  const update = () => {
    const image = imageRef.current;
    const stage = stageRef.current;
    if (!image || !stage) return;
    const cards = new Map<string, { width: number; height: number }>();
    destinationsRef.current?.querySelectorAll<HTMLButtonElement>('button[data-zone]').forEach(button => {
      const id = button.dataset.zone;
      if (id) cards.set(id, { width: button.offsetWidth, height: button.offsetHeight });
    });
    const guide = portraitRef.current;
    const bounds = stage.getBoundingClientRect();
    const guideBounds = guide?.getBoundingClientRect();
    const portraitBox = guide && guideBounds && getComputedStyle(guide).position === 'absolute' ? {
      left: guideBounds.left - bounds.left, top: guideBounds.top - bounds.top,
      width: guideBounds.width, height: guideBounds.height + 8,
    } : undefined;
    setFrame({ ...imagePoint(image, 0, 0), w: stage.clientWidth, h: stage.clientHeight, cards, portrait: portraitBox });
    if (!zone || !zoomed) {
      setTransform('translate(0px, 0px) scale(1)');
      return;
    }
    const point = imagePoint(image, zone.camera.x, zone.camera.y);
    const scale = zone.camera.zoom;
    const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value));
    // Keep the artwork covering the viewport near the map's edges.
    const tx = clamp(stage.clientWidth / 2 - point.x * scale, stage.clientWidth - (point.left + point.width) * scale, -point.left * scale);
    const ty = clamp(stage.clientHeight / 2 - point.y * scale, stage.clientHeight - (point.top + point.height) * scale, -point.top * scale);
    setTransform(`translate(${tx}px, ${ty}px) scale(${scale})`);
  };
  useLayoutEffect(() => {
    update();
    const observer = new ResizeObserver(update);
    if (stageRef.current) observer.observe(stageRef.current);
    if (imageRef.current) observer.observe(imageRef.current);
    if (portraitRef.current) observer.observe(portraitRef.current);
    destinationsRef.current?.querySelectorAll('button[data-zone]').forEach(button => observer.observe(button));
    return () => observer.disconnect();
  }, [zone, zoomed]);
  const pins = frame ? visiblePins(markers.map(marker => ({
    marker,
    left: frame.left + frame.width * marker.x / 100,
    top: Math.max(26, Math.min(frame.h - 26, frame.top + frame.height * marker.y / 100)),
  })).filter(({ left, top }) => !frame.portrait ||
    !overlaps({ left: left - 22, top: top - 22, width: 44, height: 44 }, frame.portrait)), frame) : [];
  const placements = frame && pins.length === markers.length ? placeCards(pins, frame) : null;
  // thẻ địa điểm đã hiện tên cạnh ghim (desktop rộng) thì không cần nhãn
  const labels = frame && !placements ? placeLabels(pins, frame) : new Map<string, PinPoint>();
  const style = {
    '--camera-duration': `${CAMERA_MOTION.duration}ms`,
    '--camera-easing': CAMERA_MOTION.easing,
    transform,
  } as CSSProperties;
  return (
    <div className="home-map-frame" style={{ '--home-map-artwork': `url(${mapArtwork})` } as CSSProperties}>
      {header}
      <div className="home-map-composition">
        <div className={`home-map-view ${placements ? 'has-map-cards' : ''}`}>
          <div className="home-map-stage" ref={stageRef} data-camera-phase={phase}>
            <div className={`home-map-camera ${phase === 'return-setup' ? 'camera-no-transition' : ''}`} style={style}>
              <img ref={imageRef} onLoad={update} className="home-image" src={mapArtwork} {...{ fetchpriority: 'high' }} decoding="async" alt={alt || 'Bản đồ năm điểm tham quan khu di tích Vĩ tuyến 17'} />
              {phase === 'idle' && <div className="home-map-pins">
                {pins.map(({ marker, left, top }) => {
                  const label = labels.get(marker.id);
                  return (
                    <span key={marker.id}>
                      <button type="button" className={`home-map-pin${marker.visited ? ' is-visited' : ''}`} style={{ left, top }}
                        data-map-pin={marker.id} data-zone={marker.id} aria-haspopup="dialog"
                        onClick={marker.onPreview} aria-label={marker.visited && marker.visitedLabel ? `${marker.label} (${marker.visitedLabel})` : marker.label} title={marker.label}>
                        <span className="home-map-pin-no" aria-hidden="true">{marker.number}</span>
                        {marker.visited && <span className="home-map-pin-check" aria-hidden="true">✓</span>}
                      </button>
                      {label && <span className="home-map-pin-label" style={{ left: label.left, top: label.top }} aria-hidden="true">{marker.label}</span>}
                    </span>
                  );
                })}
              </div>}
            </div>
          </div>
          <nav ref={destinationsRef} className="home-destination-list" aria-label={destinationsLabel}>
            {markers.map(marker => {
              const point = placements?.get(marker.id);
              return (
                <button key={marker.id} type="button" data-zone={marker.id} className="home-place-card"
                  style={point && { left: point.left, top: point.top }} onClick={marker.onSelect} aria-label={marker.actionLabel}>
                  <img src={marker.image} alt="" loading="lazy" />
                  <span><strong>{marker.label}{marker.visited && <span className="place-visited" aria-hidden="true"> ✓</span>}</strong><small>{marker.description}</small></span>
                  <ChevronRight size={18} aria-hidden="true" />
                </button>
              );
            })}
          </nav>
          <div className="home-portrait" ref={portraitRef}>{portrait}</div>
        </div>
      </div>
      <div className="home-map-footer">{children}</div>
    </div>
  );
}
