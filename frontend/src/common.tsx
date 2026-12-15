import { useEffect, useMemo, useState, type ReactNode } from 'react';
import VisitDialog from './VisitDialog';
import { ArrowLeft, ArrowRight, BookOpen, ChevronRight, Home, Images, Maximize2, X } from 'lucide-react';
import Lightbox, { type LbItem } from './Lightbox';
import NarrationBar from './Narration';
import { type Entry } from './visitPortalApi';
import { stopAll } from './audio';
import { cleanPeriod, cleanProvision, imgTitle, isDebug, mergeCites, mgGet, mgUrl, type Anecdote, type Citation, type MgImage } from './mg';
import { pick, useLang, useT, ZONE_TEXT } from './i18n';
import { anecdoteText } from './narrationTexts';
import { nextZoneId, tourOrder, zones, type ZoneId } from './data';

export function Breadcrumb({ items, onHome }: { items: string[]; onHome: () => void }) {
  const t = useT();
  return (
    <nav className="zone-crumb" aria-label={t('crumbs')}>
      <button type="button" className="visit-action" onClick={onHome}><Home /> {t('map')}</button>
      {items.map((x, i) => <span key={i}> / <span aria-current={i === items.length - 1 ? 'page' : undefined}>{x}</span></span>)}
    </nav>
  );
}

export function VisitHeader({ items, onHome, tools, back }: {
  items: string[]; onHome: () => void; tools: ReactNode; back?: { onClick: () => void; label: string };
}) {
  const t = useT();
  // Điện thoại (≤ 600px): một dòng gồm ← | tên khu vực | ngôn ngữ | ⋯ (CSS ẩn logo, breadcrumb và chữ của nút quay lại).
  return (
    <header className={`zone-header${back ? ' has-back' : ''}`}>
      <div className="zone-brand"><span className="zone-logo">{t('brand')}</span><Breadcrumb items={items} onHome={onHome} /></div>
      {items[0] && <p className="zone-header-title" aria-hidden="true">{items[0]}</p>}
      {tools}
      {back && <div className="zone-header-back"><BackButton onClick={back.onClick} label={back.label} /></div>}
    </header>
  );
}

export function Sources({ cites }: { cites: Citation[] }) {
  const t = useT();
  const lang = useLang();
  const debug = isDebug();
  if (!cites.length) return null;
  return (
    <p className="zone-sources">
      <BookOpen size={18} aria-hidden="true" />
      <span>
        <strong>{t('sourcesFull')}: </strong>
        {mergeCites(cites, lang).map(({ label, cite: c, all }, i) => {
          const text = debug ? `${label} [${all.map(x => [x.source_id, x.provision].filter(Boolean).join(' · ')).join('; ')}]` : label;
          return <span key={i}>{i ? ' · ' : ''}{c.url ? <a href={c.url} target="_blank" rel="noreferrer" title={c.source_title}>{text}</a> : <span title={c.source_title}>{text}</span>}</span>;
        })}
      </span>
    </p>
  );
}

/** Thẻ "Điểm tiếp theo" ở cuối mỗi trang khu vực, theo lộ trình gợi ý. */
export function NextStop({ zoneId, onGo }: { zoneId: ZoneId; onGo?: (id: ZoneId) => void }) {
  const t = useT();
  const lang = useLang();
  const next = nextZoneId(zoneId);
  if (!next || !onGo) return null;
  const zone = zones.find(z => z.id === next);
  return (
    <button type="button" className="next-stop" onClick={() => onGo(next)}>
      {zone && <img src={zone.image} alt="" />}
      <span><small>{t('tourRoute')} · {tourOrder.indexOf(next) + 1}/{tourOrder.length}</small>
        <strong>{t('nextStop', { x: ZONE_TEXT[next].title[lang] })}</strong></span>
      <ArrowRight aria-hidden="true" />
    </button>
  );
}

export function Loading({ error, onRetry }: { error: string; onRetry: () => void }) {
  const t = useT();
  return error
    ? <div className="zone-state" role="alert"><p>{error}</p><button onClick={onRetry}>{t('retry')}</button></div>
    : <div className="zone-state" role="status"><span className="zone-spinner" />{t('loading')}</div>;
}

export function useLoad<T>(path: string | null) {
  const t = useT();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!path) return;
    const c = new AbortController();
    setData(null); setError('');
    mgGet<T>(path, c.signal).then(setData).catch(e => { if (!c.signal.aborted) setError(t('loadError', { x: (e as Error).message })); });
    return () => c.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, n]);
  return { data, error, retry: () => setN(x => x + 1) };
}

export function EditorialNotice({ zone }: { zone: string }) {
  const lang = useLang();
  const { data } = useLoad<{ items?: Entry[] }>(`/api/editorial/${zone}`);
  if (!data?.items?.length) return null;
  return (
    <details className="editorial-notice">
      <summary>{ { vi: 'Tư liệu và thông tin bổ sung', en: 'Additional visitor information', zh: '补充参观信息' }[lang] }</summary>
      {data.items.map(entry => <article key={entry.id}>
        <strong>{entry.evidence?.title ?? entry.title}</strong>
        {entry.evidence && <>
          <p lang="vi">{entry.evidence.content}</p>
          <small>{[entry.evidence.source_title,
            entry.evidence.printed_page != null ? `tr. ${entry.evidence.printed_page}` : entry.evidence.pdf_page != null ? `PDF ${entry.evidence.pdf_page}` : null,
            cleanProvision(entry.evidence.provision) || entry.evidence.section].filter(Boolean).join(' · ')}</small>
        </>}
        {entry.kind === 'zone' && <p>{entry.text}</p>}
        {entry.kind === 'source' && entry.url && /^https?:\/\//i.test(entry.url) &&
          <p><a href={entry.url} target="_blank" rel="noopener noreferrer">{entry.url}</a></p>}
      </article>)}
    </details>
  );
}

