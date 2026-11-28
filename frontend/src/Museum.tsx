import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type PointerEvent as RPointerEvent, type ReactNode } from 'react';
import { AlertTriangle, BookOpen, ChevronDown, ChevronLeft, ChevronRight, ChevronUp, ExternalLink, FileText, Image as ImageIcon, Landmark, MapPin } from 'lucide-react';
import NarrationBar, { useAudio } from './Narration';
import { GuideBubble, NarratorGuide } from './Guide';
import { EditorialNotice, Loading, Modal, NextStop, PhotoGrid, PhotosModal, Sources, StoriesModal, VisitHeader, useLoad } from './common';
import type { ZoneId } from './data';
import { speak, stopAll } from './audio';
import { visiblePins } from './MapCamera';
import { narrators } from './guides';
import { pick, tr, useLang, useT, ZONE_TEXT, type Lang } from './i18n';
import { mgUrl, type L3, type MuseumZone, type Topic, type TopicItem, type TopicsHall } from './mg';
import { useAssistant } from './Assistant';
import { questionsByTopic, suggestedQuestions } from './suggestedQuestions';

export type MuseumProps = {
  onBack: () => void;
  tools: ReactNode;
  onNext?: (id: ZoneId) => void;
};

const ZOOM_MS = 900;
const narrator = narrators.museum;
const ROOM_RATIO = 1672 / 725;
type Target = { x: number; y: number; s: number } | null;
type Route = { topic: string | null; item: string | null; intro: boolean };

/** #museum, #museum/gioi-thieu, #museum/topic-2, #museum/topic-2/choi-loa */
const parseRoute = (): Route => {
  const [, a = '', b = ''] = window.location.hash.replace(/^#/, '').split('?')[0].split('/');
  if (a === 'gioi-thieu') return { topic: null, item: null, intro: true };
  return { topic: a.startsWith('topic-') ? a : null, item: b || null, intro: false };
};
const routeHash = (r: Route) => (r.intro ? '#museum/gioi-thieu' : r.topic ? `#museum/${r.topic}${r.item ? `/${r.item}` : ''}` : '#museum');

const useReduce = () => useMemo(() => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false, []);
const L = (m: L3 | null | undefined, lang: Lang) => (m ? pick(m, lang) ?? m.vi : '');

/** Kích thước vùng xem (theo dõi khi đổi cỡ cửa sổ). */
function useViewport(ref: React.RefObject<HTMLElement>, dep: unknown) {
  const [vp, setVp] = useState({ w: 1280, h: 640 });
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    const update = () => {
      const { clientWidth: w, clientHeight: h } = el;
      if (w > 0 && h > 0) setVp({ w, h });
    };
    update();
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(update) : null;
    ro?.observe(el);
    window.addEventListener('resize', update);
    return () => { ro?.disconnect(); window.removeEventListener('resize', update); };
  }, [dep]);
  return vp;
}

/**
 * Camera đưa điểm (x%, y%) về giữa khung ảnh độc lập.
 */
function camera(vp: { w: number; h: number }, ratio: number, target: Target, pan: number | null = null) {
  let H = vp.h, W = H * ratio;
  if (W < vp.w) { W = vp.w; H = W / ratio; }
  const minPan = Math.min(0, vp.w - W);
  if (!target) {
    const x = pan === null ? minPan / 2 : Math.max(minPan, Math.min(0, pan));
    return { W, H, x, y: (vp.h - H) / 2, s: 1, minPan };
  }
  const s = target.s;
  let x = vp.w / 2 - s * (target.x / 100) * W;
  let y = vp.h / 2 - s * (target.y / 100) * H;
  x = Math.max(vp.w - s * W, Math.min(0, x));
  y = Math.max(vp.h - s * H, Math.min(0, y));
  return { W, H, x, y, s, minPan };
}

/** Ảnh thu nhỏ lấy từ một vùng của cảnh trưng bày. */
const crop = (src: string, x: number, y: number, z = 3): CSSProperties => ({
  backgroundImage: `url(${src})`, backgroundSize: `${z * 100}% auto`, backgroundPosition: `${x}% ${y}%`, backgroundRepeat: 'no-repeat',
});

