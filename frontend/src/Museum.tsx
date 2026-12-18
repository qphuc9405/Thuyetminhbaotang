import { useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { AlertTriangle, ArrowRight, BookOpen, ExternalLink, ImageOff } from 'lucide-react';
import NarrationBar, { AutoPlayContext, useAudio } from './Narration';
import { Breadcrumb, EditorialNotice, Loading, Modal, NextStop, PhotoGrid, Sources, VisitHeader, toLb, useLoad } from './common';
import type { ZoneId } from './data';
import { speak, stopAll } from './audio';
import { narrators } from './guides';
import { pick, tr, useLang, useT, ZONE_TEXT, type Lang } from './i18n';
import { imgTitle, mgUrl, type L3, type MgImage, type MuseumZone, type Topic, type TopicItem, type TopicsHall } from './mg';
import { useAssistant } from './Assistant';
import { ArtFrame, GuidePanel, PanelRow, Paras, ZoneHeading } from './ZoneLayout';
import { museumOverviewChips, questionsByTopic, suggestedQuestions, topicChips } from './suggestedQuestions';
import { archiveInfo, museumOutside, periodImage } from './archiveImages';
import Tabs, { useTabs } from './Tabs';
import Lightbox, { type LbItem } from './Lightbox';

export type MuseumProps = {
  onBack: () => void;
  tools: ReactNode;
  onNext?: (id: ZoneId) => void;
};

const narrator = narrators.museum;
type Route = { topic: string | null; item: string | null; intro: boolean };

/** #museum, #museum/gioi-thieu, #museum/topic-2, #museum/topic-2/choi-loa */
const parseRoute = (): Route => {
  const [, a = '', b = ''] = window.location.hash.replace(/^#/, '').split('?')[0].split('/');
  if (a === 'gioi-thieu') return { topic: null, item: null, intro: true };
  return { topic: a.startsWith('topic-') ? a : null, item: b || null, intro: false };
};
const routeHash = (r: Route) => (r.intro ? '#museum/gioi-thieu' : r.topic ? `#museum/${r.topic}${r.item ? `/${r.item}` : ''}` : '#museum');
const OVERVIEW: Route = { topic: null, item: null, intro: false };

const L = (m: L3 | null | undefined, lang: Lang) => (m ? pick(m, lang) ?? m.vi : '');

/** Khoảng năm của từng gian; dữ liệu mg chưa có trường này. */
const ROOM_YEARS: Record<string, string> = { 'topic-1': '1954', 'topic-2': '1954–1972', 'topic-3': '1954–1975', 'topic-4': '1972–1975' };
const wide = (years: string) => years.replace('–', ' – ');

/** Ảnh tư liệu đầu tiên của gian; gian chưa có ảnh hiện vật nào thì dùng ảnh bìa của gian. */
const roomImage = (topic: Topic): MgImage | undefined =>
  topic.items.map(it => periodImage(it.images)).find(Boolean) ?? topic.cover ?? undefined;

export default function Museum(props: MuseumProps) {
  const lang = useLang();
  const { data, error, retry } = useLoad<MuseumZone>('/api/zones/museum');
  const [route, setRoute] = useState<Route>(parseRoute);
  const hall = data?.topics;
  const routeRef = useRef(route);
  routeRef.current = route;

  useEffect(() => {
    const sync = () => {
      if (!window.location.hash.startsWith('#museum')) return;
      const next = parseRoute();
      if (next.topic !== routeRef.current.topic) stopAll();
      setRoute(next);
    };
    window.addEventListener('popstate', sync);
    return () => window.removeEventListener('popstate', sync);
  }, []);

  const go = useCallback((r: Route, mode: 'push' | 'replace' = 'push') => {
    const h = routeHash(r);
    if (window.location.hash !== h) (mode === 'push' ? history.pushState : history.replaceState).call(history, history.state, '', h);
    setRoute(r);
  }, []);

  if (!hall) {
    return (
      <main className="zone-page">
        <VisitHeader zoneId="museum" tools={props.tools} back={{ onClick: props.onBack, label: tr(lang, 'backMap') }} />
        <Loading error={error} onRetry={retry} />
      </main>
    );
  }
  const topic = hall.topics.find(x => x.id === route.topic) ?? null;
  /** Sang bước khác thì thêm mục lịch sử và tắt tiếng; đổi hiện vật trong cùng gian thì thay mục hiện tại. */
  const open = (id: string | null, item: string | null = null) => {
    if (id && id === topic?.id) { if (item) go({ topic: id, item, intro: false }, 'replace'); return; }
    if (!id && !topic) return;
    stopAll();
    go(id ? { topic: id, item, intro: false } : OVERVIEW);
  };
  return <HallView {...props} hall={hall} topic={topic} route={route} onOpen={open} />;
}

type Open = (topic: string | null, item?: string | null) => void;

function HallView({ onBack, tools, onNext, hall, topic, route, onOpen }: MuseumProps & { hall: TopicsHall; topic: Topic | null; route: Route; onOpen: Open }) {
  const lang = useLang();
  const t = useT();
  const title = ZONE_TEXT.museum.title[lang];
  const items = topic?.items ?? [];
  const cur = items.find(i => i.id === route.item) ?? items[0];
  const total = hall.topics.reduce((n, x) => n + x.items.length, 0);
  const label = cur && L(cur.label, lang);
  useAssistant({
    placeholder: tr(lang, 'askAbout', { x: label ?? title }),
    context: { zone_id: 'museum', topic_id: topic?.id, item_id: cur?.id ?? (route.intro ? hall.intro.id : undefined) },
    label, suggestions: (topic && questionsByTopic[topic.id]?.[lang]) || suggestedQuestions.museum[lang],
  });

  useEffect(() => {
    if (!topic) return;
    const k = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement;
      if (['INPUT', 'TEXTAREA'].includes(el?.tagName) || el?.getAttribute?.('role') === 'tab' || document.querySelector('dialog[open]')) return;
      if (e.key === 'Escape') { onOpen(null); return; }
      const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!step) return;
      e.preventDefault();
      onOpen(topic.id, items[(items.indexOf(cur) + step + items.length) % items.length].id);
    };
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  });

  const roomNo = topic && t('roomNo', { x: topic.no });
  const [before, after] = t('guideRoomHint', { x: topic?.no ?? '', y: '|' }).split('|');
  const [hi, there] = t('guideOverviewHint', { x: '|' }).split('|');
  return (
    <main className="zone-page museum-zone" data-lang={lang} data-topic={topic?.id}>
      <VisitHeader zoneId="museum" tools={tools} back={{ onClick: onBack, label: t('backMap') }} />
      <div className="zone-grid">
        <div className="content-card">
          <Breadcrumb onHome={onBack} items={[{ label: title, onClick: topic ? () => onOpen(null) : undefined }, { label: roomNo ?? t('stepOverview') }]} />
          <ZoneHeading title={title} zoneId="museum" count={`0${(topic?.no ?? 0) + 1} / 0${hall.topics.length + 1}`}
            chip={topic ? t('hallChipRooms', { x: hall.topics.length }) : t('hallChip', { x: hall.topics.length, y: total })} />
          <StepStrip hall={hall} current={topic?.id ?? null} onOpen={onOpen} />
          {topic
            ? <RoomStage key={cur.id} topic={topic} item={cur} picked={!!route.item} onOpen={onOpen} onNext={onNext} />
            : <OverviewStage hall={hall} total={total} onOpen={onOpen} onNext={onNext} />}
          {topic ? (
            <nav className="museum-row" aria-label={t('itemsOfTopic')}>
              <h2 className="museum-row-title">{t('itemsInRoom', { x: topic.no })}</h2>
              <div className={`tile-strip${items.length > 4 ? ' many' : ''}`}>{items.map(it => (
                <Tile key={it.id} image={periodImage(it.images)} title={L(it.label, lang)} current={it === cur}
                  sub={it.images.length ? (pick(it.paragraphs, lang) ?? [])[0] ?? '' : t('noItemPhoto')} onClick={() => onOpen(topic.id, it.id)} />
              ))}</div>
            </nav>
          ) : (
            <nav className="museum-row" aria-label={t('insideHall')}>
              <h2 className="museum-row-title">{t('insideHall')}</h2>
              <div className="tile-strip">{hall.topics.map(x => (
                <Tile key={x.id} image={roomImage(x)} title={`${t('roomNo', { x: x.no })} · ${ROOM_YEARS[x.id] ?? ''}`} sub={t('itemCount', { x: x.items.length })} onClick={() => onOpen(x.id)} />
              ))}</div>
            </nav>
          )}
        </div>
        <div className="side-column">
          <ResourcePanel hall={hall} topic={topic} itemId={cur?.id} total={total} onOpen={onOpen} />
          <GuidePanel narrator={narrator} zoneId="museum"
            message={topic ? <>{before}<b>{t('itemCount', { x: items.length })}</b>{after}</> : <>{hi}<b>{t('roomNo', { x: 1 }).toLocaleLowerCase(lang)}</b>{there}</>}
            chips={topic ? topicChips(topic.id, lang) : museumOverviewChips[lang]} />
        </div>
      </div>
    </main>
  );
}

