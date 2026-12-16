import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode, type UIEvent } from 'react';
import { BookOpen, Loader2, MapPin, Maximize2, MessageSquare, Mic, Pause, Play, SendHorizontal, Trash2 } from 'lucide-react';
import Lightbox, { type LbItem } from './Lightbox';
import { imgTitle, inlineCites, isDebug, mgUrl, type ChatImage, type VisitContext } from './mg';
import { imageMeta } from './common';
import { useLang, useT, type Lang } from './i18n';
import { useAudio } from './Narration';
import { remainingQuestions } from './suggestedQuestions';
import { toggle } from './audio';
import { AnswerText, plainAnswer } from './answerFormat';

/** `system`: dòng phân cách khi khách chuyển khu vực / hiện vật (text = tên nơi mới). */
export type Talk = { role: 'user' | 'assistant' | 'system'; text: string; sources?: { key: string; text: string }[]; images?: ChatImage[]; error?: boolean;
  language?: Lang; excerpts?: string[]; insufficient?: boolean;
  /** Câu hỏi tiếp theo gợi ý sau câu trả lời thành công. */
  followUps?: string[];
  /** Chế độ dự phòng (LLM bận): câu hỏi để gửi lại bằng nút "Thử lại". */
  retry?: string;
  /** Hết hạn mức (429): mốc thời gian (ms) trước đó nút "Thử lại" còn đếm ngược. */
  retryAt?: number;
  /** Trả lời từ backend (không phải câu xã giao): có nút 👍/👎. */
  mode?: string; vote?: 'up' | 'down'; session?: string; context?: VisitContext;
  /** Bản nháp đang stream, CHƯA kiểm nguồn: không có nút nghe / 👍👎, không tự đọc, không lưu. */
  streaming?: boolean;
  /** Hiện dần từng tiếng (câu trả lời đã có bản nháp stream). */
  typing?: boolean };

/** Các câu đã gõ xong: mở lại khung chat thì hiện ngay, không gõ lại. */
const typedDone = new Set<string>();
const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches;

/** Hiện dần `text` (~35 ms một tiếng; còn nhiều chữ thì hiện nhiều tiếng một lần) kèm con trỏ khi đang viết. */
export function TypedText({ text, animate, streaming = false, onGrow, render }: { text: string; animate: boolean; streaming?: boolean; onGrow?: () => void;
  /** Dựng phần chữ đã hiện (vd. AnswerText); con trỏ được truyền vào làm `tail`. Không truyền thì hiện chữ thường. */
  render?: (shown: string, tail: ReactNode) => ReactNode }) {
  const instant = !animate || reducedMotion() || typedDone.has(text);
  const tokens = useMemo(() => text.match(/\s*\S+|\s+$/g) ?? [], [text]);
  const [shown, setShown] = useState(() => (instant ? Number.MAX_SAFE_INTEGER : 0));
  const total = tokens.length;
  const visible = instant ? total : Math.min(shown, total);
  useEffect(() => {
    if (instant || visible >= total) return;
    const timer = setTimeout(() => {
      const remaining = tokens.slice(visible).join('').length;
      setShown(Math.min(total, visible + 1 + Math.floor(remaining / 300)));
    }, 35);
    return () => clearTimeout(timer);
  }, [instant, visible, total, tokens]);
  const finished = visible >= total;
  useEffect(() => { if (animate && finished && !streaming) typedDone.add(text); }, [animate, finished, streaming, text]);
  useLayoutEffect(() => { onGrow?.(); }, [visible, text, onGrow]);
  const shownText = instant ? text : tokens.slice(0, visible).join('');
  const caret = (streaming || !finished) ? <span className="chat-caret" aria-hidden="true" /> : null;
  return <>{render ? render(shownText, caret) : <>{shownText}{caret}</>}</>;
}

