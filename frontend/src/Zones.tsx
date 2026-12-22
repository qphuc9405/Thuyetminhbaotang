import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { BookOpen, CalendarDays, Image as ImageIcon, Landmark, Maximize2 } from 'lucide-react';
import NarrationBar from './Narration';
import { Breadcrumb, EditorialNotice, Loading, NextStop, PhotoGrid, Sources, VisitHeader, imageMeta, useLoad } from './common';
import type { ZoneId } from './data';
import { narrators } from './guides';
import { pick, tr, useLang, useT, ZONE_TEXT, periodLabel } from './i18n';
import { imgTitle, mgUrl, type Citation, type MgImage, type PlaceZone, type StoryZone } from './mg';
import { useAssistant } from './Assistant';
import { suggestedQuestions } from './suggestedQuestions';
import { archiveInfo, bridgePhotos, flagPhotos, heroImage, placePhotos } from './archiveImages';
import { ArtFrame, GuidePanel, PanelRow, Paras, RowText, ZoneHeading } from './ZoneLayout';
import Tabs, { useTabs } from './Tabs';
import Lightbox, { type LbItem } from './Lightbox';

type Common = { onBack: () => void; tools: ReactNode; onNext?: (id: ZoneId) => void };
type Item = { key: string; kicker: string; title: string; subtitle: string; paras: string[]; cites: Citation[]; image?: MgImage };