/** Thanh 5 bước: Tổng quan và 4 gian. */
function StepStrip({ hall, current, onOpen }: { hall: TopicsHall; current: string | null; onOpen: Open }) {
  const lang = useLang();
  const t = useT();
  const strip = useRef<HTMLDivElement>(null);
  // điện thoại: thanh bước cuộn ngang, đưa bước đang xem vào khung
  useEffect(() => {
    const on = strip.current?.querySelector<HTMLElement>('[aria-current="true"]');
    if (on) strip.current!.scrollLeft = on.offsetLeft - 16;
  }, [current]);
  const steps = [
    { id: null as string | null, kicker: t('stepOverview'), name: t('stepHall') },
    ...hall.topics.map(x => ({ id: x.id as string | null, kicker: `${t('roomNo', { x: x.no })} · ${ROOM_YEARS[x.id] ?? ''}`, name: L(x.short, lang) })),
  ];
  return (
    <nav aria-label={t('topicsNav')}>
      <div className="step-strip" ref={strip}>{steps.map(s => (
        <button type="button" key={s.id ?? 'overview'} className="step" aria-current={s.id === current} title={s.name} onClick={() => onOpen(s.id)}>
          <small>{s.kicker}</small><strong>{s.name}</strong>
        </button>
      ))}</div>
    </nav>
  );
}

