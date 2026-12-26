import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { BookOpen, ChevronRight, ExternalLink, Image as ImageIcon, MapPin, MessageCircle, Navigation, Pause, Sparkles, Ticket, Volume2, X } from 'lucide-react';
import { SITE_LOCATION, googleMapsDirectionsUrl, googleMapsEmbedUrl, googleMapsUrl, tourOrder, zones, type Zone, type ZoneId } from './data';
import { narrators } from './guides';
import MuseumTopics from './Museum';
import { MapCamera } from './MapCamera';
import { useZoneNavigation } from './useZoneNavigation';
import { isSmallTalk, remainingQuestions, suggestedQuestions } from './suggestedQuestions';
import { PlaceView, StoryZoneView } from './Zones';
import ChatDock, { type ChatDraft, type Talk } from './ChatDock';
import { AssistantContext, AssistantLauncher, InlineChatContext, chatScope, type AssistantApi, type ChatCfg } from './Assistant';
import { AutoPlayContext, useAudio } from './Narration';
import { Modal, PhotosModal, StoriesModal } from './common';
import VisitToolbar from './VisitToolbar';
import VisitDialog from './VisitDialog';
import { portalLabels } from './VisitPortal';
import { go } from './navigation';
import { portal } from './visitPortalApi';
import { getAudio, pause, playFile, resume, setMuted, stopAll, toggle } from './audio';
import { cleanExcerpt, groupChatSources, isDebug, mgChatDelete, mgChatDeleteAll, mgChatDetail, mgChatList, mgChatStream, type ChatTurnView } from './mg';
import { LangContext, LANGS, tr, ZONE_TEXT, type Lang } from './i18n';

const INLINE_CHAT_QUERY = '(min-width: 1024px)';
/** Bật chat (mở, gõ, nói, gửi câu hỏi): dừng mọi giọng đang đọc để khách tập trung vào cuộc trò chuyện. */
const stopNarration = () => { const { status } = getAudio(); if (status === 'playing' || status === 'loading' || status === 'paused') stopAll(); };
const newSession = () => `tm-${Math.random().toString(36).slice(2, 12)}`;
const CONV_KEY = 'tm-chat-conv';
const storedConversation = () => { try { return sessionStorage.getItem(CONV_KEY); } catch { return null; } };
/** Một lượt đã lưu → hai dòng chat (câu hỏi, câu trả lời kèm nguồn, ảnh, nút điều hướng) như lúc hỏi. */
const turnToTalks = (turn: ChatTurnView): Talk[] => {
  const language: Lang = turn.language === 'en' || turn.language === 'zh' ? turn.language : 'vi';
  return [{ role: 'user', text: turn.question },
    { role: 'assistant', text: turn.answer, language, insufficient: turn.insufficient_evidence, mode: turn.mode,
      context: turn.context ?? undefined, sources: groupChatSources(turn.sources ?? [], language),
      images: turn.images ?? [], navigation: turn.navigation ?? [],
      followUps: turn.suggestions?.length ? turn.suggestions : undefined }];
};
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
const saveLang = (l: Lang) => { try { localStorage.setItem('tm-lang', l); } catch { /* ignore */ } };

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
      toggle(key, tr(lang, 'homeIntroText'), lang, narrators.home.voice);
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

