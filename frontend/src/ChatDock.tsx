import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { BookOpen, History, Loader2, MapPin, Maximize2, Mic, Pause, Play, Plus, Search, ArrowRight, ThumbsDown, ThumbsUp, Trash2, X } from 'lucide-react';
import Lightbox, { type LbItem } from './Lightbox';
import { imgTitle, inlineCites, isDebug, mgUrl, safeNavHref, type ChatImage, type ChatNav, type ChatSummary, type VisitContext } from './mg';
import { imageMeta } from './common';
import { useLang, useT, ZONE_TEXT, type Lang } from './i18n';
import { useAudio } from './Narration';
import { remainingQuestions } from './suggestedQuestions';
import { toggle } from './audio';

/** `system`: dòng phân cách khi khách chuyển khu vực / hiện vật (text = tên nơi mới). */
export type Talk = { role: 'user' | 'assistant' | 'system'; text: string; sources?: { key: string; keys?: string[]; text: string }[]; images?: ChatImage[]; error?: boolean;
  language?: Lang; excerpts?: string[]; insufficient?: boolean;
  /** Câu hỏi tiếp theo gợi ý sau câu trả lời thành công. */
  followUps?: string[];
  /** Nút đi tới khu / chủ đề / hiện vật mà câu trả lời nhắc tới. */
  navigation?: ChatNav[];
  /** Chế độ dự phòng (LLM bận): câu hỏi để gửi lại bằng nút "Thử lại". */
  retry?: string;
  /** Trả lời từ backend (không phải câu xã giao): có nút 👍/👎. */
  mode?: string; vote?: 'up' | 'down'; session?: string; context?: VisitContext };

/** Câu trả lời đang được model viết (bản nháp chưa kiểm nguồn) và dòng trạng thái của pha tìm tư liệu. */
export type ChatDraft = { text: string; status?: string };

/** Lịch sử trò chuyện đã lưu theo tài khoản (chỉ khách đang đăng nhập mới có). */
export type ChatHistoryApi = {
  list: () => Promise<ChatSummary[]>;
  open: (id: string) => Promise<void>;
  remove: (id: string) => Promise<void>;
  removeAll: () => Promise<void>;
  current: () => string | null;
};

