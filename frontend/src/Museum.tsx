import { useCallback, useContext, useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent as RKeyboardEvent } from 'react';
import { AlertTriangle, ArrowLeft, BookOpen, ExternalLink, Image as ImageIcon, MessageSquare, Pause, Play } from 'lucide-react';
import NarrationBar, { AutoPlayContext } from './Narration';
import { EditorialNotice, Loading, Modal, PhotoGrid, Sources, toLb, useLoad } from './common';
import Lightbox from './Lightbox';
import type { ZoneId } from './data';
import { getAudio, speak, stopAll } from './audio';
import { narrators } from './guides';
import { tr, useLang, useT, ZONE_TEXT } from './i18n';
import { imgTitle, mergeCites, mgUrl, type MgImage, type MuseumZone, type Topic, type TopicItem, type TopicsHall } from './mg';
import { useAssistant } from './Assistant';
import { questionsByTopic, suggestedQuestions } from './suggestedQuestions';
import { ImmersiveShell, Overview, Paras, nextRail, useZoneNarration, type ImmersiveProps, type RailItem } from './Zones';
import { hallIntroParas, l3, roomGreetingText, roomIntroText, topicItemParas, topicItemText, topicOverviewText } from './narrationTexts';
import './museum-immersive.css';

export type MuseumProps = {
  onBack: () => void;
  onNext?: (id: ZoneId) => void;
  immersive: ImmersiveProps;
};

const narrator = narrators.museum;
type Route = { topic: string | null; item: string | null; intro: boolean };

/** Màu nhấn riêng của từng chủ đề: [màu chính, màu sáng]. */
const ACCENT: Record<number, [string, string]> = {
  1: ['#2f6f8f', '#8fc7e6'],
  2: ['#8a4b2a', '#f0b48a'],
  3: ['#9b2c2c', '#f3c46b'],
  4: ['#2f7a52', '#9fe0b9'],
};

