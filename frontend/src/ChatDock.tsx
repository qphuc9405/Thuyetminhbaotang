import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { BookOpen, ChevronDown, ChevronUp, Loader2, Maximize2, MessageCircle, Mic, Pause, Play, SendHorizontal, Trash2 } from 'lucide-react';
import Lightbox, { type LbItem } from './Lightbox';
import { imgTitle, mgUrl, type ChatImage, type ChatLocation } from './mg';
import { useLang, useT, type Lang } from './i18n';
import { useAudio } from './Narration';
import { toggle } from './audio';

export type Talk = { role: 'user' | 'assistant'; text: string; sources?: string[]; images?: ChatImage[]; error?: boolean;
  language?: Lang; excerpts?: string[]; insufficient?: boolean };

/** Thanh hỏi đáp dùng chung cho trang chủ và các khu vực tham quan. */
export default function ChatDock({ talks, busy, query, setQuery, onSend, onClear, onMic, onScopeChange, location, suggestions = [], placeholder, className = '' }: {
  talks: Talk[]; busy: boolean; query: string; setQuery: (q: string) => void; onSend: (q?: string) => void; onClear: () => void; onMic: () => void;
  onScopeChange: (scope: string) => void; location?: ChatLocation; suggestions?: string[]; placeholder: string; className?: string;
}) {
  const t = useT();
  const lang = useLang();
  const audio = useAudio();
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const [elapsed, setElapsed] = useState(0);
  const [lb, setLb] = useState<{ items: LbItem[]; i: number } | null>(null);
  const hist = useRef<HTMLDivElement>(null);
  const scope = [location?.ids.zone_id, location?.ids.topic_id, location?.ids.item_id].join('/');
  const expanded = location ? open : talks.length > 0 || busy;

  useLayoutEffect(() => { onScopeChange(scope); setLb(null); }, [onScopeChange, scope]);

  useEffect(() => {
    setElapsed(0);
    if (!busy) return;
    const start = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [busy]);

  const send = (question?: string) => {
    if (!(question ?? query).trim() || busy) return;
    if (location) setOpen(true);
    onSend(question);
  };
  useEffect(() => {
    const h = hist.current;
    if (h) h.scrollTo?.({ top: h.scrollHeight, behavior: 'smooth' });
  }, [talks.length, busy, expanded]);

  const openImages = (imgs: ChatImage[], i: number) => setLb({
    i, items: imgs.map(im => ({ src: mgUrl(im.image_url), title: imgTitle(im, lang), caption: im.caption, meta: [im.image_id, im.time_period].filter(Boolean).join(' · ') })),
  });
  const suggested = suggestions.length > 0 && (
    <div className="chat-suggest" role="group" aria-label={t('suggestions')}>
      <span>{t('suggestions')}</span>
      {suggestions.map(q => <button key={q} onClick={() => send(q)} disabled={busy}>{q}</button>)}
    </div>
  );

  return (
    <section className={`chat-dock2 ${className}`} aria-label={t('askLabel')}>
      {location && (
        <div className="chat-heading">
          <button type="button" className="visit-action chat-toggle" onClick={() => setOpen(v => !v)} aria-controls={panelId} aria-expanded={open}
            title={t(open ? 'hideChat' : 'showChat')}>
            <MessageCircle />{t('assistant')}{open ? <ChevronUp /> : <ChevronDown />}
          </button>
          <small className="chat-context">{t('chatLocation')} · {location.label}</small>
        </div>
      )}
      <div id={panelId} className="chat-panel" hidden={!expanded}>
        <div className="chat-panel-head">
          <strong>{t('chatHistory')} <small>({talks.filter(x => x.role === 'user').length})</small></strong>
          {talks.length > 0 && <button type="button" className="visit-icon" onClick={onClear} aria-label={t('clearChat')} title={t('clearChat')}><Trash2 size={17} /></button>}
        </div>
        {expanded && (
            <div className="chat-history2" ref={hist} aria-live="polite">
              {talks.length === 0 && <p className="chat-empty">{placeholder}</p>}
              {talks.map((talk, k) => {
                const key = `chat:${scope}:${k}`;
                const mine = audio.key === key;
                const loading = mine && audio.status === 'loading';
                const playing = mine && audio.status === 'playing';
                const listeningLabel = t(loading || playing ? 'pause' : 'listenAnswer');
                return (
                <div className={`chat-msg ${talk.role} ${talk.error ? 'error' : ''}`} key={k}>
                  <p>{talk.text}</p>
                  {talk.insufficient && <small className="chat-src" role="status">{t('chatInsufficient')}</small>}
                  {!!talk.excerpts?.length && <details className="chat-excerpts">
                    <summary>{t('chatExcerpts')}</summary>
                    {talk.excerpts.map((excerpt, i) => <blockquote key={i}>{excerpt}</blockquote>)}
                  </details>}
                  {!!talk.images?.length && (
                    <div className="chat-gallery" aria-label={t('imagesInAnswer')}>
                      <small>{t('imagesInAnswer')}</small>
                      <div className={`chat-gallery-grid n${Math.min(talk.images.length, 3)}`}>
                        {talk.images.map((im, i) => (
                          <button key={im.image_id} onClick={() => openImages(talk.images!, i)} aria-label={`${t('enlarge')}: ${imgTitle(im, lang)}`}>
                            <img src={mgUrl(im.thumb_url)} alt={imgTitle(im, lang)} loading="lazy" />
                            <span className="chat-img-cap"><span>{imgTitle(im, lang)}</span><Maximize2 size={15} aria-hidden="true" /></span>
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                  {!!talk.sources?.length && <small className="chat-src"><BookOpen size={12} /> {t('sources')}: {talk.sources.join('; ')}</small>}
                  {talk.role === 'assistant' && !talk.error && (
                    <div className="chat-listen">
                      <button type="button" aria-label={listeningLabel} onClick={() => toggle(key, talk.text, talk.language ?? lang)}>
                        {loading ? <Loader2 size={15} className="spin" /> : playing ? <Pause size={15} /> : <Play size={15} />}
                        {listeningLabel}
                      </button>
                      {mine && audio.ttsError && <small role="status">{t(audio.fallback ? 'browserVoice' : 'voiceUnavailable')}</small>}
                    </div>
                  )}
                </div>
                );
              })}
              {busy && <div className="chat-msg assistant typing"><span className="typing-dots" aria-label={t('searching')}><i /><i /><i /></span> {t('searching')} <small aria-live="off">{elapsed > 0 ? `${elapsed} s` : ''}</small></div>}
            </div>
          )}
      </div>
      {location && suggested}
      <form className="chat-form2" onSubmit={e => { e.preventDefault(); send(); }}>
        <button type="button" className="chat-mic" onClick={onMic} aria-label={t('voiceInput')} title={t('voiceInput')}><Mic size={20} /></button>
        <input value={query} onChange={e => setQuery(e.target.value)} placeholder={placeholder} aria-label={t('askLabel')} maxLength={800} />
        <button type="submit" className="chat-send" disabled={busy || !query.trim()} aria-label={t('send')} title={t('send')}><SendHorizontal size={19} aria-hidden="true" /></button>
      </form>
      {!location && suggested}
      {lb && <Lightbox items={lb.items} index={lb.i} onIndex={i => setLb(v => (v ? { ...v, i } : v))} onClose={() => setLb(null)} />}
    </section>
  );
}
