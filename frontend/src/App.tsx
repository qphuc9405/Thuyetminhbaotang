import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { BookOpen, ChevronRight, Image as ImageIcon, MapPin, MessageCircle, Pause, Ticket, Volume2, X } from 'lucide-react';
import { zones, type Zone, type ZoneId } from './data';
import { narrators } from './guides';
import { homeIntroText } from './narrationTexts';
import MuseumTopics from './Museum';
import { MapCamera } from './MapCamera';
import { useZoneNavigation } from './useZoneNavigation';
import { isSmallTalk, remainingQuestions, suggestedQuestions } from './suggestedQuestions';
import { PlaceView, StoryZoneView, type ImmersiveProps } from './Zones';
import ChatDock, { type Talk } from './ChatDock';
import type { AccountVariant } from './MuseumAccount';
import { AssistantContext, AssistantLauncher, chatScope, type AssistantApi, type ChatCfg } from './Assistant';
import { NarratorGuide } from './Guide';
import { AutoPlayContext, useAudio } from './Narration';
import { Modal, PhotosModal, StoriesModal } from './common';
import VisitToolbar from './VisitToolbar';
import VisitDialog from './VisitDialog';
import { portalLabels } from './VisitPortal';
import { saveStoredLang } from './accountI18n';
import { go } from './navigation';
import { portal } from './visitPortalApi';
import { getAudio, pause, playFile, resume, setMuted, stopAll, toggle } from './audio';
import { plainAnswer } from './answerFormat';
import { chatSourceLabel, cleanExcerpt, isDebug, mgChatStream, type VisitContext } from './mg';
import { LangContext, LANGS, tr, ZONE_TEXT, type Lang } from './i18n';

const newSession = () => `tm-${Math.random().toString(36).slice(2, 12)}`;
/** Luồng hội thoại của bản đồ tổng quan (chưa vào khu nào). */
const SITE_THREAD = 'site';
const NO_TALKS: Talk[] = [];
/** Mỗi khu một luồng hội thoại: đổi hiện vật/chủ đề trong khu vẫn ở cùng luồng. */
/** Thời gian chờ trước khi cho hỏi lại sau lỗi hết hạn mức (Groq tính hạn mức theo phút). */
const RATE_LIMIT_WAIT_MS = 30_000;
const threadOf = (context?: VisitContext) => context?.zone_id || SITE_THREAD;
const homeAudioSource = '/audio/home-introduction.mp3';
type HomePanel = 'narration' | 'photos' | 'stories' | 'places' | Zone | null;

const storedLang = (): Lang | null => {
  try { const v = localStorage.getItem('tm-lang'); if (v === 'vi' || v === 'en' || v === 'zh') return v; } catch { /* storage có thể bị chặn */ }
  return null;
};
/** Đoán ngôn ngữ từ trình duyệt: vi → vi, zh* → zh, còn lại → en. */
export const guessLang = (nav = typeof navigator !== 'undefined' ? navigator.language : ''): Lang => {
  const l = (nav || '').toLowerCase();
  return l.startsWith('vi') ? 'vi' : l.startsWith('zh') ? 'zh' : 'en';
};
/** Lưu `tm-lang` và báo cho khung tài khoản/vé (SiteEntry) cùng tab. */
const saveLang = (l: Lang) => saveStoredLang(l);

/** Lần đầu vào app: chọn ngôn ngữ (3 nút lớn), ngôn ngữ đoán từ trình duyệt được chọn sẵn. */
function LanguageDialog({ current, onPick }: { current: Lang; onPick: (l: Lang) => void }) {
  const title = LANGS.map(l => tr(l.id, 'chooseLanguage')).join(' · ');
  return (
    <VisitDialog title={title} className="modal-card lang-dialog" onClose={() => onPick(current)}>
      <div className="modal-body">
        <h2 className="lang-dialog-title">{LANGS.map(l => <span key={l.id} lang={l.id}>{tr(l.id, 'chooseLanguage')}</span>)}</h2>
        <div className="lang-dialog-options">
          {LANGS.map(l => (
            <button key={l.id} type="button" lang={l.id} className="lang-dialog-option" aria-current={l.id === current ? 'true' : undefined}
              {...(l.id === current ? { 'data-dialog-focus': '' } : {})} onClick={() => onPick(l.id)}>
              <strong>{l.label}</strong><small>{l.short}</small>
            </button>
          ))}
        </div>
      </div>
    </VisitDialog>
  );
}