/* ------------------------------------------------------------------ CẦU / KỲ ĐÀI: câu chuyện */
export function StoryZoneView(p: Common & { zoneId: 'bridge' | 'flag' }) {
  const lang = useLang();
  const t = useT();
  const narrator = narrators[p.zoneId];
  const title = ZONE_TEXT[p.zoneId].title[lang];
  const intro = t(p.zoneId === 'bridge' ? 'bridgeIntro' : 'flagIntro');
  const { data, error, retry } = useLoad<StoryZone>(`/api/zones/${p.zoneId}`);
  const [tab, setTab] = useState<'stories' | 'timeline' | 'photos'>('stories');
  const tabIds = useTabs();
  // #bridge/doi-bo, #flag/me-diem: mở thẳng câu chuyện (nút điều hướng của trợ lý, liên kết chia sẻ).
  const storyFromHash = () => {
    const [zone, story = ''] = window.location.hash.replace(/^#/, '').split('?')[0].split('/');
    return zone === p.zoneId ? story : '';
  };
  const [sel, setSel] = useState(storyFromHash);
  useEffect(() => {
    const sync = () => { const story = storyFromHash(); if (story) { setTab('stories'); setSel(story); } };
    window.addEventListener('hashchange', sync);
    return () => window.removeEventListener('hashchange', sync);
  }, [p.zoneId]);
  const [enlarged, setEnlarged] = useState(false);
  const imgById = useMemo(() => new Map((data?.images ?? []).map(i => [i.image_id, i])), [data]);
  const stories: Item[] = useMemo(() => (data?.stories ?? []).map(a => ({
    key: a.id, kicker: periodLabel(a.period, lang), title: pick(a.title, lang) ?? a.title.vi, subtitle: intro, paras: pick(a.body, lang) ?? a.body.vi, cites: a.citations,
    image: heroImage(a.id, a.image_ids.flatMap(id => imgById.get(id) ?? [])),
  })), [data, imgById, intro, lang]);
  const events: Item[] = useMemo(() => (data?.events ?? []).map(e => ({
    key: e.event_id, kicker: e.date_label, title: pick(e.title_i18n, lang) ?? e.title, subtitle: e.date_label, paras: [pick(e.summary_i18n, lang) ?? e.summary],
    cites: [{ source_id: e.source_id, source_title: e.source_title, source_type: e.source_id === 'SRC001' ? 'BOOK' : 'OTHER', printed_page: e.printed_page, provision: null, verified_anchor: true }],
    image: heroImage(e.event_id, []),
  })), [data, lang]);
  const cur = [...stories, ...events].find(x => x.key === sel) ?? stories[0];
  const image = cur?.image;
  const info = image && archiveInfo[image.image_id];
  const photos = useMemo(() => [...(p.zoneId === 'flag' ? flagPhotos : bridgePhotos), ...(data?.images ?? [])], [data, p.zoneId]);
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: title }), context: { zone_id: p.zoneId, item_id: cur?.key }, label: cur?.title,
    suggestions: suggestedQuestions[p.zoneId][lang] });

  return (
    <main className="zone-page story-zone" data-room={p.zoneId}>
      <VisitHeader zoneId={p.zoneId} tools={p.tools} back={{ onClick: p.onBack, label: t('backMap') }} />
      {!data ? <Loading error={error} onRetry={retry} /> : cur && (
        <div className="zone-grid">
          <div className="content-card">
            <Breadcrumb onHome={p.onBack} items={[{ label: title, onClick: () => { setTab('stories'); setSel(stories[0].key); } }, { label: cur.title }]} />
            <ZoneHeading title={title} zoneId={p.zoneId} />
            <ArtFrame caption={image && `${imgTitle(image, lang)}${info?.modern ? '' : ` ${t('archiveTag')}`}${info?.license ? ` · ${info.author}, ${info.license}` : info?.press ? ` · ${info.source.split(' (')[0]}` : ''}`}>
              {image && <button type="button" className={`art-image${info?.tall ? ' tall' : ''}`} onClick={() => setEnlarged(true)} aria-label={t('enlarge')} title={t('enlarge')}>
                {info?.tall && <img className="art-backdrop" src={mgUrl(image.image_url)} alt="" />}
                <img key={image.image_id} src={mgUrl(image.medium_url ?? image.image_url)} alt={imgTitle(image, lang)} style={{ objectPosition: info?.position, scale: info?.trim }} />
              </button>}
            </ArtFrame>
            <NarrationBar id={`${p.zoneId}-${cur.key}`} text={`${cur.title}. ${cur.paras.join(' ')}`} voiceId={narrator.voice} />
            <div className="card-scroll" key={`${cur.key}-${lang}`}>
            <article className="zone-article">
              <h2>{cur.title}</h2>
              <p className="subtitle">{cur.subtitle}</p>
              <Paras paras={cur.paras} />
              <Sources cites={cur.cites} />
            </article>
            <div className="card-foot">
              <EditorialNotice zone={p.zoneId} />
              <NextStop zoneId={p.zoneId} onGo={p.onNext} />
            </div>
            </div>
          </div>
          <div className="side-column">
            <section className="panel" aria-label={t('resources')}>
              <h2 className="panel-title">{t('resources')}</h2>
              <Tabs label={t('resources')} ids={tabIds} value={tab} onChange={setTab} items={[
                { id: 'stories', label: t('tabStories'), icon: <BookOpen size={14} aria-hidden="true" /> },
                { id: 'timeline', label: t('tabTimeline'), icon: <CalendarDays size={14} aria-hidden="true" /> },
                { id: 'photos', label: `${t('tabPhotos')} (${photos.length})`, icon: <ImageIcon size={14} aria-hidden="true" /> },
              ]} />
              <div className="panel-body" role="tabpanel" id={tabIds.panelId} aria-labelledby={tabIds.tabId(tab)} tabIndex={-1} key={tab}>
                {tab === 'photos' ? <PhotoGrid images={photos} className="small" />
                  : <ol className="panel-list">{(tab === 'stories' ? stories : events).map((item, i) => (
                    <li key={item.key}><PanelRow no={i + 1} year={item.kicker} title={item.title} current={cur.key === item.key} onClick={() => setSel(item.key)} /></li>
                  ))}</ol>}
              </div>
            </section>
            <GuidePanel narrator={narrator} zoneId={p.zoneId} />
          </div>
        </div>
      )}
      {enlarged && image && <Lightbox items={[{ src: mgUrl(image.image_url), title: imgTitle(image, lang), caption: image.caption, meta: imageMeta(image, lang) }]}
        index={0} onIndex={() => {}} onClose={() => setEnlarged(false)} />}
    </main>
  );
}