function HistoryPanel({ api, busy, onClose }: { api: ChatHistoryApi; busy: boolean; onClose: () => void }) {
  const t = useT();
  const lang = useLang();
  const [items, setItems] = useState<ChatSummary[] | null>(null);
  const [error, setError] = useState<'login' | 'load' | null>(null);
  const [confirmAll, setConfirmAll] = useState(false);
  const reload = () => api.list().then(x => { setItems(x); setError(null); })
    .catch((e: Error) => setError(e.message === '401' ? 'login' : 'load'));
  useEffect(() => { void reload(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const when = (sec: number) => new Date(sec * 1000).toLocaleString(lang === 'vi' ? 'vi-VN' : lang === 'zh' ? 'zh-CN' : 'en-GB',
    { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
  const current = api.current();
  return (
    <div className="chat-panel chat-saved" role="region" aria-label={t('savedChats')}>
      <div className="chat-panel-head">
        <strong><History size={15} aria-hidden="true" /> {t('savedChats')}</strong>
        <button type="button" className="icon-button" onClick={onClose} aria-label={t('historyBack')} title={t('historyBack')}><X size={17} /></button>
      </div>
      <div className="chat-history">
        {error === 'login' && <p className="chat-saved-note">{t('historyLogin')}</p>}
        {error === 'load' && <p className="chat-saved-note" role="alert">{t('historyError')}</p>}
        {!error && items === null && <p className="chat-saved-note"><Loader2 size={14} className="spin" /> …</p>}
        {!error && items?.length === 0 && <p className="chat-saved-note">{t('historyEmpty')}</p>}
        {!!items?.length && (
          <ul className="chat-saved-list">
            {items.map(c => (
              <li key={c.id} className={c.id === current ? 'is-current' : undefined}>
                <button type="button" className="chat-saved-open" disabled={busy} onClick={() => { void api.open(c.id).then(onClose); }}>
                  <span className="chat-saved-title">{c.title}</span>
                  <small>{[c.zone_id && ZONE_TEXT[c.zone_id as keyof typeof ZONE_TEXT]?.title[lang], when(c.updated_at),
                    t('historyTurns', { n: c.turns }), c.id === current ? t('historyOpenNow') : ''].filter(Boolean).join(' · ')}</small>
                </button>
                <button type="button" className="icon-button" aria-label={t('historyDelete')} title={t('historyDelete')} disabled={busy}
                  onClick={() => { void api.remove(c.id).then(reload).catch(() => setError('load')); }}><Trash2 size={15} /></button>
              </li>
            ))}
          </ul>
        )}
      </div>
      {!!items?.length && (
        <div className="chat-saved-foot">
          <button type="button" className={`pill-button${confirmAll ? ' danger' : ''}`} disabled={busy}
            onClick={() => { if (!confirmAll) { setConfirmAll(true); return; } void api.removeAll().then(() => { setConfirmAll(false); return reload(); }).catch(() => setError('load')); }}
            onBlur={() => setConfirmAll(false)}>
            <Trash2 size={14} aria-hidden="true" /> {t(confirmAll ? 'historyConfirmAll' : 'historyDeleteAll')}
          </button>
        </div>
      )}
    </div>
  );
}

/** Thanh hỏi đáp dùng chung cho trang chủ và các khu vực tham quan. */
export default function ChatDock({ talks, busy, draft = null, query, setQuery, onSend, onClear, onMic, listening = false, micNote = false, onFeedback,
  scope, suggestions = [], placeholder, className = '', onActivate, history }: {
  talks: Talk[]; busy: boolean; draft?: ChatDraft | null; query: string; setQuery: (q: string) => void; onSend: (q?: string) => void; onClear: () => void;
  /** Không truyền khi trình duyệt không có SpeechRecognition → ẩn nút micro. */
  onMic?: () => void; listening?: boolean; micNote?: boolean;
  onFeedback?: (index: number, vote: 'up' | 'down') => void;
  scope: string; suggestions?: string[]; placeholder: string; className?: string;
  /** Khách bắt đầu dùng chat (đặt con trỏ vào ô hỏi, bấm micro): bên ngoài dừng giọng thuyết minh. */
  onActivate?: () => void;
  /** Có thì hiện nút "Lịch sử trò chuyện" và "Cuộc trò chuyện mới". */
  history?: ChatHistoryApi;
}) {
  const t = useT();
  const lang = useLang();
  const audio = useAudio();
  const [elapsed, setElapsed] = useState(0);
  const [lb, setLb] = useState<{ items: LbItem[]; i: number } | null>(null);
  const hist = useRef<HTMLDivElement>(null);
  const expanded = talks.length > 0 || busy;
  // P2.1: câu cảnh báo khi mở chat lần đầu; đóng rồi thì nhớ lại (tm-chat-note)
  const [noteOpen, setNoteOpen] = useState(() => { try { return localStorage.getItem('tm-chat-note') !== '1'; } catch { return true; } });
  const dismissNote = () => { setNoteOpen(false); try { localStorage.setItem('tm-chat-note', '1'); } catch { /* ignore */ } };
  const debug = isDebug();
  const [showSaved, setShowSaved] = useState(false);

  useLayoutEffect(() => { setLb(null); }, [scope]);

  useEffect(() => {
    setElapsed(0);
    if (!busy) return;
    const start = Date.now();
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [busy]);

  const send = (question?: string) => {
    if (!(question ?? query).trim() || busy) return;
    onSend(question);
  };
  useEffect(() => {
    const h = hist.current;
    if (h) h.scrollTo?.({ top: h.scrollHeight, behavior: 'smooth' });
  }, [talks.length, busy, expanded]);
  // Bản nháp dài dần: bám đáy khung chat, trừ khi khách đã cuộn lên đọc phần trước.
  const draftText = busy ? draft?.text ?? '' : '';
  useEffect(() => {
    const h = hist.current;
    if (h && draftText && h.scrollHeight - h.scrollTop - h.clientHeight < 120) h.scrollTop = h.scrollHeight;
  }, [draftText]);

  const openImages = (imgs: ChatImage[], i: number) => setLb({
    i, items: imgs.map(im => ({ src: mgUrl(im.image_url), title: imgTitle(im, lang), caption: im.caption, meta: imageMeta(im, lang) })),
  });
  const last = talks[talks.length - 1];
  const followUps = !busy && last?.role === 'assistant' ? last.followUps ?? [] : [];
  // gợi ý ban đầu: khi chưa có câu hỏi tiếp theo (mới mở, vừa chuyển nơi, hoặc câu trước chưa trả lời được); bỏ câu đã hỏi
  const asked = talks.filter(x => x.role === 'user').map(x => x.text);
  const initial = followUps.length ? [] : remainingQuestions(suggestions, asked);
  const chips = (label: string, qs: string[]) => (
    <div className="chat-suggest" role="group" aria-label={label}>
      <span>{label}</span>
      {qs.map(q => <button type="button" className="panel-chip" key={q} onClick={() => send(q)} disabled={busy}>{q}</button>)}
    </div>
  );
  const suggested = initial.length > 0 && chips(t('suggestions'), initial);

  return (
    <section className={`chat-dock ${className}`} aria-label={t('askLabel')}>
      {noteOpen && <div className="chat-note" role="note"><p>{t('chatDisclaimer')}</p>
        <button type="button" onClick={dismissNote}>{t('dismiss')}</button></div>}
      {history && (
        <div className="chat-tools">
          <button type="button" className="chat-tool" aria-pressed={showSaved} onClick={() => setShowSaved(v => !v)}>
            <History size={14} aria-hidden="true" /> {t('savedChats')}
          </button>
          {talks.length > 0 && !showSaved && (
            <button type="button" className="chat-tool" onClick={onClear} disabled={busy}><Plus size={14} aria-hidden="true" /> {t('newChat')}</button>
          )}
        </div>
      )}
      {history && showSaved && <HistoryPanel api={history} busy={busy} onClose={() => setShowSaved(false)} />}
      {expanded && !showSaved && (
        <div className="chat-panel">
          <div className="chat-panel-head">
            <strong>{t('chatHistory')} <small>({talks.filter(x => x.role === 'user').length})</small></strong>
            {talks.length > 0 && <button type="button" className="icon-button" onClick={onClear} aria-label={t('clearChat')} title={t('clearChat')}><Trash2 size={17} /></button>}
          </div>
          <div className="chat-history" ref={hist} aria-live="polite">
            {talks.map((talk, k) => {
              if (talk.role === 'system') return <p className="chat-sep" key={k}>{t('switchedTo', { x: talk.text })}</p>;
              const key = `chat:${k}`;
              const mine = audio.key === key;
              const loading = mine && audio.status === 'loading';
              const playing = mine && audio.status === 'playing';
              const listeningLabel = t(loading || playing ? 'pause' : 'listenAnswer');
              return (
                <div className={`chat-msg ${talk.role} ${talk.error ? 'error' : ''}`} key={k}>
                  <p>{talk.role === 'assistant' && !debug ? inlineCites(talk.text, (talk.sources ?? []).map(s => s.keys ?? s.key)) : talk.text}</p>
                  {talk.insufficient && <small className="chat-src" role="status">{t('chatInsufficient')}</small>}
                  {!!talk.navigation?.length && (
                    <nav className="chat-nav" aria-label={t('goTo')}>
                      {talk.navigation.flatMap(n => {
                        const href = safeNavHref(n.href);
                        return href ? [
                          <button type="button" className="panel-chip" key={n.key} title={n.where || n.label}
                            onClick={() => { if (window.location.hash !== href) window.location.hash = href; }}>
                            <MapPin size={13} aria-hidden="true" /> <span>{n.label}</span>
                            {n.where && <small>{n.where}</small>}
                          </button>] : [];
                      })}
                    </nav>
                  )}
                  {talk.retry && <button type="button" className="chat-retry pill-button" disabled={busy} onClick={() => send(talk.retry)}>{t('tryAgain')}</button>}
                  {!!talk.excerpts?.length && <details className="chat-excerpts" open={!!talk.retry}>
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
                  {!!talk.sources?.length && <small className="chat-src"><BookOpen size={12} /> {t('sources')}: {talk.sources.map((src, i) => (
                    <span key={src.key} title={debug ? (src.keys ?? [src.key]).join(', ') : undefined}>{i ? '; ' : ''}{src.text}{debug ? ` [${(src.keys ?? [src.key]).join(', ')}]` : ''}</span>
                  ))}</small>}
                  {talk.role === 'assistant' && !talk.error && (
                    <div className="chat-listen">
                      <button type="button" aria-label={listeningLabel} onClick={() => toggle(key, talk.text, talk.language ?? lang)}>
                        {loading ? <Loader2 size={15} className="spin" /> : playing ? <Pause size={15} /> : <Play size={15} />}
                        {listeningLabel}
                      </button>
                      {onFeedback && talk.mode && (talk.vote
                        ? <small className="chat-thanks" role="status">{talk.vote === 'up' ? <ThumbsUp size={14} aria-hidden="true" /> : <ThumbsDown size={14} aria-hidden="true" />} {t('feedbackThanks')}</small>
                        : <span className="chat-feedback">
                          <button type="button" onClick={() => onFeedback(k, 'up')} aria-label={t('feedbackUp')} title={t('feedbackUp')}><ThumbsUp size={15} aria-hidden="true" /></button>
                          <button type="button" onClick={() => onFeedback(k, 'down')} aria-label={t('feedbackDown')} title={t('feedbackDown')}><ThumbsDown size={15} aria-hidden="true" /></button>
                        </span>)}
                      {mine && audio.ttsError && <small role="status">{t(audio.fallback ? 'browserVoice' : 'voiceUnavailable')}</small>}
                    </div>
                  )}
                </div>
              );
            })}
            {followUps.length > 0 && chips(t(last.mode === 'clarify' ? 'clarifyPick' : 'followUps'), followUps)}
            {busy && (draftText
              ? <div className="chat-msg assistant drafting" aria-busy="true" aria-live="off"><p>{draftText}<span className="draft-caret" aria-hidden="true" /></p></div>
              : <div className="chat-msg assistant typing"><span className="typing-dots" aria-label={t('searching')}><i /><i /><i /></span> {draft?.status || t('searching')} <small aria-live="off">{elapsed > 0 ? `${elapsed} s` : ''}</small></div>)}
          </div>
        </div>
      )}
      <form className="ask-bar chat-form" onSubmit={e => { e.preventDefault(); send(); }}>
        <Search size={16} aria-hidden="true" />
        <input value={query} onChange={e => setQuery(e.target.value)} onFocus={onActivate} placeholder={placeholder} aria-label={t('askLabel')} maxLength={800} />
        {onMic && (
          <button type="button" className={`mic${listening ? ' is-listening' : ''}`} onClick={() => { onActivate?.(); onMic(); }} aria-pressed={listening}
            aria-label={t(listening ? 'stopListening' : 'voiceInput')} title={t(listening ? 'stopListening' : 'voiceInput')}><Mic size={18} aria-hidden="true" /></button>
        )}
        <button type="submit" className="send" disabled={busy || !query.trim()} aria-label={t('send')} title={t('send')}><ArrowRight size={17} aria-hidden="true" /></button>
      </form>
      {micNote && <small className="chat-mic-note" role="status">{t('micCloudNote')}</small>}
      {suggested}
      {lb && <Lightbox items={lb.items} index={lb.i} onIndex={i => setLb(v => (v ? { ...v, i } : v))} onClose={() => setLb(null)} />}
    </section>
  );
}