export default function MuseumTopics(props: MuseumProps) {
  const { data, error, retry } = useLoad<MuseumZone>('/api/zones/museum');
  const [route, setRoute] = useState<Route>(parseRoute);
  const [entering, setEntering] = useState<string | null>(null); // đang phóng tới chủ đề
  const [returning, setReturning] = useState<string | null>(null); // vừa rời chủ đề, lùi camera
  const reduce = useReduce();
  const timer = useRef<ReturnType<typeof setTimeout>>();
  const hallData = data?.topics;
  const routeRef = useRef(route);
  routeRef.current = route;

  useEffect(() => {
    const sync = () => {
      if (!window.location.hash.startsWith('#museum')) return;
      setEntering(null);
      const next = parseRoute();
      if (routeRef.current.topic && next.topic !== routeRef.current.topic) stopAll();
      setRoute(next);
    };
    window.addEventListener('popstate', sync);
    return () => { window.removeEventListener('popstate', sync); clearTimeout(timer.current); };
  }, []);

  const go = useCallback((r: Route, mode: 'push' | 'replace' = 'push') => {
    const h = routeHash(r);
    if (window.location.hash !== h) (mode === 'push' ? history.pushState : history.replaceState).call(history, history.state, '', h);
    setRoute(r);
  }, []);

  const openTopic = (id: string, item: string | null = null) => {
    if (entering) return;
    stopAll();
    if (route.topic || reduce) { go({ topic: id, item, intro: false }); return; }
    setEntering(id);
    timer.current = setTimeout(() => { setEntering(null); go({ topic: id, item, intro: false }); }, ZOOM_MS);
  };
  const toRoom = (intro = false) => {
    const from = route.topic;
    stopAll();
    go({ topic: null, item: null, intro });
    if (from && !reduce && !intro) {
      setReturning(from);
      timer.current = setTimeout(() => setReturning(null), ZOOM_MS + 60);
    }
  };

  if (!hallData) {
    return (
      <main className="zone-page hall-page zone-enter">
        <VisitHeader items={[]} onHome={props.onBack} tools={props.tools} />
        <Loading error={error} onRetry={retry} />
      </main>
    );
  }
  const topic = hallData.topics.find(t => t.id === route.topic) ?? null;
  if (topic) {
    return <TopicView key={topic.id} {...props} hall={hallData} topic={topic} itemId={route.item}
      onItem={id => go({ topic: topic.id, item: id, intro: false }, 'replace')}
      onTopic={id => (id === 'khanh-tiet' ? toRoom(true) : openTopic(id))} onRoom={() => toRoom()} />;
  }
  return <RoomView {...props} hall={hallData} intro={route.intro} entering={entering} returning={returning}
    onIntro={open => go({ topic: null, item: null, intro: open }, open ? 'push' : 'replace')} onTopic={openTopic} />;
}