/** Thanh hỏi đáp dùng chung cho trang chủ và các khu vực tham quan. */
/** Nút "Thử lại"; khi có `at` thì đếm ngược tới mốc đó rồi mới cho bấm. */
function RetryButton({ at, disabled, label, waiting, onRetry }: { at?: number; disabled: boolean; label: string;
  waiting: (s: number) => string; onRetry: () => void }) {
  const left = () => (at ? Math.max(0, Math.ceil((at - Date.now()) / 1000)) : 0);
  const [secs, setSecs] = useState(left);
  useEffect(() => {
    if (!at) return;
    setSecs(left());
    const id = setInterval(() => { const s = left(); setSecs(s); if (!s) clearInterval(id); }, 1000);
    return () => clearInterval(id);
  }, [at]);
  return <button type="button" className="chat-retry visit-action" disabled={disabled || secs > 0} onClick={onRetry}>
    {secs > 0 ? waiting(secs) : label}</button>;
}

export default function ChatDock({ talks, busy, status = '', query, setQuery, onSend, onClear, onMic, listening = false, micNote = false, autoRead = false, onAutoRead, onFeedback,
  scope, chip, historyPlace, suggestions = [], placeholder, className = '', variant = 'drawer', intro, voice }: {
  talks: Talk[]; busy: boolean; /** Trạng thái pha tìm tư liệu, hiện thay chữ "đang tìm" khi có. */ status?: string; query: string; setQuery: (q: string) => void; onSend: (q?: string) => void; onClear: () => void;
  /** Không truyền khi trình duyệt không có SpeechRecognition → ẩn nút micro. */
  onMic?: () => void; listening?: boolean; micNote?: boolean; autoRead?: boolean; onAutoRead?: () => void;
  onFeedback?: (index: number, vote: 'up' | 'down') => void;
  scope: string; chip?: string; suggestions?: string[]; placeholder: string; className?: string;
  /** Giới tính giọng của nhân vật dẫn khu (`male`/`female`), gửi kèm khi bấm nghe câu trả lời. */
  voice?: string;
  /** Tên khu sở hữu luồng hội thoại đang hiện (mỗi khu một lịch sử riêng). */
  historyPlace?: string;
  /** `immersive`: cột chat ngay trong trang khu (trợ lý ảo toàn màn hình): một vùng cuộn chung, ô hỏi ở đáy. */
  variant?: 'drawer' | 'immersive';
  /** Chỉ với `immersive`: khung tổng quan hiện khi chưa có hội thoại. */
  intro?: ReactNode;
}) {
  const immersive = variant === 'immersive';
  const t = useT();
  const lang = useLang();
  const audio = useAudio();
  const [elapsed, setElapsed] = useState(0);
  const [lb, setLb] = useState<{ items: LbItem[]; i: number } | null>(null);
  const hist = useRef<HTMLDivElement>(null);
  /** Khách đang ở đáy vùng lịch sử: chữ mới hiện thì cuộn theo; đã cuộn lên thì để yên. */
  const stick = useRef(true);
  const follow = useCallback(() => {
    const h = hist.current;
    if (h && stick.current) h.scrollTop = h.scrollHeight;
  }, []);
  const expanded = talks.length > 0 || busy;
  // P2.1: câu cảnh báo khi mở chat lần đầu; đóng rồi thì nhớ lại (tm-chat-note)
  const [noteOpen, setNoteOpen] = useState(() => { try { return localStorage.getItem('tm-chat-note') !== '1'; } catch { return true; } });
  const dismissNote = () => { setNoteOpen(false); try { localStorage.setItem('tm-chat-note', '1'); } catch { /* ignore */ } };
  const debug = isDebug();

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

  const openImages = (imgs: ChatImage[], i: number) => setLb({
    i, items: imgs.map(im => ({ src: mgUrl(im.image_url), title: imgTitle(im, lang), caption: im.caption, meta: imageMeta(im) })),
  });
  const last = talks[talks.length - 1];
  const drafting = !!last?.streaming;
  const followUps = !busy && last?.role === 'assistant' ? last.followUps ?? [] : [];
  // gợi ý ban đầu: khi chưa có câu hỏi tiếp theo (mới mở, vừa chuyển nơi, hoặc câu trước chưa trả lời được); bỏ câu đã hỏi
  const asked = talks.filter(x => x.role === 'user').map(x => x.text);
  const initial = followUps.length ? [] : remainingQuestions(suggestions, asked);
  const chips = (label: string, qs: string[]) => (
    <div className="chat-suggest" role="group" aria-label={label}>
      <span>{label}</span>
      {qs.map(q => <button type="button" key={q} onClick={() => send(q)} disabled={busy}>{immersive && <MessageSquare aria-hidden="true" />}{q}</button>)}
    </div>
  );
  const onHistScroll = (e: UIEvent<HTMLDivElement>) => { const h = e.currentTarget; stick.current = h.scrollHeight - h.scrollTop - h.clientHeight < 48; };
  const [chipBefore, chipAfter] = t('askingAbout', { x: '\u0000' }).split('\u0000');
  const clearButton = talks.length > 0 && <button type="button" className="visit-icon" onClick={onClear} aria-label={t('clearChat')} title={t('clearChat')}><Trash2 size={17} /></button>;
  const suggested = initial.length > 0 && chips(t('suggestions'), initial);

  // Trang khu: khi chưa hỏi, khung tổng quan đứng đầu cột; hàng chip ngữ cảnh / tự đọc nằm ngay dưới.
  const introFirst = immersive && !talks.length;
  const body = <>
      {noteOpen && <div className="chat-note" role="note"><p>{t('chatDisclaimer')}</p>
        <button type="button" onClick={dismissNote}>{t('dismiss')}</button></div>}
      {introFirst && intro}
      <div className="chat-dock-top">
        {chip && (!immersive || talks.length > 0) && (immersive
          ? <p className="chat-context-chip"><MapPin aria-hidden="true" />{chipBefore}<b>{chip}</b>{chipAfter}</p>
          : <p className="chat-context-chip">{t('askingAbout', { x: chip })}</p>)}
        {immersive && clearButton}
        {onAutoRead && (
          <button type="button" role="switch" aria-checked={autoRead} className="chat-autoread" onClick={onAutoRead}>
            <span className="chat-switch" aria-hidden="true"><i /></span>{t('autoRead')}
          </button>
        )}
      </div>
      {expanded && (
        <div className="chat-panel">
          {!immersive && <div className="chat-panel-head">
            <strong>{historyPlace ? t('chatHistoryAt', { x: historyPlace }) : t('chatHistory')} <small>({talks.filter(x => x.role === 'user').length})</small></strong>
            {clearButton}
          </div>}
          <div className="chat-history2" role="log" ref={immersive ? undefined : hist} aria-live="polite" aria-busy={busy || drafting}
            aria-label={historyPlace ? t('chatHistoryAt', { x: historyPlace }) : t('chatHistory')}
            onScroll={immersive ? undefined : onHistScroll}>
            {talks.map((talk, k) => {
              if (talk.role === 'system') return <p className="chat-sep" key={k}>{t('switchedTo', { x: talk.text })}</p>;
              if (talk.role === 'assistant' && !talk.error && (talk.insufficient || !talk.text.trim())) return null;
              const key = `chat:${k}`;
              const mine = audio.key === key;
              const loading = mine && audio.status === 'loading';
              const playing = mine && audio.status === 'playing';
              const listeningLabel = t(loading || playing ? 'pause' : 'listenAnswer');
              return (
                <div className={`chat-msg ${talk.role} ${talk.error ? 'error' : ''}`} key={k}>
                  {talk.role === 'assistant'
                    ? <div className="chat-answer">
                      <TypedText text={debug ? talk.text : inlineCites(talk.text, (talk.sources ?? []).map(s => s.key))}
                        animate={!!talk.typing} streaming={!!talk.streaming} onGrow={follow}
                        render={(shown, tail) => <AnswerText text={shown} tail={tail} />} />
                    </div>
                    : <p>{talk.text}</p>}
                  {talk.streaming && <small className="chat-drafting" role="status">{t('drafting')}</small>}
                  {talk.mode === 'llm_only' && <small className="chat-src">{t('chatUnverified')}</small>}
                  {talk.retry && <RetryButton at={talk.retryAt} disabled={busy} label={t('tryAgain')}
                    waiting={s => t('tryAgainIn', { s })} onRetry={() => send(talk.retry)} />}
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
                  {!!talk.sources?.length && (immersive
                    ? <div className="chat-src chat-cites"><span className="sr-only">{t('sources')}:</span>{talk.sources.map(src => (
                      <span key={src.key} className="chat-cite" title={debug ? src.key : undefined}><BookOpen aria-hidden="true" />{src.text}{debug ? ` [${src.key}]` : ''}</span>
                    ))}</div>
                    : <small className="chat-src"><BookOpen size={12} /> {t('sources')}: {talk.sources.map((src, i) => (
                      <span key={src.key} title={debug ? src.key : undefined}>{i ? '; ' : ''}{src.text}{debug ? ` [${src.key}]` : ''}</span>
                    ))}</small>)}
                  {talk.role === 'assistant' && !talk.error && !talk.streaming && (
                    <div className="chat-listen">
                      <button type="button" aria-label={listeningLabel} onClick={() => toggle(key, plainAnswer(talk.text), talk.language ?? lang, voice)}>
                        {loading ? <Loader2 size={15} className="spin" /> : playing ? <Pause size={15} /> : <Play size={15} />}
                        {listeningLabel}
                      </button>
                      {onFeedback && talk.mode && (talk.vote
                        ? <small className="chat-thanks" role="status">{talk.vote === 'up' ? '👍' : '👎'} {t('feedbackThanks')}</small>
                        : <span className="chat-feedback">
                          <button type="button" onClick={() => onFeedback(k, 'up')} aria-label={t('feedbackUp')} title={t('feedbackUp')}>👍</button>
                          <button type="button" onClick={() => onFeedback(k, 'down')} aria-label={t('feedbackDown')} title={t('feedbackDown')}>👎</button>
                        </span>)}
                      {mine && audio.ttsError && <small role="status">{t(audio.fallback ? 'browserVoice' : 'voiceUnavailable')}</small>}
                    </div>
                  )}
                </div>
              );
            })}
            {followUps.length > 0 && chips(t('followUps'), followUps)}
            {busy && !drafting && <div className="chat-msg assistant typing"><span className="typing-dots" aria-label={status || t('searching')}><i /><i /><i /></span> {status || t('searching')} <small aria-live="off">{elapsed > 0 ? `${elapsed} s` : ''}</small></div>}
          </div>
        </div>
      )}
      {immersive && suggested}
  </>;

  return (
    <section className={`chat-dock2 ${immersive ? 'chat-immersive ' : ''}${className}`} aria-label={t('askLabel')}>
      {immersive ? <div className="chat-stream" ref={hist} onScroll={onHistScroll} aria-busy={busy || drafting}>{body}</div> : body}
      <form className="chat-form2" onSubmit={e => { e.preventDefault(); send(); }}>
        {onMic && (
          <button type="button" className={`chat-mic${listening ? ' is-listening' : ''}`} onClick={onMic} aria-pressed={listening}
            aria-label={t(listening ? 'stopListening' : 'voiceInput')} title={t(listening ? 'stopListening' : 'voiceInput')}><Mic size={20} aria-hidden="true" /></button>
        )}
        <input value={query} onChange={e => setQuery(e.target.value)} placeholder={placeholder} aria-label={t('askLabel')} maxLength={800} />
        <button type="submit" className="chat-send" disabled={busy || !query.trim()} aria-label={t('send')} title={t('send')}><SendHorizontal size={19} aria-hidden="true" /></button>
      </form>
      {micNote && <small className="chat-mic-note" role="status">{t('micCloudNote')}</small>}
      {!immersive && suggested}
      {lb && <Lightbox items={lb.items} index={lb.i} onIndex={i => setLb(v => (v ? { ...v, i } : v))} onClose={() => setLb(null)} />}
    </section>
  );
}

export type ChatDockProps = Parameters<typeof ChatDock>[0];