function HomeNarrationButton({ lang }: { lang: Lang }) {
  const audio = useAudio();
  const key = `home-intro|${lang}`;
  const playing = audio.key === key && (audio.status === 'playing' || audio.status === 'loading');
  const label = tr(lang, playing ? 'pause' : 'homeIntro');

  const activate = () => {
    if (lang !== 'vi') {
      toggle(key, homeIntroText(lang), lang, narrators.home.voice);
      return;
    }
    const current = getAudio();
    if (current.key === key && (current.status === 'playing' || current.status === 'loading')) {
      pause();
      return;
    }
    if (current.muted) setMuted(false);
    if (current.key === key && current.status === 'paused') {
      if (!current.muted) resume();
      return;
    }
    playFile(key, homeAudioSource);
  };

  return (
    <button type="button" className="visit-action home-narration" data-playing={playing} onClick={activate}>
      {playing ? <Pause aria-hidden="true" /> : <Volume2 aria-hidden="true" />}{label}
    </button>
  );
}

export default function App({ initialVisited = [], onZoneVisited, account }: {
  initialVisited?: ZoneId[]; onZoneVisited?: (zone: ZoneId) => Promise<ZoneId[]>;
  /** Nút tài khoản (MuseumAccount): viên thuốc trong hàng nút ở bản đồ 5 khu (`map`) và 5 khu toàn màn hình (`toolbar`). */
  account?: (variant: AccountVariant) => ReactNode;
} = {}) {
  const [homePanel, setHomePanel] = useState<HomePanel>(null);
  const [lang, setLangState] = useState<Lang>(() => storedLang() ?? guessLang());
  const [askLang, setAskLang] = useState(() => storedLang() === null);
  const [fullscreen, setFullscreen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [sharing, setSharing] = useState(false);
  // Lịch sử riêng cho từng khu, chỉ trong lượt vào này (tải lại trang / lượt mới bắt đầu lại).
  const [threads, setThreads] = useState<Record<string, Talk[]>>({});
  const [threadKey, setThreadKey] = useState(SITE_THREAD);
  const threadKeyRef = useRef(threadKey);
  const talks = threads[threadKey] ?? NO_TALKS;
  // Câu trả lời chat được đọc bằng giọng của nhân vật đang dẫn khu (chú bộ đội: giọng nam), không phải giọng mặc định.
  const chatVoice = (narrators[threadKey as ZoneId] ?? narrators.home).voice;
  /** Cập nhật đúng luồng `key` (yêu cầu đang chạy vẫn ghi vào khu nơi câu hỏi được đặt). */
  const updateThread = useCallback((key: string, fn: (cur: Talk[]) => Talk[]) => setThreads(all => {
    const cur = all[key] ?? NO_TALKS;
    const next = fn(cur);
    return next === cur ? all : { ...all, [key]: next };
  }), []);
  const [chatBusy, setChatBusy] = useState(false);
  const [query, setQuery] = useState('');
  const [notice, setNotice] = useState('');
  const [chatOpen, setChatOpen] = useState(false);
  // Mở từ mã QR tại hiện trường (?from=qr): tự mở trợ lý với gợi ý của điểm đó; không tự phát (trình duyệt chặn autoplay).
  const [fromQr] = useState(() => new URLSearchParams(window.location.search).get('from') === 'qr');
  const [qrListen, setQrListen] = useState(false);
  const [holdAutoPlay, setHoldAutoPlay] = useState(fromQr);
  const [visited, setVisited] = useState<ZoneId[]>(() => initialVisited.filter(id => zones.some(z => z.id === id)));
  const [unread, setUnread] = useState(false);
  const [chatCfg, setChatCfg] = useState<ChatCfg>({ placeholder: '' });
  /** Dòng trạng thái của pha tìm tư liệu (SSE `status`) trong lúc chờ câu trả lời. */
  const [chatStatus, setChatStatus] = useState('');
  const chatOpenRef = useRef(false);
  const chatCfgRef = useRef(chatCfg);
  chatOpenRef.current = chatOpen;
  chatCfgRef.current = chatCfg;
  const { active, openZone, backHome, mapRef, navigation, busy } = useZoneNavigation<Zone>(zones, {
    onStart: () => resetLocation(),
    onNavigate: () => { resetLocation(); setHomePanel(null); setChatOpen(false); setHoldAutoPlay(false); setQrListen(false); setNotice(''); },
  });
  const chatRequest = useRef<AbortController | null>(null);
  /** Một phiên backend cho mỗi khu: đổi hiện vật/chủ đề trong cùng khu vẫn nhớ hội thoại; sang khu khác là phiên khác. */
  const chatSessions = useRef<Record<string, string>>({});
  const chatScopeNow = useRef('');
  /** Chỗ của câu hỏi gần nhất trong mỗi luồng, để biết khi nào cần dòng phân cách. */
  const askedScope = useRef<Record<string, string>>({});
  const sessionOf = (key: string) => (chatSessions.current[key] ??= newSession());
  const copyTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const t = useCallback((k: Parameters<typeof tr>[1], v?: Record<string, string | number>) => tr(lang, k, v), [lang]);

  // Progress belongs to this entry and account, never browser-wide storage.
  useEffect(() => {
    if (!active || visited.includes(active.id)) return;
    const zone = active.id;
    if (!onZoneVisited) { setVisited(cur => cur.includes(zone) ? cur : [...cur, zone]); return; }
    void onZoneVisited(zone).then(saved => setVisited(cur => [...new Set([...cur, ...saved])]), () => {
      setNotice(tr(langRef.current, 'progressSaveFail'));
    });
  }, [active?.id, onZoneVisited]);

  useEffect(() => { document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang; }, [lang]);

  /** Hủy câu hỏi đang chờ và dừng giọng đọc câu trả lời; giữ nguyên lịch sử. */
  const abortChat = useCallback(() => {
    chatRequest.current?.abort();
    chatRequest.current = null;
    if (getAudio().key?.startsWith('chat:')) stopAll();
    setChatBusy(false);
    setChatStatus('');
    // Bản nháp chưa kiểm nguồn của yêu cầu vừa huỷ: bỏ ngay (không đợi nhánh catch, lúc đó có thể đã có yêu cầu mới).
    setThreads(all => {
      let changed = false;
      const next: Record<string, Talk[]> = {};
      for (const [key, list] of Object.entries(all)) {
        if (list.some(x => x.streaming)) { changed = true; next[key] = list.filter(x => !x.streaming); } else next[key] = list;
      }
      return changed ? next : all;
    });
  }, []);

  /** Xoá hội thoại: chỉ luồng của khu đang xem; các khu khác giữ nguyên. */
  const resetChat = useCallback(() => {
    abortChat();
    const key = threadKeyRef.current;
    delete chatSessions.current[key];
    delete askedScope.current[key];
    updateThread(key, () => NO_TALKS);
    setQuery('');
  }, [abortChat, updateThread]);

  /**
   * Đổi nơi đang hỏi. Sang khu khác: hiện luồng riêng của khu đó (quay lại khu cũ thấy lại câu đã hỏi).
   * Đổi hiện vật / chủ đề trong cùng khu: giữ hội thoại và phiên backend, chèn dòng phân cách.
   */
  const changeChatScope = useCallback((scope: string, key: string, place: string) => {
    if (chatScopeNow.current === scope && threadKeyRef.current === key) return;
    chatScopeNow.current = scope;
    abortChat();
    threadKeyRef.current = key;
    setThreadKey(key);
    updateThread(key, cur => {
      const end = cur[cur.length - 1]?.role === 'system' ? cur.slice(0, -1) : cur;
      const asked = askedScope.current[key];
      // Còn ở đúng chỗ vừa hỏi (hoặc khu chưa có câu hỏi): không cần phân cách.
      if (asked === undefined || asked === scope || !end.some(x => x.role !== 'system')) return end.length === cur.length ? cur : end;
      return [...end, { role: 'system', text: place }];
    });
  }, [abortChat, updateThread]);

  /** Rời khu vực: tắt âm thanh và hủy yêu cầu đang chờ. */
  const resetLocation = () => {
    stopAll();
    abortChat();
  };

  const placeName = useCallback((cfg: ChatCfg, l: Lang) => {
    const zone = cfg.context?.zone_id as ZoneId | undefined;
    if (!zone || !ZONE_TEXT[zone]) return '';
    return [ZONE_TEXT[zone].title[l], cfg.label].filter(Boolean).join(' › ');
  }, []);
  const langRef = useRef(lang);
  langRef.current = lang;
  const assistant = useMemo<AssistantApi>(() => ({
    register: cfg => {
      setChatCfg(cfg);
      changeChatScope(chatScope(cfg.context), threadOf(cfg.context), placeName(cfg, langRef.current) || tr(langRef.current, 'wholeSite'));
    },
    open: () => { setUnread(false); setChatOpen(true); },
  }), [changeChatScope, placeName]);
  /** P2.3: 👍/👎 cho một câu trả lời (gửi kèm câu hỏi, ngữ cảnh và phiên lúc trả lời). */
  const giveFeedback = (k: number, vote: 'up' | 'down') => {
    const talk = talks[k];
    if (!talk || talk.vote) return;
    const question = talks.slice(0, k).reverse().find(x => x.role === 'user')?.text ?? '';
    const thread = threadKeyRef.current;
    updateThread(thread, cur => cur.map((x, i) => (i === k ? { ...x, vote } : x)));
    portal('/chat/feedback', 'POST', { vote, language: talk.language ?? lang, session_id: talk.session, question,
      answer: talk.text, mode: talk.mode, context: talk.context }).catch(() => {
      updateThread(thread, cur => cur.map((x, i) => (i === k ? { ...x, vote: undefined } : x))); // gửi lỗi: cho bấm lại
    });
  };
  const closeChat = () => { stopListening(); setChatOpen(false); setHoldAutoPlay(false); };
  useEffect(() => {
    if (!fromQr) return;
    const url = new URL(window.location.href);
    url.searchParams.delete('from'); // tải lại trang không tự mở lại
    window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash);
    if (active) { setQrListen(true); assistant.open(); }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  /** Nút "Nghe thuyết minh" (cú chạm của khách cho phép phát): đóng chat và bấm nút phát của trang. */
  const listenFromQr = () => {
    setQrListen(false);
    closeChat();
    document.querySelector<HTMLButtonElement>('main .narration-play')?.click();
  };

  const setLang = (next: Lang) => {
    if (next === lang) return;
    stopAll(); // giọng đang đọc là ngôn ngữ cũ
    setLangState(next);
    saveLang(next);
    setNotice(tr(next, 'langChanged'));
  };
  const pickFirstLang = (next: Lang) => {
    saveLang(next);
    setAskLang(false);
    if (next !== lang) { stopAll(); setLangState(next); }
  };

  useEffect(() => () => { stopAll(); chatRequest.current?.abort(); if (copyTimer.current) clearTimeout(copyTimer.current); }, []);

  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => setNotice(''), 3200);
    return () => clearTimeout(id);
  }, [notice]);

  useEffect(() => {
    const sync = () => setFullscreen(!!document.fullscreenElement);
    sync();
    document.addEventListener('fullscreenchange', sync);
    return () => document.removeEventListener('fullscreenchange', sync);
  }, []);

  const toggleFullscreen = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch { setNotice(t('fullscreenFail')); }
  };

  const share = async () => {
    if (sharing) return;
    setSharing(true);
    try {
      if (navigator.share) await navigator.share({ title: active ? ZONE_TEXT[active.id].title[lang] : t('homeTitle'), url: location.href });
      else { await navigator.clipboard.writeText(location.href); setNotice(t('copied')); }
    } catch { /* người dùng huỷ */ } finally { setSharing(false); }
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      setCopied(true); setNotice(t('copied'));
      if (copyTimer.current) clearTimeout(copyTimer.current);
      copyTimer.current = setTimeout(() => setCopied(false), 1800);
    } catch { setNotice(t('copyFail')); }
  };

  const send = async (question = query) => {
    const context = chatCfgRef.current.context;
    const clean = question.trim();
    if (!clean || chatRequest.current) return;
    const thread = threadKeyRef.current;
    const session = sessionOf(thread);
    askedScope.current[thread] = chatScopeNow.current;
    const setTalks = (fn: (cur: Talk[]) => Talk[]) => updateThread(thread, fn);
    const suggestions = chatCfgRef.current.suggestions;
    const nextQuestions = (cur: Talk[], n: number) => remainingQuestions(suggestions, [...cur.filter(x => x.role === 'user').map(x => x.text), clean], n);
    if (isSmallTalk(clean)) {
      if (getAudio().key?.startsWith('chat:')) stopAll();
      stopListening();
      setQuery('');
      setTalks(cur => [...cur, { role: 'user', text: clean },
        { role: 'assistant', text: tr(lang, 'smallTalkReply'), language: lang, followUps: nextQuestions(cur, 3) }]);
      return;
    }
    if (getAudio().key?.startsWith('chat:')) stopAll(); // câu hỏi mới: dừng đọc câu trả lời trước
    stopListening();
    setTalks(cur => [...cur, { role: 'user', text: clean }]);
    setQuery('');
    setChatBusy(true);
    const controller = new AbortController();
    chatRequest.current = controller;
    try {
      let drafted = false;
      const result = await mgChatStream(clean, lang, session, draft => {
        if (controller.signal.aborted) return;
        drafted = true;
        // Bản nháp chỉ để hiện dần; TTS, 👍/👎, nguồn và lịch sử dùng câu chính thức trong gói `done`.
        const talk: Talk = { role: 'assistant', text: draft, language: lang, streaming: true, typing: true };
        setTalks(cur => (cur[cur.length - 1]?.streaming ? [...cur.slice(0, -1), talk] : [...cur, talk]));
      }, controller.signal, context, status => { if (!controller.signal.aborted) setChatStatus(status); });
      if (controller.signal.aborted) return;
      if (result.warnings?.includes('llm_error:llm_rate_limited')) {
        // Hết hạn mức model: không phải "thiếu tư liệu"; mời khách hỏi lại sau ít giây.
        setTalks(cur => [...cur.filter(x => !x.streaming), { role: 'assistant', text: tr(lang, 'rateLimited'), language: lang,
          retry: clean, retryAt: Date.now() + RATE_LIMIT_WAIT_MS, error: true }]);
        return;
      }
      if (result.insufficient_evidence || !result.answer.trim()) {
        setTalks(cur => cur.filter(talk => !talk.streaming));
        return;
      }
      // P2.2: LLM bận → câu thân thiện + nút "Thử lại" thay cho thông báo kỹ thuật của backend (dữ liệu nguồn giữ nguyên)
      const fallback = result.mode === 'extractive_fallback';
      setTalks(cur => [...cur.filter(x => !x.streaming), {
        role: 'assistant', text: fallback ? tr(lang, 'assistantBusy') : result.answer, language: lang,
        typing: drafted || undefined,
        retry: fallback ? clean : undefined, mode: result.mode, session, context,
        followUps: fallback ? undefined : nextQuestions(cur, 2),
        sources: result.sources.map((source, i) => ({ key: source.label, text: chatSourceLabel(source, lang, i + 1) })),
        images: result.images,
        excerpts: result.mode === 'extractive_fallback'
          ? result.sources.flatMap(s => s.content ? [`${isDebug() ? `[${s.label}] ` : ''}${cleanExcerpt(s.content)}`] : []) : undefined,
      }]);
      if (!chatOpenRef.current) setUnread(true);
    } catch (err) {
      if (controller.signal.aborted) return;
      const limited = err instanceof Error && err.message === 'llm_rate_limited';
      setTalks(cur => [...cur.filter(x => !x.streaming), limited
        ? { role: 'assistant', text: tr(lang, 'rateLimited'), retry: clean, retryAt: Date.now() + RATE_LIMIT_WAIT_MS, error: true }
        : { role: 'assistant', text: tr(lang, 'chatError'), error: true }]);
    } finally {
      if (chatRequest.current === controller) { chatRequest.current = null; setChatBusy(false); setChatStatus(''); }
    }
  };

  // Nhận dạng giọng nói: không có SpeechRecognition thì ẩn nút micro; ưu tiên xử lý cục bộ, không có thì dùng dịch vụ của trình duyệt.
  const SpeechCtor = useMemo(() => {
    const w = window as typeof window & { SpeechRecognition?: new () => any; webkitSpeechRecognition?: new () => any };
    return w.SpeechRecognition || w.webkitSpeechRecognition;
  }, []);
  const recognition = useRef<any>(null);
  const [listening, setListening] = useState(false);
  const [micNote, setMicNote] = useState(false);
  const stopListening = useCallback(() => { recognition.current?.abort?.(); recognition.current = null; setListening(false); }, []);
  useEffect(() => stopListening, [stopListening]);
  const speechInput = (cloud = false) => {
    if (recognition.current) { recognition.current.stop(); return; }
    if (!SpeechCtor) return;
    const rec = new SpeechCtor();
    const local = !cloud && 'processLocally' in rec;
    if (local) rec.processLocally = true;
    else {
      try { if (!localStorage.getItem('tm-speech-note')) { setMicNote(true); localStorage.setItem('tm-speech-note', '1'); } } catch { setMicNote(true); }
    }
    rec.lang = LANGS.find(l => l.id === lang)?.speech ?? 'vi-VN';
    rec.interimResults = true;
    rec.continuous = false;
    rec.onresult = (event: any) => {
      let text = '';
      for (let i = 0; i < event.results.length; i++) text += event.results[i][0].transcript;
      setQuery(text);
    };
    rec.onerror = (event: any) => {
      if (event?.error === 'no-speech' || event?.error === 'aborted') return;
      // máy chưa có gói nhận dạng cục bộ cho ngôn ngữ này → thử lại bằng dịch vụ của trình duyệt
      if (local && (event?.error === 'language-not-supported' || event?.error === 'service-not-allowed')) {
        rec.onend = null; recognition.current = null; setListening(false); speechInput(true); return;
      }
      setNotice(t('noSpeechInput'));
    };
    rec.onend = () => { if (recognition.current === rec) { recognition.current = null; setListening(false); } };
    try { rec.start(); recognition.current = rec; setListening(true); } catch { setNotice(t('noSpeechInput')); }
  };

  // Tự đọc câu trả lời mới (lưu tm-autoread); chỉ đọc câu đến sau khi bật.
  const [autoRead, setAutoRead] = useState(() => { try { return localStorage.getItem('tm-autoread') === '1'; } catch { return false; } });
  const readUpTo = useRef(0);
  const toggleAutoRead = () => {
    const next = !autoRead;
    setAutoRead(next);
    readUpTo.current = talks.length - (talks[talks.length - 1]?.streaming ? 1 : 0); // câu đang viết vẫn được đọc khi xong
    try { localStorage.setItem('tm-autoread', next ? '1' : '0'); } catch { /* ignore */ }
    if (!next && getAudio().key?.startsWith('chat:')) stopAll();
  };
  const readThread = useRef(threadKey);
  useEffect(() => {
    // Mở lại luồng của khu khác: không tự đọc lại câu trả lời cũ.
    if (readThread.current !== threadKey) { readThread.current = threadKey; readUpTo.current = talks.length; return; }
    if (talks.length < readUpTo.current) readUpTo.current = talks.length; // đã xoá hội thoại
    const k = talks.length - 1;
    const last = talks[k];
    if (!autoRead || talks.length <= readUpTo.current || last.streaming) return; // chỉ đọc câu chính thức
    readUpTo.current = talks.length;
    if (last.role === 'assistant' && !last.error) toggle(`chat:${k}`, plainAnswer(last.text), last.language ?? lang, chatVoice);
  }, [talks, threadKey, autoRead, lang, chatVoice]);

  useEffect(() => {
    if (!active) assistant.register({ placeholder: tr(lang, 'askPlaceholder'), suggestions: suggestedQuestions.home[lang] });
  }, [active, assistant, lang]);


  // Bản đồ 5 khu: nút tài khoản nằm cùng hàng nút như 4 khu, kèm vòng thời gian còn lại.
  const homeTools = <VisitToolbar fullscreen={fullscreen} sharing={sharing} copied={copied}
    onFullscreen={toggleFullscreen} onShare={share} onCopy={copy} onLanguage={setLang} extra={account?.('map')} />;

  const toast = notice && <div className="visit-notice" key={notice}><span role="status">{notice}</span><button type="button" className="visit-icon" onClick={() => setNotice('')} aria-label={t('close')}><X /></button></div>;
  const zt = (id: ZoneId) => ZONE_TEXT[id];
  // Cả 5 khu (Nhà trưng bày, Cầu, Kỳ đài, Tượng đài, Nhà Liên hợp): trợ lý ảo toàn màn hình, chat nằm ngay trong trang
  // (không có nút nổi / ngăn kéo). Bản đồ 5 khu giữ nút trợ lý nổi và ngăn kéo.
  const immersiveZone = !!active;
  const dockProps = { talks, busy: chatBusy, status: chatStatus, query, setQuery, onSend: (q?: string) => void send(q), onMic: SpeechCtor ? () => speechInput() : undefined,
    listening, micNote, autoRead, onAutoRead: toggleAutoRead, onFeedback: giveFeedback, onClear: resetChat, voice: chatVoice, scope: chatScope(chatCfg.context),
    chip: placeName(chatCfg, lang) || undefined, historyPlace: threadKey in ZONE_TEXT ? ZONE_TEXT[threadKey as ZoneId].title[lang] : t('wholeSite'), suggestions: chatCfg.suggestions, placeholder: chatCfg.placeholder || t('askPlaceholder') };
  const chatDrawer = chatOpen && !immersiveZone && (
    <Modal title={t('mapAssistant')} icon={<MessageCircle />} onClose={closeChat} className="chat-drawer">
      {toast}
      {qrListen && active && <button type="button" className="qr-listen" onClick={listenFromQr}><Volume2 aria-hidden="true" />{t('listenNarration')}</button>}
      <ChatDock {...dockProps} className="home-chat" />
    </Modal>
  );
  const launcher = !immersiveZone && <AssistantLauncher onOpen={assistant.open} unread={unread} onMap={!active} />;

  let page;
  if (!active) {
    const closePanel = () => setHomePanel(null);
    const panelTools = [
      { id: 'narration', label: t('mapNarration'), Icon: Volume2 },
      { id: 'photos', label: t('mapArchive'), Icon: ImageIcon },
      { id: 'stories', label: t('stories'), Icon: BookOpen },
      { id: 'places', label: t('mapPlaces'), Icon: MapPin },
      { id: 'portal', label: portalLabels[lang].title, Icon: Ticket },
    ] as const;
    page = (
      <main className={`home-page ${lang !== 'vi' ? 'tr' : ''} ${busy ? 'camera-busy' : ''}`} data-phase={navigation.phase} aria-busy={busy} {...(busy ? { inert: '' } : {})}>
        <MapCamera zone={navigation.zone} phase={navigation.phase} stageRef={mapRef}
          alt={zones.map(z => zt(z.id).title[lang]).join(', ')}
          header={<header className="home-heading">
            <div className="home-branding"><span>{t('homeKicker')}</span><h1>{t('homeTitle')}</h1>
              <small className="home-visited" data-progress={visited.length ? 'started' : 'empty'}>{visited.length ? '✓' : '◌'} <span className="visited-long">{t('visitedCount', { a: visited.length, b: zones.length })}</span>
                <span className="visited-short" aria-hidden="true">{visited.length}/{zones.length}</span></small></div>
            {homeTools}
          </header>}
          destinationsLabel={t('chooseDestination')} portrait={<NarratorGuide narrator={narrators.home} />}
          markers={zones.map((zone, i) => {
            const label = zt(zone.id).title[lang];
            return { id: zone.id, number: i + 1, visited: visited.includes(zone.id), visitedLabel: t('visited'), ...zone.hotspot, label, image: zone.image, description: zt(zone.id).short[lang],
              actionLabel: t('explore', { x: label }), onPreview: () => setHomePanel(zone), onSelect: () => openZone(zone) };
          })}>
          <nav className="home-resources" aria-label={t('resources')}>
            {panelTools.map(({ id, label, Icon }) => (
              <button key={id} type="button" className="visit-action"
                aria-haspopup="dialog" aria-label={label} title={label}
                data-map-directory={id === 'places' ? '' : undefined} onClick={() => id === 'portal' ? go('/tickets') : setHomePanel(id)}>
                <Icon aria-hidden="true" /><span>{label}</span>
                {id === 'stories' && <span className="map-compact-label">{t('tabStories')}</span>}
              </button>
            ))}
          </nav>
        </MapCamera>
        {!chatOpen && toast}
        {homePanel === 'narration' && <Modal title={t('mapNarration')} icon={<Volume2 />} onClose={closePanel} onMap>
          <div className="map-panel-copy"><HomeNarrationButton lang={lang} /><p>{t('homeIntroText')}</p></div>
        </Modal>}
        {homePanel === 'photos' && <PhotosModal onClose={closePanel} onMap />}
        {homePanel === 'stories' && <StoriesModal onClose={closePanel} voice={narrators.home.voice} onMap />}
        {(homePanel === 'places' || (homePanel && typeof homePanel === 'object')) && (
          <Modal title={homePanel === 'places' ? t('chooseDestination') : zt(homePanel.id).title[lang]} icon={<MapPin />} onClose={closePanel} onMap>
            {homePanel === 'places' ? (
              <div className="map-place-list">
                {zones.map((zone, i) => (
                  <button key={zone.id} type="button" className="home-place-card" onClick={() => setHomePanel(zone)}>
                    <span className="home-place-no" aria-hidden="true">{i + 1}</span><img src={zone.image} alt="" />
                    <span><strong>{zt(zone.id).title[lang]}{visited.includes(zone.id) && <span className="place-visited"> ✓<span className="sr-only"> ({t('visited')})</span></span>}</strong><small>{zt(zone.id).short[lang]}</small></span>
                    <ChevronRight aria-hidden="true" />
                  </button>
                ))}
              </div>
            ) : (
              <div className="map-panel-copy">
                <img className="map-place-image" src={homePanel.image} alt={zt(homePanel.id).title[lang]} />
                <p>{zt(homePanel.id).description[lang]}</p>
                <ul className="map-place-highlights">{zt(homePanel.id).highlights[lang].map(h => <li key={h}>{h}</li>)}</ul>
                <button type="button" className="visit-action" onClick={() => { closePanel(); openZone(homePanel); }}>
                  {t('explore', { x: zt(homePanel.id).title[lang] })}<ChevronRight aria-hidden="true" />
                </button>
              </div>
            )}
          </Modal>
        )}
      </main>
    );
  } else {
    const onNext = (id: ZoneId) => { const z = zones.find(x => x.id === id); if (z) openZone(z); };
    const immersive: ImmersiveProps = {
      chat: dockProps,
      tools: ({ onListen, listening: narrating, onMap, mapLabel }) => <VisitToolbar variant="round" fullscreen={fullscreen} sharing={sharing} copied={copied}
        onFullscreen={toggleFullscreen} onShare={share} onCopy={copy} onLanguage={setLang} onMap={onMap ?? backHome} mapLabel={mapLabel}
        onListen={onListen} listening={narrating} extra={account?.('toolbar')} />,
    };
    page = (
      <>
        {active.id === 'museum' && <MuseumTopics key={active.id} onBack={backHome} onNext={onNext} immersive={immersive} />}
        {(active.id === 'bridge' || active.id === 'flag') && <StoryZoneView key={active.id} onBack={backHome} onNext={onNext} immersive={immersive} zoneId={active.id} background={active.image} />}
        {(active.id === 'monument' || active.id === 'union') && <PlaceView key={active.id} onBack={backHome} onNext={onNext} immersive={immersive} zoneId={active.id} />}
      </>
    );
  }
  return (
    <LangContext.Provider value={lang}>
      <AssistantContext.Provider value={assistant}><AutoPlayContext.Provider value={!holdAutoPlay}>
        {active && (!chatOpen || immersiveZone) && toast}{page}{launcher}{chatDrawer}
        {askLang && <LanguageDialog current={lang} onPick={pickFirstLang} />}
      </AutoPlayContext.Provider></AssistantContext.Provider>
    </LangContext.Provider>
  );
}