/* ===================================================================== phòng chính */
function RoomView({ onBack, tools, onNext, hall, intro, entering, returning, onIntro, onTopic }: MuseumProps & {
  hall: TopicsHall; intro: boolean; entering: string | null; returning: string | null;
  onIntro: (open: boolean) => void; onTopic: (id: string, item?: string | null) => void;
}) {
  const lang = useLang();
  const t = useT();
  const audio = useAudio();
  const reduce = useReduce();
  const viewport = useRef<HTMLDivElement>(null);
  const vp = useViewport(viewport, true);
  const [pan, setPan] = useState<number | null>(null);
  const [dragging, setDragging] = useState(false);
  const [modal, setModal] = useState<'photos' | 'stories' | null>(null);
  const [expanded, setExpanded] = useState(false);
  const [settle, setSettle] = useState(false);
  const [instant, setInstant] = useState(!!returning);
  const drag = useRef<{ x: number; p: number; moved: boolean } | null>(null);
  const mobile = vp.w < 760;
  const title = ZONE_TEXT.museum.title[lang];
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: title }), context: { zone_id: 'museum', item_id: intro ? hall.intro.id : undefined },
    label: intro ? t('introTitle') : undefined, suggestions: suggestedQuestions.museum[lang] });

  const enteringTopic = hall.topics.find(x => x.id === (entering ?? returning));
  const target: Target = enteringTopic && (entering || instant)
    ? { x: enteringTopic.focus[0], y: enteringTopic.focus[1], s: enteringTopic.focus[2] }
    : intro ? { x: hall.intro.focus[0], y: hall.intro.focus[1], s: mobile ? 1.5 : hall.intro.focus[2] } : null;
  const cam = camera(vp, ROOM_RATIO, target, pan);

  // rời chủ đề: dựng camera ở chủ đề (không chuyển động) rồi lùi về toàn cảnh
  useEffect(() => {
    if (!returning) return;
    const a = requestAnimationFrame(() => requestAnimationFrame(() => setInstant(false)));
    return () => cancelAnimationFrame(a);
  }, [returning]);
  // ghim chỉ hiện lại khi camera đã đứng yên
  const first = useRef(true);
  useEffect(() => {
    if (first.current && !returning) { first.current = false; return; }
    first.current = false;
    if (reduce) return;
    setSettle(true);
    const id = setTimeout(() => setSettle(false), ZOOM_MS);
    return () => clearTimeout(id);
  }, [intro, returning, reduce]);

  // lời chào của người hướng dẫn (lần đầu vào phòng)
  const greeting = t('roomGreeting');
  const playGreeting = useCallback(() => { void speak(`room-greeting|${lang}`, greeting, lang, narrator.voice); }, [greeting, lang]);
  useEffect(() => {
    const k = `tm-room-greeted-${lang}`;
    try { if (sessionStorage.getItem(k)) return; sessionStorage.setItem(k, '1'); } catch { /* ignore */ }
    if (!audio.muted && !intro) playGreeting();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || modal || document.querySelector('dialog[open]')) return;
      if (e.key === 'Escape' && intro) { stopAll(); onIntro(false); }
    };
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  });

  const down = (e: RPointerEvent) => { if (target || cam.minPan === 0) return; drag.current = { x: e.clientX, p: cam.x, moved: false }; };
  const move = (e: RPointerEvent) => {
    const d = drag.current; if (!d) return;
    const dx = e.clientX - d.x;
    if (Math.abs(dx) > 6) { d.moved = true; setDragging(true); }
    if (d.moved) setPan(d.p + dx);
  };
  const up = () => { setDragging(false); setTimeout(() => { drag.current = null; }, 0); };
  const click = (fn: () => void) => () => { if (!drag.current?.moved) fn(); };

  const busy = !!entering;
  const showPins = !target && !settle && !busy;
  const proj = (x: number, y: number) => ({ left: cam.x + cam.s * (x / 100) * cam.W, top: cam.y + cam.s * (y / 100) * cam.H });
  const stageStyle: CSSProperties = {
    width: cam.W, height: cam.H,
    transform: `translate3d(${cam.x}px, ${cam.y}px, 0) scale(${cam.s})`,
    transition: dragging || reduce || instant ? 'none' : `transform ${ZOOM_MS}ms cubic-bezier(.65,0,.35,1)`,
  };
  const introParas = pick(hall.intro.paragraphs, lang) ?? [];
  const shown = expanded ? introParas : introParas.slice(0, 2);
  const speaking = audio.status === 'playing';
  const focusIntro = intro ? proj(hall.intro.focus[0], hall.intro.focus[1]) : null;

  return (
    <main className={`zone-page hall-page mt-room zone-enter ${intro ? 'is-detail' : 'is-overview'} ${busy ? 'is-entering' : ''}`} data-lang={lang} aria-busy={busy} {...(busy ? { inert: '' } : {})}>
      <VisitHeader items={intro ? [title, t('introTitle')] : [title]} onHome={onBack} tools={tools}
        back={intro ? { onClick: () => { stopAll(); onIntro(false); }, label: t('backRoom') } : { onClick: onBack, label: t('backMap') }} />
      <div className={`hall-layout ${intro ? 'with-detail' : ''}`}>
        <div className={`hall-viewport ${cam.minPan < 0 && !target ? 'can-pan' : ''} ${dragging ? 'dragging' : ''}`} ref={viewport}
          onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onPointerLeave={up}>
          <div className="hall-stage" style={stageStyle}>
            <img className="hall-bg" src={hall.background} alt={t('illustration')} draggable={false} />
          </div>
          {focusIntro && <div className="hall-vignette" style={{ ['--fx' as string]: `${focusIntro.left}px`, ['--fy' as string]: `${focusIntro.top}px` }} aria-hidden="true" />}
          {busy && <div className="mt-veil" aria-hidden="true" />}
          {showPins && <div className="scene-pins" role="group" aria-label={t('topicsNav')}>
            {visiblePins(hall.topics.map(tp => ({ topic: tp, ...proj(tp.room[0], 43) })), vp).map(({ topic: tp, left, top }) => (
              <button type="button" key={tp.id} className="scene-pin visit-icon"
                style={{ left, top }} onClick={click(() => onTopic(tp.id))} aria-label={`${t('topicNo', { x: tp.no })}: ${L(tp.title, lang)}`}
                title={L(tp.title, lang)}><MapPin size={22} aria-hidden="true" /></button>
            ))}
          </div>}
        </div>
        {intro && (
          <aside className="hall-panel" aria-label={t('introTitle')}>
          <div className="exhibit-panel-head">
            <Landmark size={30} aria-hidden="true" />
            <div><small>{title}</small><h1>{t('introTitle')}</h1></div>
          </div>
          <div className="hall-panel-body">
            <EditorialNotice zone="museum" />
            <div className="exhibit-text">{shown.map((p, i) => <p key={`${lang}-${i}`} style={{ animationDelay: `${180 + i * 120}ms` }}>{p}</p>)}</div>
            {introParas.length > 2 && (
              <button className="read-more" onClick={() => setExpanded(v => !v)} aria-expanded={expanded}>
                {expanded ? <><ChevronUp size={16} /> {t('readLess')}</> : <><ChevronDown size={16} /> {t('readMore')}</>}
              </button>
            )}
            <div className="mt-intro-topics">
              {hall.topics.map(tp => (
                <button type="button" className="visit-action" key={tp.id} onClick={() => onTopic(tp.id)}>
                  <span className="mt-topic-no" aria-hidden="true">{tp.no}</span>
                  <span><strong>{L(tp.title, lang)}</strong><small>{L(tp.subtitle, lang)}</small></span>
                  <ChevronRight size={18} />
                </button>
              ))}
            </div>
            <h2 className="panel-h2"><ImageIcon size={16} /> {t('archivePhotos')}</h2>
            <PhotoGrid images={hall.intro.images} className="small" />
            <Sources cites={hall.intro.citations} />
            {lang !== 'vi' && <p className="tr-note">{t('translationNote')}</p>}
          </div>
          <NarrationBar id="room-intro" text={`${t('introTitle')}. ${introParas.join(' ')}`} voiceId={narrator.voice} />
        </aside>
      )}

      </div>

      <TopicStrip hall={hall} current={intro ? 'khanh-tiet' : entering}
        onPick={id => (id === 'khanh-tiet' ? onIntro(!intro) : onTopic(id))} />
      {!intro && (
        <div className="hall-artifacts" role="group" aria-label={t('roomArtifacts')}>
          {hall.artifacts.map(artifact => (
            <button type="button" className="visit-action" key={artifact.id} disabled={busy}
              onClick={() => onTopic(artifact.topic, artifact.id)}><MapPin />{L(artifact.label, lang)}</button>
          ))}
        </div>
      )}
      <div className="guide-row">
        <NarratorGuide narrator={narrator} />
        {!intro && <GuideBubble text={greeting} speaking={speaking} onListen={playGreeting} autoHide={14000} />}
      </div>
      <div className="hall-actions" role="group" aria-label={t('resources')}>
        <button type="button" className="visit-action" onClick={() => setModal('photos')}><ImageIcon />{t('photos')}</button>
        <button type="button" className="visit-action" onClick={() => setModal('stories')}><BookOpen />{t('stories')}</button>
      </div>
      {!intro && <NextStop zoneId="museum" onGo={onNext} />}

      {modal === 'photos' && <PhotosModal onClose={() => setModal(null)} />}
      {modal === 'stories' && <StoriesModal onClose={() => setModal(null)} voice={narrator.voice} />}
    </main>
  );
}