/** #museum, #museum/gioi-thieu, #museum/topic-2, #museum/topic-2/choi-loa */
const parseRoute = (): Route => {
  const [, a = '', b = ''] = window.location.hash.replace(/^#/, '').split('?')[0].split('/');
  if (a === 'gioi-thieu') return { topic: null, item: null, intro: true };
  return { topic: a.startsWith('topic-') ? a : null, item: b || null, intro: false };
};
const routeHash = (r: Route) => (r.intro ? '#museum/gioi-thieu' : r.topic ? `#museum/${r.topic}${r.item ? `/${r.item}` : ''}` : '#museum');
const L = l3;

export default function MuseumTopics(props: MuseumProps) {
  const { data, error, retry } = useLoad<MuseumZone>('/api/zones/museum');
  const [route, setRoute] = useState<Route>(parseRoute);
  const routeRef = useRef(route);
  routeRef.current = route;

  useEffect(() => {
    const sync = () => {
      if (!window.location.hash.startsWith('#museum')) return;
      const next = parseRoute();
      if (routeRef.current.topic && next.topic !== routeRef.current.topic) stopAll();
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

  const hall = data?.topics ?? null;
  const topic = hall?.topics.find(t => t.id === route.topic) ?? null;
  const openTopic = (id: string) => { stopAll(); go({ topic: id, item: null, intro: false }); };
  if (hall && topic) {
    return <TopicView key={topic.id} {...props} hall={hall} topic={topic} itemId={route.item}
      onItem={id => go({ topic: topic.id, item: id, intro: false }, 'replace')}
      onTopic={openTopic} onHall={() => { stopAll(); go({ topic: null, item: null, intro: false }); }} />;
  }
  return <HallView {...props} hall={hall} error={error} retry={retry} intro={route.intro} pending={!!route.topic}
    onIntro={open => go({ topic: null, item: null, intro: open }, open ? 'push' : 'replace')} onTopic={openTopic} />;
}

/* ===================================================================== gian chính */
function HallView({ onBack, onNext, immersive, hall, error, retry, intro, pending, onIntro, onTopic }: MuseumProps & {
  hall: TopicsHall | null; error: string; retry: () => void; intro: boolean; pending: boolean;
  onIntro: (open: boolean) => void; onTopic: (id: string) => void;
}) {
  const lang = useLang();
  const t = useT();
  const [photos, setPhotos] = useState(false);
  const title = ZONE_TEXT.museum.title[lang];
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: title }), context: { zone_id: 'museum', item_id: intro && hall ? hall.intro.id : undefined },
    label: intro ? t('introTitle') : undefined, suggestions: suggestedQuestions.museum[lang] });

  // Bài thuyết minh của gian chính (lời chào của người hướng dẫn): tự phát một lần mỗi phiên, sau đó chỉ phát khi bấm.
  const greeting = roomGreetingText(lang);
  const narration = useZoneNarration('room-greeting', greeting, narrator.voice, false);
  const allowAutoPlay = useContext(AutoPlayContext);
  useEffect(() => {
    if (pending) return;
    // Chỉ đánh dấu "đã chào" khi thật sự phát: trước đây cờ được ghi cả khi đang tắt tiếng/chặn tự phát,
    // nên khách không bao giờ nghe bài giới thiệu nữa trong phiên đó.
    if (!allowAutoPlay || intro || getAudio().muted) return;
    const k = `tm-room-greeted-${lang}`;
    try { if (sessionStorage.getItem(k)) return; sessionStorage.setItem(k, '1'); } catch { /* không có sessionStorage: vẫn phát */ }
    void speak(`room-greeting|${lang}`, greeting, lang, narrator.voice);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang, pending, allowAutoPlay]);

  const hallPhotos = useMemo(() => {
    if (!hall) return [];
    const seen = new Set<string>();
    return [...hall.intro.images, ...hall.topics.flatMap(tp => (tp.cover ? [tp.cover] : []))]
      .filter(im => !seen.has(im.image_id) && !!seen.add(im.image_id));
  }, [hall]);
  const rail: RailItem[] = [
    { id: 'story', label: t('tabStories'), icon: <BookOpen aria-hidden="true" />, onClick: () => onIntro(true) },
    { id: 'photos', label: t('railPhotos'), icon: <ImageIcon aria-hidden="true" />, onClick: () => setPhotos(true) },
    ...nextRail('museum', lang, onBack, onNext),
  ];
  const introParas = hall ? hallIntroParas(hall, lang) : [];
  const closeIntro = () => { stopAll(); onIntro(false); };

  const overview = (
    <>
      <Overview zoneId="museum" narration={narration} />
      <section className="mi-topics" aria-label={t('fourTopics')}>
        <h2 className="mi-label">{t('fourTopics')}</h2>
        {!hall ? <Loading error={error} onRetry={retry} /> : (
          <div className="mi-topic-grid">
            {hall.topics.map(tp => (
              <button type="button" key={tp.id} className="mi-topic-card" onClick={() => onTopic(tp.id)}>
                <span className="mi-topic-no" aria-hidden="true">{tp.no}</span>
                <span className="mi-topic-text"><small>{L(tp.short, lang)}</small><strong>{L(tp.title, lang)}</strong></span>
              </button>
            ))}
          </div>
        )}
      </section>
    </>
  );

  return (
    <ImmersiveShell zoneId="museum" title={title} background="/museum-3d.png" className="mi-hall" kicker={`${t('bankNorth')} · ${t('galleryHall')}`}
      narration={narration} rail={rail} immersive={immersive} overview={overview}>
      {intro && hall && (
        <Modal title={t('tabStories')} icon={<BookOpen />} onClose={closeIntro} wide className="zi-panel mi-panel">
          <article className="zi-reader" key={lang}>
            <p className="story-kicker">{title.toUpperCase()}</p>
            <h3>{t('introTitle')}</h3>
            <EditorialNotice zone="museum" />
            <Paras paras={introParas} id={`intro-${lang}`} />
            <h4 className="panel-h2"><ImageIcon size={16} aria-hidden="true" /> {t('archivePhotos')}</h4>
            <PhotoGrid images={hall.intro.images} className="small" />
            <Sources cites={hall.intro.citations} />
            {lang !== 'vi' && <p className="tr-note">{t('translationNote')}</p>}
            <NarrationBar id="room-intro" text={roomIntroText(hall, lang)} voiceId={narrator.voice} autoPlay={false} />
          </article>
        </Modal>
      )}
      {photos && (
        <Modal title={t('railPhotos')} icon={<ImageIcon />} onClose={() => setPhotos(false)} wide className="zi-panel mi-panel">
          <p className="mi-panel-note">{t('hallPhotosNote')}</p>
          {hall ? <PhotoGrid images={hallPhotos} /> : <Loading error={error} onRetry={retry} />}
        </Modal>
      )}
    </ImmersiveShell>
  );
}