export function BackButton({ onClick, label }: { onClick: () => void; label: string }) {
  return <button type="button" className="zone-back visit-action" onClick={onClick} aria-label={label} title={label}><ArrowLeft size={18} aria-hidden="true" /> <span>{label}</span></button>;
}

/** Hộp thoại nổi dùng chung (hiện ra mềm, đóng bằng Esc / bấm nền). */
export function Modal({ title, icon, onClose, children, wide = false, onMap = false, className = '' }: {
  title: string; icon?: ReactNode; onClose: () => void; children: ReactNode; wide?: boolean; onMap?: boolean; className?: string;
}) {
  const t = useT();
  return (
    <VisitDialog title={title} className={`modal-card${wide ? ' wide' : ''}${onMap ? ' map-panel' : ''}${className ? ` ${className}` : ''}`} onClose={onClose}>
      <header className="modal-head">{icon}<h2>{title}</h2><button type="button" className="visit-icon" onClick={onClose} aria-label={t('close')} title={t('close')} data-dialog-focus><X /></button></header>
      <div className="modal-body">{children}</div>
    </VisitDialog>
  );
}

/** Chú thích phụ của ảnh: chỉ niên đại; mã ảnh chỉ hiện ở chế độ ?debug=1. */
export const imageMeta = (im: { image_id: string; time_period?: string | null }) =>
  [cleanPeriod(im.time_period), isDebug() ? im.image_id : ''].filter(Boolean).join(' · ');

export const toLb = (ims: MgImage[], lang: ReturnType<typeof useLang>): LbItem[] =>
  ims.map(im => ({ src: mgUrl(im.image_url), title: imgTitle(im, lang), caption: im.caption, meta: imageMeta(im) }));

/** Lưới ảnh có thể bấm xem lớn. */
export function PhotoGrid({ images, className = '' }: { images: MgImage[]; className?: string }) {
  const lang = useLang();
  const t = useT();
  const [i, setI] = useState<number | null>(null);
  return (
    <>
      <div className={`photo-grid ${className}`}>
        {images.map((im, k) => (
          <button key={im.image_id} onClick={() => setI(k)} aria-label={`${t('enlarge')}: ${imgTitle(im, lang)}`} style={{ animationDelay: `${Math.min(k, 12) * 35}ms` }}>
            <img src={mgUrl(im.thumb_url)} alt={imgTitle(im, lang)} loading="lazy" />
            <span className="photo-cap"><span>{imgTitle(im, lang)}</span><Maximize2 size={15} aria-hidden="true" /></span>
          </button>
        ))}
      </div>
      {i !== null && <Lightbox items={toLb(images, lang)} index={i} onIndex={setI} onClose={() => setI(null)} />}
    </>
  );
}

export function PhotosModal({ onClose, onMap }: { onClose: () => void; onMap?: boolean }) {
  const t = useT();
  const { data, error, retry } = useLoad<{ items: MgImage[] }>('/api/images?hide_variants=true&limit=200');
  return (
    <Modal title={t('allPhotos')} icon={<Images size={22} />} onClose={onClose} wide onMap={onMap}>
      {!data ? <Loading error={error} onRetry={retry} /> : <PhotoGrid images={data.items} />}
    </Modal>
  );
}

export function StoriesModal({ onClose, voice, onMap }: { onClose: () => void; voice?: string; onMap?: boolean }) {
  const t = useT();
  const lang = useLang();
  const { data, error, retry } = useLoad<{ items: Anecdote[] }>('/api/anecdotes');
  const [sel, setSel] = useState<string | null>(null);
  const cur = useMemo(() => data?.items.find(a => a.id === sel), [data, sel]);
  const close = () => { if (sel) stopAll(); onClose(); };
  return (
    <Modal title={t('allStories')} icon={<BookOpen size={22} />} onClose={close} wide onMap={onMap}>
      {!data ? <Loading error={error} onRetry={retry} /> : !cur ? (
        <div className="story-grid">
          {data.items.map((a, k) => (
            <button key={a.id} className="story-tile" onClick={() => setSel(a.id)} style={{ animationDelay: `${k * 40}ms` }}>
              {a.images?.[0] && <img src={mgUrl(a.images[0].thumb_url)} alt="" loading="lazy" />}
              <span><small>{a.period}</small><strong>{pick(a.title, lang)}</strong><em>{pick(a.teaser, lang)}</em></span>
              <ChevronRight size={18} />
            </button>
          ))}
        </div>
      ) : (
        <article className="story-read">
          <button className="story-back" onClick={() => { stopAll(); setSel(null); }}><ArrowLeft size={16} /> {t('allStories')}</button>
          <small>{cur.period}</small>
          <h3>{pick(cur.title, lang)}</h3>
          <div className="exhibit-text">{(pick(cur.body, lang) ?? []).map((p, i) => <p key={i}>{p}</p>)}</div>
          {!!cur.images?.length && <PhotoGrid images={cur.images} className="small" />}
          <Sources cites={cur.citations} />
          {lang !== 'vi' && <p className="tr-note">{t('translationNote')}</p>}
          <NarrationBar id={`story-${cur.id}`} text={anecdoteText(cur, lang)} voiceId={voice} />
        </article>
      )}
    </Modal>
  );
}