/** Thanh hành trình: Tượng Chủ tịch Hồ Chí Minh + 4 chủ đề. */
function TopicStrip({ hall, current, onPick }: {
  hall: TopicsHall; current: string | null; onPick: (id: string) => void;
}) {
  const lang = useLang();
  const t = useT();
  const cards = [
    { id: 'khanh-tiet', no: 0, label: t('introTitle'), sub: '', style: crop(hall.background, hall.intro.focus[0], hall.intro.focus[1] - 6, 3.2) },
    ...hall.topics.map(tp => ({ id: tp.id, no: tp.no, label: L(tp.short, lang), sub: t('topicNo', { x: tp.no }), style: crop(hall.background, tp.focus[0], tp.focus[1] - 4, 3) })),
  ];
  return (
    <nav className="mt-strip" aria-label={t('topicsNav')}>
      <div className="mt-strip-row">
        {cards.map((c, k) => (
          <button key={c.id} className="mt-card" aria-current={current === c.id} onClick={() => onPick(c.id)} style={{ animationDelay: `${k * 50}ms` }}>
            <span className="mt-card-img" style={c.style} aria-hidden="true">{c.no ? <i>{c.no}</i> : null}</span>
            <span className="mt-card-text">{c.sub && <small>{c.sub}</small>}<strong>{c.label}</strong></span>
          </button>
        ))}
      </div>
    </nav>
  );
}

