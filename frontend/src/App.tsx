import { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpen, ChevronRight, Image as ImageIcon, MapPin, MessageCircle, Pause, Ticket, Volume2, X } from 'lucide-react';
import { zones, type Zone, type ZoneId } from './data';
import { narrators } from './guides';
import MuseumTopics from './Museum';
import { MapCamera } from './MapCamera';
import { useZoneNavigation } from './useZoneNavigation';
import { suggestedQuestions } from './suggestedQuestions';
import { PlaceView, StoryZoneView } from './Zones';
import ChatDock, { type Talk } from './ChatDock';
import { NarratorGuide } from './Guide';
import { useAudio } from './Narration';
import { Modal, PhotosModal, StoriesModal } from './common';
import VisitToolbar from './VisitToolbar';
import VisitPortal, { portalLabels } from './VisitPortal';
import { getAudio, pause, playFile, resume, setMuted, stopAll, toggle } from './audio';
import { chatSourceLabel, mgChat, type VisitContext } from './mg';
import { LangContext, LANGS, tr, ZONE_TEXT, type Lang } from './i18n';

const newSession = () => `tm-${Math.random().toString(36).slice(2, 12)}`;
const homeAudioSource = '/audio/home-introduction.mp3';
type HomePanel = 'narration' | 'photos' | 'stories' | 'assistant' | 'places' | 'portal' | Zone | null;