/* ===================================================================== bên trong một chủ đề */
function TopicView({ immersive, hall, topic, itemId, onItem, onTopic, onHall }: MuseumProps & {
  hall: TopicsHall; topic: Topic; itemId: string | null; onItem: (id: string) => void; onTopic: (id: string) => void; onHall: () => void;
}) {
  const lang = useLang();
  const t = useT();
  const items = topic.items;
  const cur: TopicItem = items.find(i => i.id === itemId) ?? items[0];
  const idx = items.indexOf(cur);
  const label = (x: TopicItem) => L(x.label, lang);
  const short = L(topic.short, lang);
  const paras = topicItemParas(cur, lang);
  const overview = topic.overview;
  const [overviewOpen, setOverviewOpen] = useState(false);
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: label(cur) }), context: { zone_id: 'museum', topic_id: topic.id, item_id: cur.id }, label: label(cur),
    suggestions: questionsByTopic[topic.id]?.[lang] ?? suggestedQuestions.museum[lang] });
  // Câu chuyện hiện vật: tự phát khi chọn hiện vật (như thanh thuyết minh trước đây); câu chuyện chủ đề chỉ phát khi bấm.
  const story = useZoneNarration(`topic-${cur.id}`, topicItemText(cur, lang), narrator.voice);
  const topicStory = useZoneNarration(`overview-${topic.id}`, topicOverviewText(topic, lang), narrator.voice, false);

  // Hỏi đáp: đặt câu hỏi thì lịch sử mở thành lớp phủ trên thẻ câu chuyện; "Quay lại hiện vật" (hoặc Esc) thu lại.
  const { talks, busy } = immersive.chat;
  const asked = talks.filter(x => x.role === 'user').length;
  const [chatOpen, setChatOpen] = useState(false);
  const prevAsked = useRef(asked);
  useEffect(() => {
    if (asked > prevAsked.current || busy) setChatOpen(true);
    if (asked === 0) setChatOpen(false);
    prevAsked.current = asked;
  }, [asked, busy]);
  const focusAsk = () => document.querySelector<HTMLInputElement>('.mi-ask .chat-form2 input')?.focus();
  const closeChat = () => { setChatOpen(false); document.querySelector<HTMLButtonElement>('.mi-row[aria-current="true"]')?.focus(); };

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.defaultPrevented || document.querySelector('dialog[open]')) return;
      const tag = (e.target as HTMLElement)?.tagName;
      if (chatOpen) { closeChat(); return; }
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      onHall();
    };
    window.addEventListener('keydown', k);
    return () => window.removeEventListener('keydown', k);
  });

  const [fx, fy, fs] = topic.focus;
  const backdrop = topic.scene
    ? <img className="mi-bg-img" src={topic.scene.src} alt="" />
    // Chủ đề chưa có ảnh riêng: vùng tương ứng của ảnh phòng trưng bày (ảnh nhỏ, nên luôn làm mờ).
    : <img className="mi-bg-img" src={hall.background} alt="" style={{ objectPosition: `${fx}% ${fy}%`, transform: `scale(${(fs * 1.04).toFixed(3)})`, transformOrigin: `${fx}% ${fy}%` }} />;
  const [acc, accL] = ACCENT[topic.no] ?? ACCENT[1];
  const style = { '--acc': acc, '--acc-l': accL } as CSSProperties;

  const tabs = useRef<HTMLDivElement>(null);
  const tabKeys = (e: RKeyboardEvent) => {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
    e.preventDefault();
    const n = hall.topics.length;
    const k = hall.topics.findIndex(x => x.id === topic.id);
    const next = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (k + (e.key === 'ArrowRight' ? 1 : -1) + n) % n;
    onTopic(hall.topics[next].id);
  };
  useEffect(() => {
    // tab đang chọn luôn nằm trong vùng nhìn thấy (điện thoại cuộn ngang)
    tabs.current?.querySelector<HTMLElement>('[aria-selected="true"]')?.scrollIntoView?.({ inline: 'nearest', block: 'nearest' });
  }, [topic.id]);

  const sub = (it: TopicItem) => (it.images.length ? t('photoCount', { x: it.images.length }) : it.needs_source ? t('sourcePending') : t('noPhotoYet'));
  const closeOverview = () => { stopAll(); setOverviewOpen(false); };

  const stage = (
    <>
      <div className="mi-tabs" role="tablist" aria-label={t('topicsNav')} ref={tabs} onKeyDown={tabKeys}>
        {hall.topics.map(tp => {
          const on = tp.id === topic.id;
          return (
            <button type="button" role="tab" key={tp.id} className="mi-tab" aria-selected={on} tabIndex={on ? 0 : -1}
              onClick={() => { if (!on) onTopic(tp.id); }}>
              <b aria-hidden="true">{tp.no}</b><span>{L(tp.short, lang)}</span>
            </button>
          );
        })}
      </div>

      <section className="mi-side" aria-label={L(topic.title, lang)}>
        <div className="mi-head">
          <span className="mi-num" aria-hidden="true">{String(topic.no).padStart(2, '0')}</span>
          <div><small>{t('topicOfN', { a: topic.no, b: hall.topics.length })}</small><h2>{L(topic.title, lang)}</h2></div>
        </div>
        {overview && (
          <div className="mi-story">
            <p>{L(overview.intro, lang)}</p>
            <div className="mi-story-actions">
              <button type="button" className="mi-listen" onClick={topicStory.onListen} disabled={!topicStory.onListen} aria-pressed={topicStory.listening}>
                {topicStory.listening ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}{t(topicStory.listening ? 'pause' : 'listenTopicStory')}
              </button>
              <button type="button" className="mi-story-more" aria-haspopup="dialog" aria-label={t('topicOverview')} title={t('topicOverview')}
                onClick={() => { stopAll(); setOverviewOpen(true); }}>
                <BookOpen aria-hidden="true" />
              </button>
            </div>
          </div>
        )}
        <h3 className="mi-label">{t('exhibits')} ({items.length})</h3>
        <nav className="mi-list" aria-label={t('itemsOfTopic')}>
          {items.map((it, k) => {
            const th = it.images[0];
            return (
              <button type="button" key={it.id} className="mi-row" aria-current={it.id === cur.id} onClick={() => onItem(it.id)}>
                <span className="mi-thumb" aria-hidden="true" style={th ? { backgroundImage: `url(${mgUrl(th.thumb_url)})` } : undefined}>{!th && k + 1}</span>
                <span className="mi-row-text"><b>{label(it)}</b><i>{sub(it)}</i></span>
              </button>
            );
          })}
        </nav>
      </section>

      <ItemCard key={`${cur.id}-${lang}`} item={cur} index={idx} total={items.length} short={short} paras={paras}
        story={story} onAsk={focusAsk} hidden={chatOpen} />

      {chatOpen
        ? <button type="button" className="mi-chat-back" onClick={closeChat}><ArrowLeft aria-hidden="true" />{t('backToExhibit')}</button>
        : asked > 0 && <button type="button" className="mi-show-chat" onClick={() => setChatOpen(true)}><MessageSquare aria-hidden="true" />{t('showChat', { x: asked })}</button>}
    </>
  );

  return (
    <ImmersiveShell zoneId="museum" title={ZONE_TEXT.museum.title[lang]} kicker={t('insideHall')} className="mi-topic" style={style}
      data={{ 'data-topic': topic.id }} backdrop={backdrop} narration={story} immersive={immersive} stage={stage}
      tools={{ onMap: onHall, mapLabel: { short: t('mainHall'), long: t('backRoom') } }} talking={chatOpen} chatClass="mi-ask">
      {overview && overviewOpen && (
        <Modal title={t('topicOverview')} icon={<BookOpen size={22} aria-hidden="true" />} onClose={closeOverview} className="zi-panel mi-panel">
          <div className="mi-overview-content">
            <div className="exhibit-text"><p>{L(overview.intro, lang)}</p></div>
            <NarrationBar id={`overview-${topic.id}`} text={topicOverviewText(topic, lang)} voiceId={narrator.voice} autoPlay={false} compact />
            <h3 className="panel-h2">{L(overview.story_title, lang)}</h3>
            <div className="exhibit-text"><p>{L(overview.story, lang)}</p></div>
            <PhotoGrid images={overview.images} className="small" />
            <Sources cites={overview.citations} />
            <nav className="mi-related" aria-label={t('relatedItems')}>
              {overview.item_ids.map(id => {
                const related = items.find(it => it.id === id);
                return related && (
                  <button type="button" className="visit-action" key={id} onClick={() => { closeOverview(); onItem(id); }}>{label(related)}</button>
                );
              })}
            </nav>
          </div>
        </Modal>
      )}
    </ImmersiveShell>
  );
}