/** Ô nhỏ ở hàng dưới. Chưa có ảnh thật thì để ô viền đứt, không lấy ảnh khác thay vào. */
function Tile({ image, title, sub, current, onClick }: { image?: MgImage; title: string; sub: string; current?: boolean; onClick: () => void }) {
  const ref = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const el = ref.current, box = el?.parentElement;
    if (!current || !el || !box) return;
    if (el.offsetLeft < box.scrollLeft || el.offsetLeft + el.offsetWidth > box.scrollLeft + box.clientWidth) box.scrollLeft = el.offsetLeft;
  }, [current]);
  return (
    <button type="button" className="museum-tile" ref={ref} aria-current={current} title={title} onClick={onClick}>
      {image ? <img src={mgUrl(image.thumb_url)} alt="" style={{ objectPosition: archiveInfo[image.image_id]?.position }} />
        : <span className="tile-missing" aria-hidden="true"><ImageOff size={16} /></span>}
      <span className="tile-text"><strong>{title}</strong><small>{sub}</small></span>
    </button>
  );
}

function BigImage({ src, alt, caption, position, zoom }: { src: string; alt: string; caption: string; position?: string; zoom: LbItem[] }) {
  const t = useT();
  const [at, setAt] = useState<number | null>(null);
  return (
    <>
      <ArtFrame caption={caption}>
        <button type="button" className="art-image" onClick={() => setAt(0)} aria-label={`${t('enlarge')}: ${alt}`} title={t('enlarge')}>
          <img src={src} alt={alt} style={{ objectPosition: position }} />
        </button>
      </ArtFrame>
      {at !== null && <Lightbox items={zoom} index={at} onIndex={setAt} onClose={() => setAt(null)} />}
    </>
  );
}