export default function App() {
  const [homePanel, setHomePanel] = useState<HomePanel>(null);
  const [routeTab, setRouteTab] = useState<'all' | 'north' | 'south'>('all');
  // điểm đang được trỏ tới ở ghim bản đồ hoặc dòng lộ trình: hai nơi sáng lên cùng lúc
  const [linkedZone, setLinkedZone] = useState<string | null>(null);
  const [lang, setLangState] = useState<Lang>(() => storedLang() ?? guessLang());
  const [askLang, setAskLang] = useState(() => storedLang() === null);
  const [fullscreen, setFullscreen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [talks, setTalks] = useState<Talk[]>([]);
  const [chatBusy, setChatBusy] = useState(false);
  // Bản nháp đang stream (chưa kiểm nguồn): gộp cập nhật theo khung hình để không render lại App sau mỗi token.
  const [chatDraft, setChatDraft] = useState<ChatDraft | null>(null);
  const draftRef = useRef<ChatDraft | null>(null);
  const draftFrame = useRef(0);
  const pushDraft = useCallback((next: ChatDraft | null) => {
    draftRef.current = next;
    if (next === null) { cancelAnimationFrame(draftFrame.current); draftFrame.current = 0; setChatDraft(null); return; }
    if (!draftFrame.current) draftFrame.current = requestAnimationFrame(() => { draftFrame.current = 0; setChatDraft(draftRef.current); });
  }, []);
  const [query, setQuery] = useState('');
  const [notice, setNotice] = useState('');
  const [chatOpen, setChatOpen] = useState(false);
  // Mở từ mã QR tại hiện trường (?from=qr): tự mở trợ lý với gợi ý của điểm đó; không tự phát (trình duyệt chặn autoplay).
  const [fromQr] = useState(() => new URLSearchParams(window.location.search).get('from') === 'qr');
  const [qrListen, setQrListen] = useState(false);
  const [holdAutoPlay, setHoldAutoPlay] = useState(fromQr);
  const [unread, setUnread] = useState(false);
  const [chatCfg, setChatCfg] = useState<ChatCfg>({ placeholder: '' });
  const chatOpenRef = useRef(false);
  const chatCfgRef = useRef(chatCfg);
  chatOpenRef.current = chatOpen;
  chatCfgRef.current = chatCfg;
  const { active, openZone, backHome, mapRef, navigation, busy } = useZoneNavigation<Zone>(zones, {
    onStart: () => resetLocation(),
    onNavigate: () => { resetLocation(); setHomePanel(null); setChatOpen(false); setHoldAutoPlay(false); setQrListen(false); setNotice(''); },
  });
  const chatRequest = useRef<AbortController | null>(null);
  // conv: cuộc trò chuyện đã lưu trong lịch sử tài khoản (null = sẽ tạo cuộc mới ở câu hỏi kế tiếp).
  const chatSession = useRef<{ scope: string; id: string; conv: string | null }>({ scope: '', id: newSession(), conv: storedConversation() });
  const copyTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const t = useCallback((k: Parameters<typeof tr>[1], v?: Record<string, string | number>) => tr(lang, k, v), [lang]);

  // Máy tính (≥1024px): khung chat nằm luôn trong panel trợ lý của bản đồ và của từng khu vực, không mở hộp thoại.
  const [wide, setWide] = useState(() => typeof window.matchMedia === 'function' && window.matchMedia(INLINE_CHAT_QUERY).matches);
  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return;
    const mq = window.matchMedia(INLINE_CHAT_QUERY);
    const sync = () => setWide(mq.matches);
    sync();
    mq.addEventListener?.('change', sync);
    return () => mq.removeEventListener?.('change', sync);
  }, []);
  const inlineChat = wide;
  const inlineChatRef = useRef(false);
  inlineChatRef.current = inlineChat;
  useEffect(() => { if (inlineChat) setChatOpen(false); }, [inlineChat]);
  /** Mở khung chat: máy tính chỉ đưa con trỏ vào ô hỏi trong panel; màn hẹp mở hộp thoại. */
  const showChat = useCallback((focus = false) => {
    if (!inlineChatRef.current) { setChatOpen(true); return; }
    if (focus) requestAnimationFrame(() => document.querySelector<HTMLInputElement>('.guide-chat .chat-form input')?.focus());
  }, []);

  useEffect(() => { document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang; }, [lang]);

  /** Hủy câu hỏi đang chờ và dừng giọng đọc câu trả lời; giữ nguyên lịch sử. */
  const abortChat = useCallback(() => {
    chatRequest.current?.abort();
    chatRequest.current = null;
    if (getAudio().key?.startsWith('chat:')) stopAll();
    setChatBusy(false);
    pushDraft(null);
  }, [pushDraft]);

  const setConversation = (id: string | null) => {
    chatSession.current.conv = id;
    try { if (id) sessionStorage.setItem(CONV_KEY, id); else sessionStorage.removeItem(CONV_KEY); } catch { /* ignore */ }
  };

  const resetChat = useCallback(() => {
    abortChat();
    chatSession.current.id = newSession();
    setConversation(null);
    setTalks([]);
    setQuery('');
  }, [abortChat]);

  /** Mở lại một cuộc trò chuyện đã lưu: hiện lại các lượt hỏi–đáp và hỏi tiếp trong đúng cuộc đó. */
  const openConversation = useCallback(async (id: string, quiet = false) => {
    try {
      const detail = await mgChatDetail(id);
      abortChat();
      chatSession.current.id = newSession();
      setConversation(detail.id);
      setTalks(detail.turns.flatMap(turnToTalks));
      setQuery('');
    } catch {
      if (quiet) setConversation(null); else setNotice(tr(langRef.current, 'historyError'));
    }
  }, [abortChat]);

  // Tải lại trang: mở lại cuộc trò chuyện đang dở của phiên trình duyệt này.
  useEffect(() => {
    const id = chatSession.current.conv;
    if (id) void openConversation(id, true);
  }, [openConversation]);

  const chatHistory = useMemo(() => ({
    list: mgChatList,
    open: (id: string) => openConversation(id),
    remove: async (id: string) => { await mgChatDelete(id); if (chatSession.current.conv === id) resetChat(); },
    removeAll: async () => { await mgChatDeleteAll(); resetChat(); },
    current: () => chatSession.current.conv,
  }), [openConversation, resetChat]);

  /** Đổi khu vực / hiện vật: giữ phiên backend trong cùng khu (để hiểu câu hỏi nối tiếp), đổi khu mới tạo phiên mới; lịch sử giữ lại kèm dòng phân cách. */
  const changeChatScope = useCallback((scope: string, place: string) => {
    if (chatSession.current.scope === scope) return;
    const prevZone = chatSession.current.scope.split('/')[0];
    const nextZone = scope.split('/')[0];
    chatSession.current.scope = scope;
    abortChat();
    if (prevZone !== nextZone) { chatSession.current.id = newSession(); setConversation(null); }
    setTalks(cur => {
      if (!cur.some(x => x.role !== 'system')) return cur;
      const sep: Talk = { role: 'system', text: place };
      return cur[cur.length - 1]?.role === 'system' ? [...cur.slice(0, -1), sep] : [...cur, sep];
    });
  }, [abortChat]);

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
  const voiceReady = typeof window !== 'undefined' && ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window);
  /** Hàm mới nhất cho ô hỏi ở panel người hướng dẫn (send/speechInput đổi theo mỗi lần render). */
  const dockActions = useRef({ ask: (_: string) => {}, listen: () => {} });
  const assistant = useMemo<AssistantApi>(() => ({
    ask: question => { stopNarration(); setUnread(false); showChat(); dockActions.current.ask(question); },
    listen: voiceReady ? () => { stopNarration(); setUnread(false); showChat(); dockActions.current.listen(); } : undefined,
    register: cfg => {
      setChatCfg(cfg);
      changeChatScope(chatScope(cfg.context), placeName(cfg, langRef.current) || tr(langRef.current, 'wholeSite'));
    },
    open: () => { stopNarration(); setUnread(false); showChat(true); },
  }), [changeChatScope, placeName, voiceReady, showChat]);
  /** P2.3: 👍/👎 cho một câu trả lời (gửi kèm câu hỏi, ngữ cảnh và phiên lúc trả lời). */
  const giveFeedback = (k: number, vote: 'up' | 'down') => {
    const talk = talks[k];
    if (!talk || talk.vote) return;
    const question = talks.slice(0, k).reverse().find(x => x.role === 'user')?.text ?? '';
    setTalks(cur => cur.map((x, i) => (i === k ? { ...x, vote } : x)));
    portal('/chat/feedback', 'POST', { vote, language: talk.language ?? lang, session_id: talk.session, question,
      answer: talk.text, mode: talk.mode, context: talk.context }).catch(() => {
      setTalks(cur => cur.map((x, i) => (i === k ? { ...x, vote: undefined } : x))); // gửi lỗi: cho bấm lại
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
    stopNarration(); // câu hỏi mới: dừng thuyết minh và giọng đọc câu trả lời trước
    stopListening();
    setTalks(cur => [...cur, { role: 'user', text: clean }]);
    setQuery('');
    setChatBusy(true);
    const controller = new AbortController();
    chatRequest.current = controller;
    try {
      const draftOf = (patch: Partial<ChatDraft>) => {
        if (!controller.signal.aborted) pushDraft({ text: '', ...draftRef.current, ...patch });
      };
      const result = await mgChatStream(clean, lang, chatSession.current.id, {
        onDraft: text => draftOf({ text }), onStatus: status => draftOf({ status }),
      }, controller.signal, context, chatSession.current.conv);
      if (controller.signal.aborted) return;
      if (result.conversation_id) setConversation(result.conversation_id);
      // P2.2: LLM bận → câu thân thiện + nút "Thử lại" thay cho thông báo kỹ thuật của backend (dữ liệu nguồn giữ nguyên)
      const fallback = result.mode === 'extractive_fallback';
      // Backend trả lời theo ngôn ngữ câu hỏi khi đủ rõ (hỏi tiếng Việt trên giao diện EN): giọng đọc và nhãn nguồn theo đó
      const answerLang: Lang = result.language === 'vi' || result.language === 'en' || result.language === 'zh' ? result.language : lang;
      setTalks(cur => [...cur, {
        role: 'assistant', text: fallback ? tr(answerLang, 'assistantBusy') : result.answer, language: answerLang, insufficient: result.insufficient_evidence,
        retry: fallback ? clean : undefined, mode: result.mode, session: chatSession.current.id, context,
        followUps: result.suggestions?.length ? result.suggestions : result.insufficient_evidence || fallback ? undefined : nextQuestions(cur, 2),
        sources: groupChatSources(result.sources, answerLang),
        images: result.images,
        navigation: result.navigation,
        excerpts: result.mode === 'extractive_fallback'
          ? result.sources.flatMap(s => s.content ? [`${isDebug() ? `[${s.label}] ` : ''}${cleanExcerpt(s.content)}`] : []) : undefined,
      }]);
      if (!chatOpenRef.current && !inlineChatRef.current) setUnread(true);
    } catch {
      if (controller.signal.aborted) return;
      setTalks(cur => [...cur, { role: 'assistant', text: tr(lang, 'chatError'), error: true }]);
    } finally {
      if (chatRequest.current === controller) { chatRequest.current = null; setChatBusy(false); pushDraft(null); }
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

  dockActions.current = {
    ask: question => { if (chatRequest.current) setQuery(question); else void send(question); },
    listen: () => { if (!recognition.current) speechInput(); },
  };

  // Tự đọc câu trả lời mới (lưu tm-autoread); chỉ đọc câu đến sau khi bật.
  const [autoRead, setAutoRead] = useState(() => { try { return localStorage.getItem('tm-autoread') === '1'; } catch { return false; } });
  const readUpTo = useRef(0);
  const toggleAutoRead = () => {
    const next = !autoRead;
    setAutoRead(next);
    readUpTo.current = talks.length;
    try { localStorage.setItem('tm-autoread', next ? '1' : '0'); } catch { /* ignore */ }
    if (!next && getAudio().key?.startsWith('chat:')) stopAll();
  };
  useEffect(() => {
    if (talks.length < readUpTo.current) readUpTo.current = talks.length; // đã xoá hội thoại
    if (!autoRead || talks.length <= readUpTo.current) return;
    readUpTo.current = talks.length;
    const k = talks.length - 1;
    const last = talks[k];
    if (last.role === 'assistant' && !last.error) toggle(`chat:${k}`, last.text, last.language ?? lang);
  }, [talks, autoRead, lang]);

  useEffect(() => {
    if (!active) assistant.register({ placeholder: tr(lang, 'askPlaceholder'), suggestions: suggestedQuestions.home[lang] });
  }, [active, assistant, lang]);


  const tools = <VisitToolbar fullscreen={fullscreen} sharing={sharing} copied={copied} autoRead={autoRead} onAutoRead={toggleAutoRead}
    onFullscreen={toggleFullscreen} onShare={share} onCopy={copy} onLanguage={setLang} showAccount accountDetail={!active} />;

  const toast = notice && <div className="visit-notice" key={notice}><span role="status">{notice}</span><button type="button" className="visit-icon" onClick={() => setNotice('')} aria-label={t('close')}><X /></button></div>;
  const zt = (id: ZoneId) => ZONE_TEXT[id];
  const dock = (className: string) => (
    <ChatDock talks={talks} busy={chatBusy} draft={chatDraft} query={query} setQuery={setQuery} onSend={q => void send(q)} onMic={SpeechCtor ? () => speechInput() : undefined}
      listening={listening} micNote={micNote} onFeedback={giveFeedback}
      onClear={resetChat} scope={chatScope(chatCfg.context)} history={chatHistory}
      suggestions={chatCfg.suggestions} placeholder={chatCfg.placeholder || t('askPlaceholder')} className={className} onActivate={stopNarration} />
  );
  const chatDrawer = chatOpen && (
    <Modal title={t('mapAssistant')} icon={<MessageCircle />} onClose={closeChat} className="chat-drawer">
      {toast}
      {qrListen && active && <button type="button" className="qr-listen" onClick={listenFromQr}><Volume2 aria-hidden="true" />{t('listenNarration')}</button>}
      {dock('home-chat')}
    </Modal>
  );
  const launcher = <AssistantLauncher onOpen={assistant.open} unread={unread} onMap={!active}
    label={active ? t(narrators[active.id].ask) : undefined} />;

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
    const startZone = zones.find(z => z.id === tourOrder[0]);
    const routeZones = zones.filter(z => routeTab === 'all' || z.bank === 'both' || z.bank === routeTab);
    const guideText = (() => {
      const [before, after = ''] = t('guideStart', { x: '\u0000' }).split('\u0000');
      return <>{before}{startZone && <b>{zt(startZone.id).title[lang]}</b>}{after}</>;
    })();
    page = (
      <main className={`home-page ${lang !== 'vi' ? 'tr' : ''} ${busy ? 'camera-busy' : ''}`} data-phase={navigation.phase} aria-busy={busy} {...(busy ? { inert: '' } : {})}>
        <header className="topbar home-topbar">
          <span className="topbar-logo">{t('brand')}</span>
          <span className="home-kicker">{t('homeKicker')}</span>
          {tools}
        </header>
        <div className="home-grid">
          <section className="content-card home-card">
            <p className="zone-crumb home-crumb">{t('map')}</p>
            <div className="zone-heading home-heading">
              <h1>{t('homeTitle')}</h1>
              <span className="label-chip">{t('mapBadge')}</span>
            </div>
            <figure className="art-frame home-frame">
              <MapCamera zone={navigation.zone} phase={navigation.phase} stageRef={mapRef}
                alt={`${t('mapPhotoAlt')}: ${zones.map(z => zt(z.id).title[lang]).join(', ')}`} compassLabel={t('mapNorth')}
                overlay={<>
                  <span className="home-map-river" aria-hidden="true">{t('mapRiver')}</span>
                  <span className="home-map-bank south" aria-hidden="true">{t('mapSouthBank')}</span>
                  <span className="home-map-bank north" aria-hidden="true">{t('mapNorthBank')}</span>
                </>}
                markers={zones.map((zone, i) => ({
                  id: zone.id, number: i + 1, ...zone.hotspot, label: zt(zone.id).title[lang],
                  onPreview: () => setHomePanel(zone), linked: zone.id === linkedZone,
                  onLink: (on: boolean) => setLinkedZone(on ? zone.id : null),
                }))} />
            </figure>
            <nav className="home-resources" aria-label={t('resources')}>
              {panelTools.map(({ id, label, Icon }) => (
                <button key={id} type="button" className="home-resource"
                  aria-haspopup={id === 'portal' ? undefined : 'dialog'} aria-label={label} title={label}
                  data-map-directory={id === 'places' ? '' : undefined} onClick={() => id === 'portal' ? go('/tickets') : setHomePanel(id)}>
                  <Icon aria-hidden="true" /><span>{label}</span>
                  {id === 'stories' && <span className="map-compact-label" aria-hidden="true">{t('tabStories')}</span>}
                </button>
              ))}
            </nav>
          </section>
          <aside className="side-column home-side">
            <section className="panel home-route" aria-labelledby="home-route-title">
              <h2 className="panel-title" id="home-route-title">{t('routeTitle')}</h2>
              <div className="tabs" role="tablist" aria-label={t('routeTitle')}>
                {(['all', 'north', 'south'] as const).map(id => (
                  <button key={id} type="button" role="tab" aria-selected={routeTab === id} aria-controls="home-route-panel" onClick={() => setRouteTab(id)}>
                    {t(id === 'all' ? 'routeAll' : id === 'north' ? 'bankNorth' : 'bankSouth')}
                  </button>
                ))}
              </div>
              <div id="home-route-panel" role="tabpanel" className="panel-body home-route-body"><ul className="panel-list home-route-list" aria-label={t('chooseDestination')}>
                {routeZones.map(zone => {
                  const label = zt(zone.id).title[lang];
                  return (
                    <li key={zone.id}>
                      <button type="button" className="panel-row home-route-row" data-zone={zone.id}
                        data-linked={zone.id === linkedZone || undefined}
                        onMouseEnter={() => setLinkedZone(zone.id)} onMouseLeave={() => setLinkedZone(null)}
                        onFocus={() => setLinkedZone(zone.id)} onBlur={() => setLinkedZone(null)}
                        onClick={() => openZone(zone)} aria-label={t('explore', { x: label })}>
                        <span className="home-route-no" aria-hidden="true">{zones.indexOf(zone) + 1}</span>
                        <img src={zone.thumb} alt="" loading="lazy" />
                        <span className="home-route-text"><strong>{label}</strong><small>{zt(zone.id).short[lang]}</small></span>
                        <ChevronRight className="home-route-go" aria-hidden="true" />
                      </button>
                    </li>
                  );
                })}
              </ul></div>
            </section>
            <section className="panel home-guide" aria-labelledby="home-guide-title">
              <h2 className="panel-title" id="home-guide-title">{t('guidePanelTitle')}</h2>
              {!(inlineChat && (talks.length || chatBusy)) && <p className="home-guide-message"><span className="home-guide-face" aria-hidden="true"><Sparkles /></span><span>{guideText}</span></p>}
              {!(inlineChat && (talks.length || chatBusy)) && <div className="home-guide-chips" role="group" aria-label={t('suggestions')}>
                {suggestedQuestions.home[lang].map(q => <button key={q} type="button" className="panel-chip" onClick={() => assistant.ask(q)}>{q}</button>)}
              </div>}
              {inlineChat ? dock('home-chat guide-chat') : <>
                <button type="button" className={`home-ask${unread ? ' has-unread' : ''}`} onClick={assistant.open} aria-haspopup="dialog">
                  <span className="home-ask-hint">{t('askPlaceholder')}</span>
                  <span className="home-ask-go"><MessageCircle aria-hidden="true" />{t('askAssistant')}</span>
                </button>
              </>}
            </section>
          </aside>
        </div>
        {!chatOpen && toast}
        {homePanel === 'narration' && <Modal title={t('mapNarration')} icon={<Volume2 />} onClose={closePanel} onMap>
          <div className="map-panel-copy"><HomeNarrationButton lang={lang} /><p>{t('homeIntroText')}</p></div>
        </Modal>}
        {homePanel === 'photos' && <PhotosModal onClose={closePanel} onMap />}
        {homePanel === 'stories' && <StoriesModal onClose={closePanel} voice={narrators.home.voice} onMap />}
        {(homePanel === 'places' || (homePanel && typeof homePanel === 'object')) && (
          <Modal title={homePanel === 'places' ? t('chooseDestination') : zt(homePanel.id).title[lang]} icon={<MapPin />} onClose={closePanel} onMap>
            {homePanel === 'places' ? (
              <div className="map-places-body">
                <div className="map-place-list">
                  {zones.map((zone, i) => (
                    <button key={zone.id} type="button" className="home-place-card" onClick={() => setHomePanel(zone)}>
                      <span className="home-place-no" aria-hidden="true">{i + 1}</span><img src={zone.thumb} alt="" />
                      <span><strong>{zt(zone.id).title[lang]}</strong><small>{zt(zone.id).short[lang]}</small></span>
                      <ChevronRight aria-hidden="true" />
                    </button>
                  ))}
                </div>
                <section className="map-gmaps-card" aria-label={t('siteAddressLabel')}>
                  <div className="map-gmaps-head">
                    <MapPin aria-hidden="true" />
                    <div>
                      <strong>{t('siteAddressLabel')}</strong>
                      <p>{t('siteAddress')}</p>
                    </div>
                  </div>
                  <iframe
                    className="map-gmaps-embed"
                    src={googleMapsEmbedUrl(SITE_LOCATION.query, lang, 16)}
                    title={t('googleMapsEmbedTitle', { x: t('homeKicker') })}
                    loading="lazy"
                    referrerPolicy="no-referrer-when-downgrade"
                  />
                  <div className="map-gmaps-actions">
                    <a className="visit-action map-gmaps-link" href={SITE_LOCATION.shareUrl} target="_blank" rel="noopener noreferrer">
                      <ExternalLink aria-hidden="true" />{t('openGoogleMaps')}
                    </a>
                    <a className="visit-action map-gmaps-link" href={googleMapsDirectionsUrl(SITE_LOCATION.query)} target="_blank" rel="noopener noreferrer">
                      <Navigation aria-hidden="true" />{t('directionsGoogleMaps')}
                    </a>
                  </div>
                </section>
              </div>
            ) : (
              <div className="map-panel-copy">
                <img className="map-place-image" src={homePanel.image} alt={zt(homePanel.id).title[lang]} />
                <p>{zt(homePanel.id).description[lang]}</p>
                <ul className="map-place-highlights">{zt(homePanel.id).highlights[lang].map(h => <li key={h}>{h}</li>)}</ul>
                <section className="map-gmaps-card" aria-label={t('siteAddressLabel')}>
                  <div className="map-gmaps-head">
                    <MapPin aria-hidden="true" />
                    <div>
                      <strong>{t('siteAddressLabel')}</strong>
                      <p>{zt(homePanel.id).address[lang]}</p>
                    </div>
                  </div>
                  <iframe
                    className="map-gmaps-embed"
                    src={googleMapsEmbedUrl(homePanel.mapsQuery, lang, 17)}
                    title={t('googleMapsEmbedTitle', { x: zt(homePanel.id).title[lang] })}
                    loading="lazy"
                    referrerPolicy="no-referrer-when-downgrade"
                  />
                  <div className="map-gmaps-actions">
                    <a className="visit-action map-gmaps-link" href={homePanel.mapsUrl ?? googleMapsUrl(homePanel.mapsQuery)} target="_blank" rel="noopener noreferrer">
                      <ExternalLink aria-hidden="true" />{t('openGoogleMaps')}
                    </a>
                    <a className="visit-action map-gmaps-link" href={googleMapsDirectionsUrl(homePanel.mapsQuery)} target="_blank" rel="noopener noreferrer">
                      <Navigation aria-hidden="true" />{t('directionsGoogleMaps')}
                    </a>
                  </div>
                </section>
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
    const common = { onBack: backHome, tools, onNext };
    page = (
      <>
        {active.id === 'museum' && <MuseumTopics key={active.id} {...common} />}
        {(active.id === 'bridge' || active.id === 'flag') && <StoryZoneView key={active.id} {...common} zoneId={active.id} />}
        {(active.id === 'monument' || active.id === 'union' || active.id === 'donbienphong') && <PlaceView key={active.id} {...common} zoneId={active.id} />}
      </>
    );
  }
  return (
    <LangContext.Provider value={lang}>
      <AssistantContext.Provider value={assistant}><AutoPlayContext.Provider value={!holdAutoPlay}>
        <InlineChatContext.Provider value={inlineChat && active ? dock('guide-chat') : null}>{page}</InlineChatContext.Provider>{active && !chatOpen && toast}{launcher}{chatDrawer}
        {askLang && <LanguageDialog current={lang} onPick={pickFirstLang} />}
      </AutoPlayContext.Provider></AssistantContext.Provider>
    </LangContext.Provider>
  );
}