/** Thẻ câu chuyện của hiện vật: ảnh tư liệu, tiêu đề, đoạn văn (cuộn trong thẻ), nguồn, nghe và hỏi. */
function ItemCard({ item, index, total, short, paras, story, onAsk, hidden }: {
  item: TopicItem; index: number; total: number; short: string; paras: string[];
  story: { listening: boolean; onListen?: () => void }; onAsk: () => void; hidden: boolean;
}) {
  const lang = useLang();
  const t = useT();
  const [shown, setShown] = useState(0);
  const [lb, setLb] = useState<number | null>(null);
  const [more, setMore] = useState(false);
  const moreRef = useRef<HTMLDivElement>(null);
  const ims = item.images;
  const main: MgImage | undefined = ims[shown] ?? ims[0];
  const cites = mergeCites(item.citations, lang);
  const label = L(item.label, lang);
  const toggleMore = () => setMore(v => !v);
  useEffect(() => { if (more) moreRef.current?.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' }); }, [more]);
  const links = !!item.links.length && (
    <ul className="mi-links">
      {item.links.map(l => (
        <li key={l.source_id}><a href={l.url} target="_blank" rel="noreferrer"><ExternalLink size={14} aria-hidden="true" /> {t('photoAtSource')}: <span>{l.publisher}</span></a></li>
      ))}
    </ul>
  );

  return (
    <aside className="mi-card" aria-label={label} aria-hidden={hidden || undefined} {...(hidden ? { inert: '' } : {})}>
      <div className={`mi-media${ims.length ? '' : ' is-empty'}`}>
        {main ? (
          <>
            <button type="button" className="mi-main-im" onClick={() => setLb(ims.indexOf(main))} aria-label={`${t('enlarge')}: ${imgTitle(main, lang)}`}>
              <img src={mgUrl(main.medium_url ?? main.image_url)} alt={imgTitle(main, lang)} />
              <span className="mi-cap" aria-hidden="true">{imgTitle(main, lang)}</span>
            </button>
            {ims.length > 1 && (
              <div className="mi-strip">
                {ims.slice(0, 3).map((im, k) => (k === 2 && ims.length > 3
                  ? <button type="button" key="more" className="mi-more-im" onClick={() => setLb(2)} aria-label={`${t('enlarge')}: ${t('morePhotos', { x: ims.length - 2 })}`}>{t('morePhotos', { x: ims.length - 2 })}</button>
                  : <button type="button" key={im.image_id} className={im === main ? 'on' : undefined} aria-pressed={im === main} onClick={() => setShown(k)} aria-label={imgTitle(im, lang)}>
                    <img src={mgUrl(im.thumb_url)} alt="" loading="lazy" />
                  </button>))}
              </div>
            )}
          </>
        ) : (
          <div className="mi-none"><p>{t('noArchivePhoto')}</p>{links}</div>
        )}
      </div>
      <div className="mi-card-body">
        <p className="mi-kicker">{t('exhibitOf', { a: index + 1, b: total })} · {short}</p>
        <h2>{label}</h2>
        <div className="mi-text exhibit-text" tabIndex={0}>
          {paras.map((p, i) => <p key={i}>{p}</p>)}
          {!!ims.length && links}
          <p className="tr-note">{t('illustration')}{lang !== 'vi' ? ` ${t('translationNote')}` : ''}</p>
          {more && (
            <div className="mi-more-src" ref={moreRef}>
              {item.needs_source && <p className="mi-needs" role="note"><AlertTriangle size={15} aria-hidden="true" /> {L(item.needs_note, lang) || t('needsSourceLong')}</p>}
              <Sources cites={item.citations} />
            </div>
          )}
        </div>
      </div>
      <div className="mi-foot">
        <div className="mi-chips">
          {cites[0] && <button type="button" className="mi-src" onClick={toggleMore} aria-expanded={more} title={cites[0].cite.source_title}>{cites[0].label}</button>}
          {cites.length > 1 && <button type="button" className="mi-src" onClick={toggleMore} aria-expanded={more}>{t('moreSources', { x: cites.length - 1 })}</button>}
          {item.needs_source && <button type="button" className="mi-warn" onClick={toggleMore} aria-expanded={more}>{t('partlyUnsourced')}</button>}
        </div>
        <div className="mi-btns">
          <button type="button" className="mi-btn mi-play" onClick={story.onListen} disabled={!story.onListen} aria-pressed={story.listening}>
            {story.listening ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}{t(story.listening ? 'pause' : 'listenStory')}
          </button>
          <button type="button" className="mi-btn ghost" onClick={onAsk}><MessageSquare aria-hidden="true" />{t('askExhibit')}</button>
        </div>
      </div>
      {lb !== null && <Lightbox items={toLb(ims, lang)} index={lb} onIndex={setLb} onClose={() => setLb(null)} />}
    </aside>
  );
}