/* ===================================================================== bước tổng quan */
function OverviewStage({ hall, total, onOpen, onNext }: { hall: TopicsHall; total: number; onOpen: Open; onNext?: MuseumProps['onNext'] }) {
  const lang = useLang();
  const t = useT();
  const audio = useAudio();
  const allowAutoPlay = useContext(AutoPlayContext);
  // các đoạn sau của dữ liệu hướng dẫn thao tác trên cảnh phòng vẽ cũ nên chỉ lấy đoạn giới thiệu đầu
  const intro = (pick(hall.intro.paragraphs, lang) ?? [])[0] ?? '';
  const text = `${t('introTitle')}. ${intro}`;
  const first = hall.topics[0];
  const photo = L(museumOutside.title, lang);

  // tự giới thiệu một lần mỗi phiên và mỗi ngôn ngữ
  useEffect(() => {
    const k = `tm-room-greeted-${lang}`;
    try { if (sessionStorage.getItem(k)) return; sessionStorage.setItem(k, '1'); } catch { /* ignore */ }
    if (!audio.muted && allowAutoPlay) void speak(`room-intro|${lang}`, text, lang, narrator.voice);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  return (
    <div className="museum-stage">
      <BigImage src={museumOutside.src} alt={photo} caption={photo} position={museumOutside.position}
        zoom={[{ src: museumOutside.src, title: photo, meta: `${t('photoAuthor')}: ${t('unknown')} · ${t('photoLicense')}: ${t('unknown')} · ${t('unverified')}` }]} />
      <aside className="zone-article" aria-label={t('introTitle')}>
        <h2>{t('introTitle')}</h2>
        <p className="subtitle">{t('introSubtitle')}</p>
        <NarrationBar id="room-intro" text={text} voiceId={narrator.voice} autoPlay={false} />
        <div className="article-scroll">
          <div className="prose"><p>{intro}</p></div>
          <dl className="hall-facts">
            <div><dt>{t('factPlace')}</dt><dd>{t('factPlaceValue')}</dd></div>
            <div><dt>{t('factRooms')}</dt><dd>{t('roomCount', { x: hall.topics.length })}</dd></div>
            <div><dt>{t('tabItems')}</dt><dd>{total}</dd></div>
          </dl>
          {first && <button type="button" className="enter-room" onClick={() => onOpen(first.id)}>{t('enterRoom', { x: first.no, y: L(first.short, lang) })}<ArrowRight size={15} aria-hidden="true" /></button>}
          <Sources cites={hall.intro.citations} />
          {lang !== 'vi' && <p className="tr-note">{t('translationNote')}</p>}
          <EditorialNotice zone="museum" />
          <NextStop zoneId="museum" onGo={onNext} />
        </div>
      </aside>
    </div>
  );
}

/* ===================================================================== bước gian */
function RoomStage({ topic, item, picked, onOpen, onNext }: { topic: Topic; item: TopicItem; picked: boolean; onOpen: Open; onNext?: MuseumProps['onNext'] }) {
  const lang = useLang();
  const t = useT();
  const [overviewOpen, setOverviewOpen] = useState(false);
  const overview = topic.overview;
  const label = L(item.label, lang);
  const paras = pick(item.paragraphs, lang) ?? [];
  // vào gian mà chưa chọn hiện vật: hiện vật đầu chưa có ảnh thì dùng ảnh của gian
  const own = periodImage(item.images);
  const image = own ?? (picked ? undefined : roomImage(topic));
  const info = image && archiveInfo[image.image_id];
  const tag = info?.illustration ? ` ${t('illustrationTag')}` : info?.modern ? '' : ` ${t('archiveTag')}`;
  const credit = info && [info.author, info.license].filter(Boolean).join(', ');
  const caption = image && [`${imgTitle(image, lang)}${tag}`, info && `${t('sources')}: ${info.source.split(/[;(]/)[0].trim()}`,
    info?.illustration ? credit : ''].filter(Boolean).join(' · ');
  const zoom = image ? toLb([image, ...(own ? item.images.filter(x => x !== own) : [])], lang) : [];
  const closeOverview = () => { stopAll(); setOverviewOpen(false); };
  return (
    <div className="museum-stage">
      {image ? <BigImage src={mgUrl(image.medium_url ?? image.image_url)} alt={imgTitle(image, lang)} caption={caption ?? ''} position={info?.position} zoom={zoom} />
        : <ArtFrame caption={label}><div className="art-pending"><ImageOff size={22} aria-hidden="true" /><span>{t('noItemPhoto')}</span></div></ArtFrame>}
      <aside className="zone-article" aria-label={label}>
        <h2>{L(topic.title, lang)}</h2>
        <p className="subtitle">{L(topic.subtitle, lang)}</p>
        <NarrationBar id={`topic-${item.id}`} text={`${label}. ${paras.join(' ')}`} voiceId={narrator.voice} />
        <div className="article-scroll" key={lang}>
          <h3>{label}</h3>
          {item.needs_source && <div className="needs-source" role="note"><AlertTriangle size={18} aria-hidden="true" />
            <p><strong>{t('needsSource')}.</strong> {L(item.needs_note, lang) || t('needsSourceLong')}</p></div>}
          <Paras paras={paras} />
          <Sources cites={item.citations} />
          {!!item.links.length && (
            <ul className="source-links">{item.links.map(l => (
              <li key={l.source_id}><a href={l.url} target="_blank" rel="noreferrer"><ExternalLink size={14} aria-hidden="true" /> {t('photoAtSource')}: <span>{l.publisher}</span></a></li>
            ))}</ul>
          )}
          {item.images.length > 1 && <PhotoGrid images={item.images} className="small" />}
          {overview && <button type="button" className="pill-button" aria-haspopup="dialog" onClick={() => { stopAll(); setOverviewOpen(true); }}>
            <BookOpen size={14} aria-hidden="true" />{t('topicOverview')}</button>}
          {lang !== 'vi' && <p className="tr-note">{t('translationNote')}</p>}
          <NextStop zoneId="museum" onGo={onNext} />
        </div>
      </aside>
      {overview && overviewOpen && (
        <Modal title={t('topicOverview')} icon={<BookOpen size={22} aria-hidden="true" />} onClose={closeOverview}>
          <div className="overview-content">
            <div className="prose"><p>{L(overview.intro, lang)}</p></div>
            <NarrationBar id={`overview-${topic.id}`} text={L(overview.narration, lang)} voiceId={narrator.voice} autoPlay={false} compact />
            <h3 className="section-title">{L(overview.story_title, lang)}</h3>
            <div className="prose"><p>{L(overview.story, lang)}</p></div>
            <PhotoGrid images={overview.images} className="small" />
            <Sources cites={overview.citations} />
            <nav className="overview-links" aria-label={t('relatedItems')}>
              {overview.item_ids.map(id => {
                const related = topic.items.find(it => it.id === id);
                return related && <button type="button" className="pill-button" key={id} onClick={() => { closeOverview(); onOpen(topic.id, id); }}>{L(related.label, lang)}</button>;
              })}
            </nav>
          </div>
        </Modal>
      )}
    </div>
  );
}

/* ===================================================================== panel tư liệu */
function ResourcePanel({ hall, topic, itemId, total, onOpen }: { hall: TopicsHall; topic: Topic | null; itemId?: string; total: number; onOpen: Open }) {
  const lang = useLang();
  const t = useT();
  const [tab, setTab] = useState<'rooms' | 'items' | 'photos'>('rooms');
  const ids = useTabs();
  const photos = useMemo(() => [...new Map(hall.topics.flatMap(x => x.items.flatMap(i => i.images)).map(im => [im.image_id, im])).values()], [hall]);
  return (
    <section className="panel" aria-label={t('resources')}>
      <h2 className="panel-title">{t('resources')}</h2>
      <Tabs label={t('resources')} ids={ids} value={tab} onChange={setTab} items={[
        { id: 'rooms', label: t('tabRooms') }, { id: 'items', label: `${t('tabItems')} (${total})` }, { id: 'photos', label: t('tabPhotos') },
      ]} />
      <div className="panel-body" role="tabpanel" id={ids.panelId} aria-labelledby={ids.tabId(tab)} tabIndex={-1} key={tab}>
        {tab === 'rooms' && <ol className="panel-list">
          <li><PanelRow no={0} year={t('outsideNorth')} title={t('introTitle')} current={!topic} onClick={() => onOpen(null)} /></li>
          {hall.topics.map(x => <li key={x.id}><PanelRow no={x.no} year={wide(ROOM_YEARS[x.id] ?? '')} title={L(x.short, lang)} current={x === topic} onClick={() => onOpen(x.id)} /></li>)}
        </ol>}
        {tab === 'items' && <ol className="panel-list">{hall.topics.flatMap(x => x.items.map(it => ({ x, it }))).map(({ x, it }, i) => (
          <li key={it.id}><PanelRow no={i + 1} year={t('roomNo', { x: x.no })} title={L(it.label, lang)} current={x === topic && it.id === itemId} onClick={() => onOpen(x.id, it.id)} /></li>
        ))}</ol>}
        {tab === 'photos' && <PhotoGrid images={photos} className="small" />}
      </div>
    </section>
  );
}
