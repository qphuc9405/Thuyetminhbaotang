import { useContext, useEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { ArrowLeftCircle, BookOpen, CalendarDays, ChevronDown, ChevronRight, ChevronUp, ExternalLink, Image as ImageIcon, Map as MapIcon, Play, ArrowRightCircle, Pause } from 'lucide-react';
import NarrationBar, { AutoPlayContext, useAudio } from './Narration';
import { EditorialNotice, Loading, Modal, PhotoGrid, Sources, imageMeta, useLoad } from './common';
import { nextZoneId, type ZoneId } from './data';
import { getAudio, speak, toggle } from './audio';
import { narrators, type Narrator } from './guides';
import { pick, tr, useLang, useT, ZONE_TEXT, type Key, type Lang } from './i18n';
import { mgUrl, type Citation, type MgImage, type PlaceZone, type StoryZone } from './mg';
import { useAssistant } from './Assistant';
import { suggestedQuestions } from './suggestedQuestions';
import ChatDock, { type ChatDockProps } from './ChatDock';
import Lightbox from './Lightbox';
import { zones } from './data';
import { eventParas, eventTitle, placeParas, placeText, placeTitle, storyParas, storyTitle, titledText, zoneIntroText } from './narrationTexts';
import './immersive.css';

/** Phần App cung cấp cho trang khu dạng "trợ lý ảo toàn màn hình": hàng nút góc phải và các props của khung chat. */
export type ImmersiveProps = {
  /** `onMap`/`mapLabel`: thay nút "Bản đồ" (ví dụ "Gian chính" bên trong một chủ đề của Nhà trưng bày). */
  tools: (o: { onListen?: () => void; listening: boolean; onMap?: () => void; mapLabel?: { short: string; long: string } }) => ReactNode;
  chat: Omit<ChatDockProps, 'variant' | 'intro'>;
};
type Common = { onBack: () => void; onNext?: (id: ZoneId) => void; immersive: ImmersiveProps };
type Item = { key: string; kicker: string; title: string; paras: string[]; cites: Citation[]; image?: MgImage; translated: boolean };
type Panel = 'stories' | 'timeline' | 'photos' | 'history';

const BANK: Record<ZoneId, Key> = { bridge: 'bankRiver', flag: 'bankNorth', museum: 'bankNorth', union: 'bankNorth', monument: 'bankSouth' };

/** 2–3 câu đầu của đoạn tổng quan (ZONE_TEXT), cắt đúng ranh giới câu, giữ nguyên văn.
 *  Trả [2 câu đầu, câu thứ 3 nếu còn ngắn] để điện thoại có thể chỉ hiện 2 câu. */
export function overviewOf(text: string, lang: Lang): [string, string] {
  const sentences = lang === 'zh'
    ? text.split(/(?<=[。！？])/).filter(Boolean)
    : text.split(/(?<=[.!?…])\s+(?=[\p{Lu}"“(])/u);
  const sep = lang === 'zh' ? '' : ' ';
  const head = sentences.slice(0, 2).join(sep).trim();
  const third = sentences[2] && head.length + sentences[2].length <= (lang === 'zh' ? 120 : 320) ? sep + sentences[2] : '';
  return [head, third];
}

/** Đoạn văn có giới hạn: mặc định 2 đoạn, bấm "Đọc tiếp" để mở hết. */
export function Paras({ paras, id }: { paras: string[]; id: string }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const shown = open ? paras : paras.slice(0, 2);
  return (
    <>
      <div className="exhibit-text" key={id}>{shown.map((p, i) => <p key={i}>{p}</p>)}</div>
      {paras.length > 2 && (
        <button type="button" className="read-more" onClick={() => setOpen(v => !v)} aria-expanded={open}>
          {open ? <><ChevronUp size={16} /> {t('readLess')}</> : <><ChevronDown size={16} /> {t('readMore')}</>}
        </button>
      )}
    </>
  );
}

/** Thuyết minh của khu: tự phát khi vào khu (như NarrationBar trước đây) và nút Nghe / tạm dừng dùng cùng khoá.
 *  `autoPlay = false`: chỉ phát khi khách bấm. */
export function useZoneNarration(id: string, text: string, voice: string, autoPlay = true) {
  const lang = useLang();
  const audio = useAudio();
  const allowAutoPlay = useContext(AutoPlayContext);
  const key = `${id}|${lang}`;
  useEffect(() => {
    if (autoPlay && allowAutoPlay && text && !getAudio().muted) void speak(key, text, lang, voice);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, text]);
  const listening = audio.key === key && (audio.status === 'playing' || audio.status === 'loading');
  return { listening, onListen: text ? () => toggle(key, text, lang, voice) : undefined };
}

/** Nhân vật hướng dẫn đứng cạnh cột chat: trang trí (alt=""), mấp máy môi khi đang thuyết minh. */
export function GuideFigure({ narrator }: { narrator: Narrator }) {
  const a = useAudio();
  const speaking = a.status === 'playing';
  const style = { '--mouth-x': narrator.mouthX, '--mouth-y': narrator.mouthY } as CSSProperties;
  return (
    <div className={`zi-guide soldier-guide ${speaking ? 'is-speaking has-speech-boundary' : ''} ${speaking && a.level > 0.3 ? 'mouth-open' : ''}`}
      data-narrator={narrator.id} style={style} aria-hidden="true">
      <span className="soldier-sprite">
        <img className="soldier-pose" src={narrator.present} alt="" />
        <img className="soldier-mouth" src={narrator.speaking} alt="" />
      </span>
    </div>
  );
}

export type RailItem = { id: string; label: string; aria?: string; icon: ReactNode; onClick: () => void; only?: 'desk' | 'mob' };

/** Khung trang chung (4 khu và Nhà trưng bày): nền, biển tên, hàng nút, thanh bên, nhân vật và cột chat.
 *  Nhà trưng bày dùng thêm: `kicker` (dòng nhỏ trên biển tên), `backdrop` (nền tự dựng), `stage` (nội dung đặt trước cột chat),
 *  `tools` (đổi nút bản đồ), `className` / `style` / `talking` cho phần tử gốc, và có thể bỏ `rail`. */
export function ImmersiveShell({ zoneId, title, background, soft = false, narration, rail, overview, immersive, children,
  kicker, backdrop, stage, tools, className, style, talking: talkingProp, chatClass, data }: {
  zoneId: ZoneId; title: string; background?: string; soft?: boolean;
  narration: { listening: boolean; onListen?: () => void }; rail?: RailItem[]; overview?: ReactNode; immersive: ImmersiveProps; children?: ReactNode;
  kicker?: string; backdrop?: ReactNode; stage?: ReactNode; tools?: { onMap?: () => void; mapLabel?: { short: string; long: string } };
  className?: string; style?: CSSProperties; talking?: boolean; chatClass?: string; data?: Record<string, string | undefined>;
}) {
  const t = useT();
  const talking = talkingProp ?? immersive.chat.talks.length > 0;
  return (
    <main className={`zone-immersive${className ? ` ${className}` : ''}`} data-room={zoneId} data-talking={talking || undefined} style={style} {...data}>
      <div className="zi-bg" aria-hidden="true">{backdrop ?? <img className={soft ? 'soft' : ''} src={background} alt="" key={background} />}</div>
      <div className="zi-shade" aria-hidden="true" />
      <header className="zi-badge"><small>{kicker ?? t(BANK[zoneId])}</small><h1>{title}</h1></header>
      <div className="zi-tools">{immersive.tools({ ...narration, ...tools })}</div>
      {rail && <nav className="zi-rail" aria-label={t('zoneMenu')}>
        {rail.map(r => (
          <button key={r.id} type="button" className={r.only ? `zi-only-${r.only}` : undefined} onClick={r.onClick}
            aria-label={r.aria} aria-haspopup={r.id === 'next' || r.id === 'map' ? undefined : 'dialog'}>
            {r.icon}<span>{r.label}</span>
          </button>
        ))}
      </nav>}
      <GuideFigure narrator={narrators[zoneId]} />
      {stage}
      <div className={`zi-chat${chatClass ? ` ${chatClass}` : ''}`}>
        <ChatDock {...immersive.chat} variant="immersive" intro={overview} />
      </div>
      {children}
    </main>
  );
}

/** Khung tổng quan: chỉ 2–3 câu đầu của mô tả khu và nút nghe thuyết minh. */
export function Overview({ zoneId, narration, error }: { zoneId: ZoneId; narration: { listening: boolean; onListen?: () => void }; error?: ReactNode }) {
  const t = useT();
  const lang = useLang();
  return (
    <section className="zi-overview" aria-label={ZONE_TEXT[zoneId].title[lang]}>
      {(() => { const [head, third] = overviewOf(ZONE_TEXT[zoneId].description[lang], lang);
        return <p>{head}{third && <span className="zi-ov-extra">{third}</span>}</p>; })()}
      {error}
      <button type="button" className="zi-listen" onClick={narration.onListen} disabled={!narration.onListen} aria-pressed={narration.listening}>
        {narration.listening ? <Pause aria-hidden="true" /> : <Play aria-hidden="true" />}{t(narration.listening ? 'pause' : 'listenZone')}
      </button>
    </section>
  );
}

/** Nút "Điểm tiếp theo" (lộ trình museum → flag → bridge → union → monument); điểm cuối thì về bản đồ. */
export function nextRail(zoneId: ZoneId, lang: Lang, onBack: () => void, onNext?: (id: ZoneId) => void): RailItem[] {
  const next = nextZoneId(zoneId);
  if (!next || !onNext) return [{ id: 'map', label: tr(lang, 'railBackMap'), icon: <ArrowLeftCircle aria-hidden="true" />, onClick: onBack }];
  const name = ZONE_TEXT[next].title[lang];
  return [
    { id: 'next', label: tr(lang, 'nextShort', { x: name }), aria: tr(lang, 'nextStop', { x: name }), icon: <ArrowRightCircle aria-hidden="true" />, onClick: () => onNext(next), only: 'desk' },
    { id: 'map', label: tr(lang, 'toolMap'), icon: <MapIcon aria-hidden="true" />, onClick: onBack, only: 'mob' },
  ];
}

/* ------------------------------------------------------------------ CẦU / KỲ ĐÀI: câu chuyện */
export function StoryZoneView(p: Common & { zoneId: 'bridge' | 'flag'; background: string }) {
  const lang = useLang();
  const t = useT();
  const narrator = narrators[p.zoneId];
  const title = ZONE_TEXT[p.zoneId].title[lang];
  const { data, error, retry } = useLoad<StoryZone>(`/api/zones/${p.zoneId}`);
  const [panel, setPanel] = useState<Panel | null>(null);
  const [sel, setSel] = useState<string>('');
  const [lb, setLb] = useState(false);
  const reader = useRef<HTMLElement>(null);
  const imgById = useMemo(() => new Map((data?.images ?? []).map(i => [i.image_id, i])), [data]);
  const stories: Item[] = useMemo(() => (data?.stories ?? []).map(a => ({
    key: a.id, kicker: a.period, title: storyTitle(a, lang), paras: storyParas(a, lang), cites: a.citations,
    image: a.image_ids.map(id => imgById.get(id)).find(Boolean) ?? data?.images[0], translated: lang !== 'vi',
  })), [data, imgById, lang]);
  const events: Item[] = useMemo(() => (data?.events ?? []).map(e => ({
    key: e.event_id, kicker: e.date_label, title: eventTitle(e, lang), paras: eventParas(e, lang),
    cites: [{ source_id: e.source_id, source_title: e.source_title, source_type: e.source_id === 'SRC001' ? 'BOOK' : 'OTHER', printed_page: e.printed_page, provision: null, verified_anchor: true }],
    translated: lang !== 'vi',
  })), [data, lang]);
  const all = [...stories, ...events];
  const cur = all.find(x => x.key === sel) ?? stories[0];
  const intro = t(p.zoneId === 'bridge' ? 'bridgeIntro' : 'flagIntro');
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: title }), context: { zone_id: p.zoneId, item_id: cur?.key }, label: cur?.title,
    suggestions: suggestedQuestions[p.zoneId][lang] });
  // Khung tổng quan và lúc vào khu: bài giới thiệu của khu (zoneIntros.ts). Câu chuyện được chọn tự phát trong bảng chi tiết.
  const narration = useZoneNarration(`intro-${p.zoneId}`, zoneIntroText(p.zoneId, lang), narrator.voice);
  const choose = (key: string) => { setSel(key); reader.current?.scrollIntoView?.({ block: 'start' }); };
  const rail: RailItem[] = [
    { id: 'stories', label: t('tabStories'), icon: <BookOpen aria-hidden="true" />, onClick: () => setPanel('stories') },
    { id: 'timeline', label: t('tabTimeline'), icon: <CalendarDays aria-hidden="true" />, onClick: () => setPanel('timeline') },
    { id: 'photos', label: t('railPhotos'), icon: <ImageIcon aria-hidden="true" />, onClick: () => setPanel('photos') },
    ...nextRail(p.zoneId, lang, p.onBack, p.onNext),
  ];
  const panelTitle = panel === 'timeline' ? t('tabTimeline') : panel === 'photos' ? t('railPhotos') : t('tabStories');
  const panelIcon = panel === 'timeline' ? <CalendarDays /> : panel === 'photos' ? <ImageIcon /> : <BookOpen />;

  return (
    <ImmersiveShell zoneId={p.zoneId} title={title} background={p.background} narration={narration} rail={rail} immersive={p.immersive}
      overview={<Overview zoneId={p.zoneId} narration={narration} error={error ? <Loading error={error} onRetry={retry} /> : undefined} />}>
      {panel && <Modal title={panelTitle} icon={panelIcon} onClose={() => setPanel(null)} wide className="zi-panel">
        {!data ? <Loading error={error} onRetry={retry} /> : panel === 'photos' ? <PhotoGrid images={data.images} /> : (
          <div className="zi-panel-grid">
            {cur && <article className="zi-reader" ref={reader} key={`${cur.key}-${lang}`}>
              {cur.image && <figure className="zi-figure"><button type="button" onClick={() => setLb(true)} aria-label={t('enlarge')}><img src={mgUrl(cur.image.medium_url ?? cur.image.image_url)} alt={cur.image.title} /></button><figcaption><span>{cur.image.title}</span><small>{cur.image.caption}</small></figcaption></figure>}
              <p className="story-kicker">{title.toUpperCase()} · {cur.kicker}</p>
              <h3>{cur.title}</h3>
              <p className="story-intro">{intro}</p>
              <Paras paras={cur.paras} id={cur.key} />
              <Sources cites={cur.cites} />
              <EditorialNotice zone={p.zoneId} />
              {cur.translated && <p className="tr-note">{t('translationNote')}</p>}
              <NarrationBar id={`${p.zoneId}-${cur.key}`} text={titledText(cur.title, cur.paras)} voiceId={narrator.voice} autoPlay={!!sel} />
            </article>}
            {panel === 'stories'
              ? <nav className="zi-list" aria-label={t('tabStories')}>{stories.map((s, i) => (
                <button type="button" key={s.key} aria-current={cur?.key === s.key} className={`story-card ${cur?.key === s.key ? 'chosen' : ''}`} onClick={() => choose(s.key)}>
                  <span className="story-index">0{i + 1}</span><span><small>{s.kicker}</small><strong>{s.title}</strong></span><ChevronRight size={18} aria-hidden="true" />
                </button>
              ))}</nav>
              : <ol className="zone-timeline zi-list" aria-label={t('tabTimeline')}>{events.map(e => (
                <li key={e.key}><button type="button" aria-current={cur?.key === e.key} className={cur?.key === e.key ? 'chosen' : ''} onClick={() => choose(e.key)}><b>{e.kicker}</b><span>{e.title}</span></button></li>
              ))}</ol>}
          </div>
        )}
      </Modal>}
      {lb && cur?.image && <Lightbox items={[{ src: mgUrl(cur.image.image_url), title: cur.image.title_en && lang === 'en' ? cur.image.title_en : cur.image.title_zh && lang === 'zh' ? cur.image.title_zh : cur.image.title, caption: cur.image.caption, meta: imageMeta(cur.image) }]} index={0} onIndex={() => {}} onClose={() => setLb(false)} />}
    </ImmersiveShell>
  );
}