/* ===================================================================== trang chủ đề */
function TopicView({ onBack, tools, onNext, hall, topic, itemId, onItem, onTopic, onRoom }: MuseumProps & {
  hall: TopicsHall; topic: Topic; itemId: string | null; onItem: (id: string) => void; onTopic: (id: string) => void; onRoom: () => void;
}) {
  const lang = useLang();
  const t = useT();
  const reduce = useReduce();
  const viewport = useRef<HTMLDivElement>(null);
  const vp = useViewport(viewport, topic.id);
  const [expanded, setExpanded] = useState(false);
  const [hover, setHover] = useState<string | null>(null);
  const [overviewOpen, setOverviewOpen] = useState(false);
  const overview = topic.overview;
  const items = topic.items;
  const cur: TopicItem = items.find(i => i.id === itemId) ?? items[0];
  const idx = items.indexOf(cur);

  // ảnh cảnh: ảnh riêng của chủ đề (nếu có) hoặc phòng chính nhìn gần vào góc chủ đề
  const scene = topic.scene;
  const src = scene?.src ?? hall.background;
  const ratio = scene ? scene.width / scene.height : ROOM_RATIO;
  const pt = (it: TopicItem) => (scene ? it.scene : it.room);
  const base: Target = scene ? { x: 50, y: 50, s: 1 } : { x: topic.focus[0], y: topic.focus[1], s: topic.focus[2] };
  const p = pt(cur);
  const target: Target = p ? { x: p[0], y: p[1], s: (base?.s ?? 1) * (scene ? 1.04 : 1.12) } : base;
  const cam = camera(vp, ratio, target);
  const proj = (x: number, y: number) => ({ left: cam.x + cam.s * (x / 100) * cam.W, top: cam.y + cam.s * (y / 100) * cam.H });

  const paras = pick(cur.paragraphs, lang) ?? [];
  const shown = expanded ? paras : paras.slice(0, 2);
  const label = (x: TopicItem) => L(x.label, lang);
  const title = ZONE_TEXT.museum.title[lang];
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: label(cur) }), context: { zone_id: 'museum', topic_id: topic.id, item_id: cur.id }, label: label(cur),
    suggestions: questionsByTopic[topic.id]?.[lang] ?? suggestedQuestions.museum[lang] });
  const step = (d: number) => { setExpanded(false); onItem(items[(idx + d + items.length) % items.length].id); };
  useEffect(() => setExpanded(false), [cur.id]);
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || document.querySelector('dialog[open]')) return;
      if (e.key === 'Escape') onRoom();
      if (e.key === 'ArrowDown' || e.key === 'ArrowRight') { e.preventDefault(); step(1); }
      if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
    };
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  });

  const thumb = (it: TopicItem): CSSProperties | null => {
    if (it.images[0]) return { backgroundImage: `url(${mgUrl(it.images[0].thumb_url)})`, backgroundSize: 'cover', backgroundPosition: 'center' };
    const q = pt(it);
    return q ? crop(src, q[0], q[1], scene ? 4 : 6) : null;
  };
  const stageStyle: CSSProperties = {
    width: cam.W, height: cam.H,
    transform: `translate3d(${cam.x}px, ${cam.y}px, 0) scale(${cam.s})`,
    transition: reduce ? 'none' : `transform ${ZOOM_MS}ms cubic-bezier(.65,0,.35,1)`,
  };
  const needs = cur.needs_source;
  const closeOverview = () => {
    stopAll();
    setOverviewOpen(false);
  };
  const pins = items.flatMap((item, k) => {
    const q = pt(item);
    return q ? [{ item, number: k + 1, ...proj(q[0], q[1]) }] : [];
  });
  pins.sort((a, b) => Number(b.item.id === cur.id) - Number(a.item.id === cur.id));

  return (
    <main className="zone-page mt-page zone-enter" data-lang={lang} data-topic={topic.id}>
      <VisitHeader items={[title, `${t('topicNo', { x: topic.no })}: ${L(topic.short, lang)}`]} onHome={onBack} tools={tools}
        back={{ onClick: onRoom, label: t('backRoom') }} />
      <section className="mt-banner" aria-label={L(topic.title, lang)}>
        <small>{t('topicNo', { x: topic.no })}</small>
        <h1>{L(topic.title, lang)}</h1>
        <p>{L(topic.subtitle, lang)}</p>
        {overview && (
          <button type="button" className="visit-action mt-overview-button" aria-haspopup="dialog" onClick={() => {
            stopAll();
            setOverviewOpen(true);
          }}>
            <BookOpen size={16} aria-hidden="true" /> {t('topicOverview')}
          </button>
        )}
      </section>
      <div className="mt-layout">
        <div className="mt-viewport" ref={viewport}>
          <div className="hall-stage" style={stageStyle}>
            <img className="hall-bg" src={src} alt={t('illustration')} draggable={false} />
          </div>
          <div className="scene-pins" role="group" aria-label={t('itemsOfTopic')}>
            {visiblePins(pins, vp).map(({ item, number, left, top }) => (
              <button type="button" key={item.id} className={`scene-pin visit-icon ${hover === item.id ? 'is-highlighted' : ''}`}
                style={{ left, top }} onClick={() => onItem(item.id)} aria-label={label(item)}
                title={label(item)} aria-current={item.id === cur.id}>{number}</button>
            ))}
          </div>
        </div>

      <nav className="mt-list" aria-label={t('itemsOfTopic')}>
        <h2>{t('itemsOfTopic')}</h2>
        <div className="mt-list-row">
          {items.map((it, k) => {
            const th = thumb(it);
            return (
              <button key={it.id} className="mt-list-item visit-action" aria-current={it.id === cur.id} onClick={() => onItem(it.id)} style={{ animationDelay: `${120 + k * 60}ms` }}
                onMouseEnter={() => setHover(it.id)} onMouseLeave={() => setHover(null)}>
                <span className="mt-list-thumb" style={th ?? undefined} aria-hidden="true">{!th && <FileText size={22} />}</span>
                <span className="mt-list-text"><strong>{label(it)}</strong>{it.needs_source && <em className="mt-badge"><AlertTriangle size={11} /> {t('needsSource')}</em>}</span>
              </button>
            );
          })}
        </div>
      </nav>

      <aside className="mt-panel" aria-label={label(cur)}>
        <div className="mt-panel-head">
          <BookOpen size={26} aria-hidden="true" />
          <div><small>{t('topicNo', { x: topic.no })} · {t('itemOf', { a: idx + 1, b: items.length })}</small><h2>{label(cur)}</h2></div>
          <span className="hall-panel-nav" role="group" aria-label={t('itemsOfTopic')}>
            <button type="button" className="visit-icon" onClick={() => step(-1)} aria-label={t('prev')} title={t('prev')}><ChevronLeft size={18} /></button>
            <button type="button" className="visit-icon" onClick={() => step(1)} aria-label={t('next')} title={t('next')}><ChevronRight size={18} /></button>
          </span>
        </div>
        <div className="mt-panel-body" key={`${cur.id}-${lang}`}>
          {needs && (
            <div className="mt-needs" role="note">
              <AlertTriangle size={18} aria-hidden="true" />
              <p><strong>{t('needsSource')}.</strong> {L(cur.needs_note, lang) || t('needsSourceLong')}</p>
            </div>
          )}
          <div className="exhibit-text">{shown.map((x, i) => <p key={i} style={{ animationDelay: `${160 + i * 110}ms` }}>{x}</p>)}</div>
          {paras.length > 2 && (
            <button className="read-more" onClick={() => setExpanded(v => !v)} aria-expanded={expanded}>
              {expanded ? <><ChevronUp size={16} /> {t('readLess')}</> : <><ChevronDown size={16} /> {t('readMore')}</>}
            </button>
          )}
          <h3 className="panel-h2"><ImageIcon size={16} /> {t('archivePhotos')}</h3>
          {cur.images.length ? <PhotoGrid images={cur.images} className="small" /> : !cur.links.length && <p className="panel-empty">{t('noArchivePhoto')}</p>}
          {!!cur.links.length && (
            <ul className="mt-links">
              {cur.links.map(l => (
                <li key={l.source_id}><a href={l.url} target="_blank" rel="noreferrer"><ExternalLink size={14} /> {t('photoAtSource')}: <span>{l.publisher}</span></a></li>
              ))}
            </ul>
          )}
          <Sources cites={cur.citations} />
          <p className="tr-note">{t('illustration')}{lang !== 'vi' ? ` ${t('translationNote')}` : ''}</p>
        </div>
        <NarrationBar id={`topic-${cur.id}`} text={`${label(cur)}. ${paras.join(' ')}`} voiceId={narrator.voice} />
      </aside>

      </div>
      <TopicStrip hall={hall} current={topic.id} onPick={id => (id === topic.id ? undefined : onTopic(id))} />
      <NextStop zoneId="museum" onGo={onNext} />
      <div className="guide-row topic-guide">
        <NarratorGuide narrator={narrator} />
      </div>
      {overview && overviewOpen && (
        <Modal title={t('topicOverview')} icon={<BookOpen size={22} aria-hidden="true" />} onClose={closeOverview}>
          <div className="mt-overview-content">
            <div className="exhibit-text"><p>{L(overview.intro, lang)}</p></div>
            <NarrationBar id={`overview-${topic.id}`} text={L(overview.narration, lang)}
              voiceId={narrator.voice} autoPlay={false} compact />
            <h3 className="panel-h2">{L(overview.story_title, lang)}</h3>
            <div className="exhibit-text"><p>{L(overview.story, lang)}</p></div>
            <PhotoGrid images={overview.images} className="small" />
            <Sources cites={overview.citations} />
            <nav className="hall-actions" aria-label={t('relatedItems')}>
              {overview.item_ids.map(id => {
                const related = items.find(it => it.id === id);
                return related && (
                  <button type="button" className="visit-action" key={id} onClick={() => {
                    closeOverview();
                    onItem(id);
                  }}>{label(related)}</button>
                );
              })}
            </nav>
          </div>
        </Modal>
      )}
    </main>
  );
}