const savedLang = (): Lang => {
  try { const v = localStorage.getItem('tm-lang'); if (v === 'vi' || v === 'en' || v === 'zh') return v; } catch { /* storage có thể bị chặn */ }
  return 'vi';
};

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
  const [lang, setLangState] = useState<Lang>(savedLang);
  const [fullscreen, setFullscreen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [talks, setTalks] = useState<Talk[]>([]);
  const [chatBusy, setChatBusy] = useState(false);
  const [query, setQuery] = useState('');
  const [notice, setNotice] = useState('');
  const { active, openZone, backHome, mapRef, navigation, busy } = useZoneNavigation<Zone>(zones, {
    onStart: () => resetLocation(),
    onNavigate: () => { resetLocation(); setHomePanel(null); setNotice(''); },
  });
  const chatRequest = useRef<AbortController | null>(null);
  const chatSession = useRef({ scope: '', id: newSession() });
  const copyTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const t = useCallback((k: Parameters<typeof tr>[1], v?: Record<string, string | number>) => tr(lang, k, v), [lang]);

  useEffect(() => { document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang; }, [lang]);

  const resetChat = useCallback(() => {
    chatRequest.current?.abort();
    chatRequest.current = null;
    chatSession.current.id = newSession();
    if (getAudio().key?.startsWith('chat:')) stopAll();
    setChatBusy(false);
    setTalks([]);
    setQuery('');
  }, []);

  const changeChatScope = useCallback((scope: string) => {
    if (chatSession.current.scope === scope) return;
    chatSession.current.scope = scope;
    resetChat();
  }, [resetChat]);

  /** Rời khu vực: tắt âm thanh và hủy hội thoại, kể cả yêu cầu đang chờ. */
  const resetLocation = () => {
    stopAll();
    resetChat();
  };

  const setLang = (next: Lang) => {
    if (next === lang) return;
    stopAll(); // giọng đang đọc là ngôn ngữ cũ
    setLangState(next);
    try { localStorage.setItem('tm-lang', next); } catch { /* ignore */ }
    setNotice(tr(next, 'langChanged'));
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

  const send = async (question = query, context?: VisitContext) => {
    const clean = question.trim();
    if (!clean || chatRequest.current) return;
    setTalks(cur => [...cur, { role: 'user', text: clean }]);
    setQuery('');
    setChatBusy(true);
    const controller = new AbortController();
    chatRequest.current = controller;
    try {
      const result = await mgChat(clean, lang, chatSession.current.id, controller.signal, context);
      if (controller.signal.aborted) return;
      setTalks(cur => [...cur, {
        role: 'assistant', text: result.answer, language: lang, insufficient: result.insufficient_evidence,
        sources: result.sources.map(source => chatSourceLabel(source, lang)),
        images: result.images,
        excerpts: result.mode === 'extractive_fallback' ? result.sources.flatMap(s => s.content ? [`[${s.label}] ${s.content}`] : []) : undefined,
      }]);
    } catch {
      if (controller.signal.aborted) return;
      setTalks(cur => [...cur, { role: 'assistant', text: tr(lang, 'chatError'), error: true }]);
    } finally {
      if (chatRequest.current === controller) { chatRequest.current = null; setChatBusy(false); }
    }
  };

  const speechInput = () => {
    const browser = window as typeof window & { SpeechRecognition?: new () => any; webkitSpeechRecognition?: new () => any };
    const Recognition = browser.SpeechRecognition || browser.webkitSpeechRecognition;
    if (!Recognition) { setNotice(t('noSpeechInput')); return; }
    const recognition = new Recognition();
    if (!('processLocally' in recognition)) { setNotice(t('noSpeechInput')); return; }
    recognition.processLocally = true;
    recognition.lang = LANGS.find(l => l.id === lang)?.speech ?? 'vi-VN';
    recognition.onresult = (event: any) => setQuery(event.results[0][0].transcript);
    recognition.onerror = () => setNotice(t('noSpeechInput'));
    try { recognition.start(); } catch { setNotice(t('noSpeechInput')); }
  };

  const renderChat = (placeholder: string, context?: VisitContext, suggestions?: string[], className = '') => (
    <ChatDock talks={talks} busy={chatBusy} query={query} setQuery={setQuery} onSend={q => void send(q, context)} onMic={speechInput}
      onClear={resetChat} onScopeChange={changeChatScope} context={context} suggestions={suggestions} placeholder={placeholder} className={className} />
  );

  const tools = <VisitToolbar fullscreen={fullscreen} sharing={sharing} copied={copied}
    onFullscreen={toggleFullscreen} onShare={share} onCopy={copy} onLanguage={setLang} />;

  const toast = notice && <div className="visit-notice" key={notice}><span role="status">{notice}</span><button type="button" className="visit-icon" onClick={() => setNotice('')} aria-label={t('close')}><X /></button></div>;
  const zt = (id: ZoneId) => ZONE_TEXT[id];

  let page;
  if (!active) {
    const closePanel = () => setHomePanel(null);
    const panelTools = [
      { id: 'narration', label: t('mapNarration'), Icon: Volume2 },
      { id: 'photos', label: t('mapArchive'), Icon: ImageIcon },
      { id: 'stories', label: t('stories'), Icon: BookOpen },
      { id: 'assistant', label: t('mapAssistant'), Icon: MessageCircle },
      { id: 'places', label: t('mapPlaces'), Icon: MapPin },
      { id: 'portal', label: portalLabels[lang].title, Icon: Ticket },
    ] as const;
    page = (
      <main className={`home-page ${lang !== 'vi' ? 'tr' : ''} ${busy ? 'camera-busy' : ''}`} data-phase={navigation.phase} aria-busy={busy} {...(busy ? { inert: '' } : {})}>
        <MapCamera zone={navigation.zone} phase={navigation.phase} stageRef={mapRef}
          alt={zones.map(z => zt(z.id).title[lang]).join(', ')}
          header={<header className="home-heading">
            <div className="home-branding"><span>{t('homeKicker')}</span><h1>{t('homeTitle')}</h1></div>
            {tools}
          </header>}
          destinationsLabel={t('chooseDestination')} portrait={<NarratorGuide narrator={narrators.home} />}
          markers={zones.map(zone => {
            const label = zt(zone.id).title[lang];
            return { id: zone.id, ...zone.hotspot, label, image: zone.image, description: zt(zone.id).short[lang],
              actionLabel: t('explore', { x: label }), onPreview: () => setHomePanel(zone), onSelect: () => openZone(zone) };
          })}>
          <nav className="home-resources" aria-label={t('resources')}>
            {panelTools.map(({ id, label, Icon }) => (
              <button key={id} type="button" className={id === 'assistant' ? 'visit-action map-assistant' : 'visit-action'}
                aria-haspopup="dialog" aria-label={label} title={label}
                data-map-directory={id === 'places' ? '' : undefined} onClick={() => setHomePanel(id)}>
                <Icon aria-hidden="true" /><span>{label}</span>
                {id === 'stories' && <span className="map-compact-label">{t('tabStories')}</span>}
              </button>
            ))}
          </nav>
        </MapCamera>
        {homePanel !== 'assistant' && toast}
        {homePanel === 'narration' && <Modal title={t('mapNarration')} icon={<Volume2 />} onClose={closePanel} onMap>
          <div className="map-panel-copy"><HomeNarrationButton lang={lang} /><p>{t('homeIntroText')}</p></div>
        </Modal>}
        {homePanel === 'portal' && <VisitPortal onClose={closePanel} />}
        {homePanel === 'photos' && <PhotosModal onClose={closePanel} onMap />}
        {homePanel === 'stories' && <StoriesModal onClose={closePanel} voice={narrators.home.voice} onMap />}
        {homePanel === 'assistant' && <Modal title={t('mapAssistant')} icon={<MessageCircle />} onClose={closePanel} onMap>
          {toast}
          {renderChat(t('askPlaceholder'), undefined, lang === 'vi' ? [...suggestedQuestions.home] : [], 'home-chat')}
        </Modal>}
        {(homePanel === 'places' || (homePanel && typeof homePanel === 'object')) && (
          <Modal title={homePanel === 'places' ? t('chooseDestination') : zt(homePanel.id).title[lang]} icon={<MapPin />} onClose={closePanel} onMap>
            {homePanel === 'places' ? (
              <div className="map-place-list">
                {zones.map(zone => (
                  <button key={zone.id} type="button" className="home-place-card" onClick={() => setHomePanel(zone)}>
                    <img src={zone.image} alt="" /><span><strong>{zt(zone.id).title[lang]}</strong><small>{zt(zone.id).short[lang]}</small></span>
                    <ChevronRight aria-hidden="true" />
                  </button>
                ))}
              </div>
            ) : (
              <div className="map-panel-copy">
                <img className="map-place-image" src={homePanel.image} alt={zt(homePanel.id).title[lang]} />
                <p>{lang === 'vi' ? homePanel.description : zt(homePanel.id).short[lang]}</p>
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
    const common = { onBack: backHome, tools, renderChat };
    page = (
      <>
        {active.id === 'museum' && <MuseumTopics key={active.id} {...common} />}
        {(active.id === 'bridge' || active.id === 'flag') && <StoryZoneView key={active.id} {...common} zoneId={active.id} background={active.image} />}
        {(active.id === 'monument' || active.id === 'union') && <PlaceView key={active.id} {...common} zoneId={active.id} />}
      </>
    );
  }
  return <LangContext.Provider value={lang}>{active && toast}{page}</LangContext.Provider>;
}