/* ------------------------------------------------------------------ TƯỢNG ĐÀI / NHÀ LIÊN HỢP: ảnh + lịch sử hình thành */
export function PlaceView(p: Common & { zoneId: 'monument' | 'union' }) {
  const lang = useLang();
  const t = useT();
  const narrator = narrators[p.zoneId];
  const { data, error, retry } = useLoad<PlaceZone>(`/api/zones/${p.zoneId}`);
  const [panel, setPanel] = useState<Panel | null>(null);
  // Biển tên và ô hỏi dùng tên khu thống nhất với bản đồ (ZONE_TEXT); panel lịch sử giữ tiêu đề của kho tư liệu.
  const title = ZONE_TEXT[p.zoneId].title[lang];
  const docTitle = data ? placeTitle(data, lang) : title;
  const subtitle = data ? pick(data.subtitle_i18n, lang) ?? data.subtitle : '';
  const paras = data ? placeParas(data, lang) : [];
  const placeNarration = data ? placeText(data, lang) : '';
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: title }), context: { zone_id: p.zoneId }, suggestions: suggestedQuestions[p.zoneId][lang] });
  const narration = useZoneNarration(`intro-${p.zoneId}`, zoneIntroText(p.zoneId, lang), narrator.voice);
  // Ảnh nền mặc định của khu (data.ts); Nhà Liên hợp mới có ảnh 500px nên làm mờ nhẹ.
  const background = zones.find(z => z.id === p.zoneId)!.image;
  const rail: RailItem[] = [
    { id: 'history', label: t('history'), icon: <BookOpen aria-hidden="true" />, onClick: () => setPanel('history') },
    { id: 'photos', label: t('railPhotos'), icon: <ImageIcon aria-hidden="true" />, onClick: () => setPanel('photos') },
    ...nextRail(p.zoneId, lang, p.onBack, p.onNext),
  ];
  return (
    <ImmersiveShell zoneId={p.zoneId} title={title} background={background} soft={p.zoneId === 'union'} narration={narration} rail={rail} immersive={p.immersive}
      overview={<Overview zoneId={p.zoneId} narration={narration} error={error ? <Loading error={error} onRetry={retry} /> : undefined} />}>
      {panel && <Modal title={panel === 'photos' ? t('railPhotos') : t('history')} icon={panel === 'photos' ? <ImageIcon /> : <BookOpen />} onClose={() => setPanel(null)} wide className="zi-panel">
        {!data ? <Loading error={error} onRetry={retry} /> : panel === 'photos' ? (
          <div className="zi-place-photos">{data.local_images.map(x => (
            <figure key={x.url}><img src={x.url} alt={x.title} /><figcaption>{x.title}<small>{x.credit}</small></figcaption></figure>
          ))}</div>
        ) : (
          <article className="zi-reader" key={lang}>
            <p className="story-kicker">{subtitle}</p>
            <h3>{docTitle}</h3>
            <Paras paras={paras} id={`${p.zoneId}-${lang}`} />
            <Sources cites={data.citations} />
            <EditorialNotice zone={p.zoneId} />
            <p className="place-note"><ExternalLink size={13} aria-hidden="true" /> {t('placeNote')}{lang !== 'vi' ? ` ${t('translationNote')}` : ''}</p>
            <NarrationBar id={`place-${p.zoneId}`} text={placeNarration} voiceId={narrator.voice} autoPlay={false} />
          </article>
        )}
      </Modal>}
    </ImmersiveShell>
  );
}