/* ------------------------------------------------------------------ TƯỢNG ĐÀI / NHÀ LIÊN HỢP / ĐỒN CÔNG AN: ảnh + lịch sử hình thành */
export function PlaceView(p: Common & { zoneId: 'monument' | 'union' | 'donbienphong' }) {
  const lang = useLang();
  const t = useT();
  const narrator = narrators[p.zoneId];
  const { data, error, retry } = useLoad<PlaceZone>(`/api/zones/${p.zoneId}`);
  const [tab, setTab] = useState<'highlights' | 'photos'>('highlights');
  const tabIds = useTabs();
  const [shown, setShown] = useState<number | null>(null);
  const title = data ? pick(data.title_i18n, lang) ?? data.title : ZONE_TEXT[p.zoneId].title[lang];
  const subtitle = data ? pick(data.subtitle_i18n, lang) ?? data.subtitle : '';
  const paras = data ? pick(data.paragraphs_i18n, lang) ?? data.paragraphs : [];
  // hình dựng máy không phải ảnh tư liệu nên không đưa vào trang này
  const photos = (data?.local_images ?? []).filter(im => !placePhotos[im.url]?.illustration);
  const heroAt = Math.max(0, photos.findIndex(im => !placePhotos[im.url]?.watermark));
  const hero = photos[heroAt] as (typeof photos)[number] | undefined;
  const heroNote = hero && pick(placePhotos[hero.url]?.note, lang);
  const lightbox: LbItem[] = photos.map(im => ({ src: im.url, title: im.title, meta: im.credit }));
  useAssistant({ placeholder: tr(lang, 'askAbout', { x: title }), context: { zone_id: p.zoneId }, suggestions: suggestedQuestions[p.zoneId][lang] });
  return (
    <main className="zone-page place-zone" data-room={p.zoneId}>
      <VisitHeader zoneId={p.zoneId} tools={p.tools} back={{ onClick: p.onBack, label: t('backMap') }} />
      {!data ? <Loading error={error} onRetry={retry} /> : (
        <div className="zone-grid">
          <div className="content-card">
            <Breadcrumb onHome={p.onBack} items={[{ label: title }]} />
            <ZoneHeading title={title} zoneId={p.zoneId} />
            <ArtFrame caption={hero && [`${hero.title}. ${hero.credit}`, heroNote].filter(Boolean).join('. ')}>
              {hero && <button type="button" className="art-image" onClick={() => setShown(heroAt)} aria-label={t('enlarge')} title={t('enlarge')}>
                <picture>{placePhotos[hero.url]?.webp && <source type="image/webp" srcSet={placePhotos[hero.url].webp} />}
                  <img src={hero.url} alt={hero.title} style={{ objectPosition: placePhotos[hero.url]?.position }} /></picture>
              </button>}
            </ArtFrame>
            <NarrationBar id={`place-${p.zoneId}`} text={`${title}. ${paras.join(' ')}`} voiceId={narrator.voice} />
            <div className="card-scroll" key={lang}>
            <article className="zone-article">
              <h2>{t('history')}</h2>
              <p className="subtitle">{subtitle}</p>
              <Paras paras={paras} />
              <Sources cites={data.citations} />
            </article>
            <div className="card-foot">
              <EditorialNotice zone={p.zoneId} />
              <NextStop zoneId={p.zoneId} onGo={p.onNext} />
            </div>
            </div>
          </div>
          <div className="side-column">
            <section className="panel" aria-label={t('highlights')}>
              <h2 className="panel-title">{t('highlights')}</h2>
              <Tabs label={t('highlights')} ids={tabIds} value={tab} onChange={setTab} items={[
                { id: 'highlights', label: t('tabLookFor'), icon: <Landmark size={14} aria-hidden="true" /> },
                { id: 'photos', label: `${t('tabPhotos')} (${photos.length})`, icon: <ImageIcon size={14} aria-hidden="true" /> },
              ]} />
              <div className="panel-body" role="tabpanel" id={tabIds.panelId} aria-labelledby={tabIds.tabId(tab)} tabIndex={-1} key={tab}>
                {tab === 'highlights'
                  ? <ol className="panel-list">{ZONE_TEXT[p.zoneId].highlights[lang].map((h, i) => <li className="panel-row static" key={h}><RowText no={i + 1} title={h} /></li>)}</ol>
                  : <div className="photo-grid small">{photos.map((im, i) => (
                    <button type="button" key={im.url} onClick={() => setShown(i)} aria-label={`${t('enlarge')}: ${im.title}`}>
                      <img src={placePhotos[im.url]?.webp ?? im.url} alt={im.title} loading="lazy" />
                      <span className="photo-cap"><span>{im.title}</span><Maximize2 size={15} aria-hidden="true" /></span>
                    </button>
                  ))}</div>}
              </div>
            </section>
            <GuidePanel narrator={narrator} zoneId={p.zoneId} />
          </div>
        </div>
      )}
      {shown !== null && <Lightbox items={lightbox} index={shown} onIndex={setShown} onClose={() => setShown(null)} />}
    </main>
  );
}
