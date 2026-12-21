import { useCallback, useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import {
  Check, ChevronLeft, ChevronRight, Maximize, Minimize,
  Pause, Play, RotateCcw, Settings, Subtitles, Volume1, Volume2, VolumeX,
} from 'lucide-react';
import { LANGS, type Lang } from './i18n';

type CaptionLang = Lang | 'off';
type MenuView = null | 'main' | 'speed' | 'captions';
type Cue = { start: number; end: number; text: string };

const SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 2] as const;

const PLAYER_TEXT = {
  vi: {
    play: 'Phát (k)', pause: 'Tạm dừng (k)', replay: 'Phát lại',
    mute: 'Tắt tiếng (m)', unmute: 'Bật tiếng (m)', volume: 'Âm lượng',
    seek: 'Thanh tiến độ video', captionsOn: 'Tắt phụ đề (c)', captionsOff: 'Bật phụ đề (c)',
    settings: 'Cài đặt', speed: 'Tốc độ phát', normal: 'Chuẩn',
    subtitles: 'Phụ đề', off: 'Tắt',
    fullscreen: 'Toàn màn hình (f)', exitFullscreen: 'Thoát toàn màn hình (f)',
  },
  en: {
    play: 'Play (k)', pause: 'Pause (k)', replay: 'Replay',
    mute: 'Mute (m)', unmute: 'Unmute (m)', volume: 'Volume',
    seek: 'Video progress', captionsOn: 'Turn off captions (c)', captionsOff: 'Turn on captions (c)',
    settings: 'Settings', speed: 'Playback speed', normal: 'Normal',
    subtitles: 'Subtitles/CC', off: 'Off',
    fullscreen: 'Full screen (f)', exitFullscreen: 'Exit full screen (f)',
  },
  zh: {
    play: '播放 (k)', pause: '暂停 (k)', replay: '重播',
    mute: '静音 (m)', unmute: '取消静音 (m)', volume: '音量',
    seek: '播放进度条', captionsOn: '关闭字幕 (c)', captionsOff: '开启字幕 (c)',
    settings: '设置', speed: '播放速度', normal: '正常',
    subtitles: '字幕', off: '关闭',
    fullscreen: '全屏 (f)', exitFullscreen: '退出全屏 (f)',
  },
} as const;

function formatTime(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return '0:00';
  const total = Math.floor(sec);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
    : `${m}:${String(s).padStart(2, '0')}`;
}

function parseVttTime(raw: string): number {
  const parts = raw.trim().split(':').map(Number);
  if (parts.some(Number.isNaN)) return 0;
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
  if (parts.length === 2) return parts[0] * 60 + parts[1];
  return parts[0] ?? 0;
}

export function parseVtt(vtt: string): Cue[] {
  const cues: Cue[] = [];
  const blocks = vtt.replace(/\r\n/g, '\n').split(/\n{2,}/);
  for (const block of blocks) {
    const lines = block.split('\n').map(l => l.trim()).filter(Boolean);
    const arrowIdx = lines.findIndex(l => l.includes('-->'));
    if (arrowIdx === -1) continue;
    const [startRaw, endRaw] = lines[arrowIdx].split('-->');
    if (!startRaw || !endRaw) continue;
    const text = lines.slice(arrowIdx + 1).join('\n').trim();
    if (!text) continue;
    cues.push({
      start: parseVttTime(startRaw),
      end: parseVttTime(endRaw.trim().split(/\s+/)[0]),
      text,
    });
  }
  return cues;
}

export default function IntroVideoPlayer({
  lang,
  title,
  onEnded,
  onError,
}: {
  lang: Lang;
  title: string;
  onEnded: () => void;
  onError: () => void;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const progressRef = useRef<HTMLDivElement>(null);
  const hideTimer = useRef<number>();
  const bezelTimer = useRef<number>();

  const [isPlaying, setIsPlaying] = useState(true);
  const [ended, setEnded] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [buffered, setBuffered] = useState(0);
  const [muted, setMuted] = useState(true);
  const [volume, setVolume] = useState(1);
  const [speed, setSpeed] = useState<number>(1);
  const [captionLang, setCaptionLang] = useState<CaptionLang>(lang);
  const [lastCaptionLang, setLastCaptionLang] = useState<Lang>(lang);
  const [cues, setCues] = useState<Cue[]>([]);
  const [menu, setMenu] = useState<MenuView>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const [controlsVisible, setControlsVisible] = useState(true);
  const [dragging, setDragging] = useState(false);
  const [hoverTime, setHoverTime] = useState<{ ratio: number; time: number } | null>(null);
  const [bezel, setBezel] = useState<'play' | 'pause' | null>(null);

  const t = PLAYER_TEXT[lang];

  // Sync default caption language when visitor switches UI language.
  useEffect(() => {
    setCaptionLang(prev => (prev === 'off' ? 'off' : lang));
    setLastCaptionLang(lang);
    setEnded(false);
    setCurrentTime(0);
    setBuffered(0);
    setMenu(null);
  }, [lang]);

  // Pause video on unmount or language switch.
  useEffect(() => {
    const el = videoRef.current;
    return () => { el?.pause(); };
  }, [lang]);

  // Fetch and parse VTT captions for YouTube-style overlay.
  useEffect(() => {
    if (captionLang === 'off') { setCues([]); return; }
    let cancelled = false;
    fetch(`/intro/welcome-${captionLang}.vtt`)
      .then(r => (r.ok ? r.text() : ''))
      .then(txt => { if (!cancelled) setCues(parseVtt(txt)); })
      .catch(() => { if (!cancelled) setCues([]); });
    return () => { cancelled = true; };
  }, [captionLang]);

  // Keep native textTracks disabled so only the custom YouTube-style overlay renders.
  useEffect(() => {
    const el = videoRef.current;
    if (!el || !el.textTracks) return;
    const disableNative = () => {
      for (let i = 0; i < el.textTracks.length; i += 1) {
        el.textTracks[i].mode = 'disabled';
      }
    };
    disableNative();
    el.textTracks.addEventListener?.('addtrack', disableNative);
    el.textTracks.addEventListener?.('change', disableNative);
    return () => {
      el.textTracks.removeEventListener?.('addtrack', disableNative);
      el.textTracks.removeEventListener?.('change', disableNative);
    };
  }, [lang, captionLang]);

  // Keep playbackRate in sync.
  useEffect(() => {
    if (videoRef.current) videoRef.current.playbackRate = speed;
  }, [speed, lang]);

  // Fullscreen state listener.
  useEffect(() => {
    const onFs = () => setFullscreen(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', onFs);
    return () => document.removeEventListener('fullscreenchange', onFs);
  }, []);

  // Auto-hide controls while playing.
  const bumpControls = useCallback(() => {
    setControlsVisible(true);
    window.clearTimeout(hideTimer.current);
    if (isPlaying && !menu && !dragging) {
      hideTimer.current = window.setTimeout(() => setControlsVisible(false), 2800);
    }
  }, [isPlaying, menu, dragging]);

  useEffect(() => {
    bumpControls();
    return () => window.clearTimeout(hideTimer.current);
  }, [bumpControls]);

  useEffect(() => () => window.clearTimeout(bezelTimer.current), []);

  const flashBezel = (kind: 'play' | 'pause') => {
    setBezel(kind);
    window.clearTimeout(bezelTimer.current);
    bezelTimer.current = window.setTimeout(() => setBezel(null), 550);
  };

  const togglePlay = useCallback(() => {
    const el = videoRef.current;
    if (!el) return;
    if (el.paused || el.ended) {
      if (el.ended) { el.currentTime = 0; setEnded(false); }
      void el.play()?.catch?.(() => undefined);
      setIsPlaying(true);
      flashBezel('play');
    } else {
      el.pause();
      setIsPlaying(false);
      flashBezel('pause');
    }
  }, []);

  const toggleMute = useCallback(() => {
    const el = videoRef.current;
    if (!el) return;
    const nextMuted = !el.muted;
    el.muted = nextMuted;
    if (!nextMuted && el.volume === 0) {
      el.volume = 0.8;
      setVolume(0.8);
    }
    setMuted(nextMuted);
  }, []);

  const changeVolume = useCallback((val: number) => {
    const el = videoRef.current;
    const clamped = Math.min(1, Math.max(0, val));
    if (el) {
      el.volume = clamped;
      el.muted = clamped === 0;
    }
    setVolume(clamped);
    setMuted(clamped === 0);
  }, []);

  const seekTo = useCallback((time: number) => {
    const el = videoRef.current;
    if (!el) return;
    const max = Number.isFinite(el.duration) && el.duration > 0 ? el.duration : duration;
    const target = Math.min(Math.max(0, time), max || 0);
    el.currentTime = target;
    setCurrentTime(target);
    if (ended && target < max) setEnded(false);
  }, [duration, ended]);

  const toggleCaptions = useCallback(() => {
    setCaptionLang(prev => {
      if (prev === 'off') return lastCaptionLang;
      setLastCaptionLang(prev);
      return 'off';
    });
  }, [lastCaptionLang]);

  const selectCaptionLang = (next: CaptionLang) => {
    setCaptionLang(next);
    if (next !== 'off') setLastCaptionLang(next);
    setMenu(null);
  };

  const toggleFullscreen = useCallback(() => {
    const el = containerRef.current;
    if (!el) return;
    if (document.fullscreenElement) {
      void document.exitFullscreen?.().catch?.(() => undefined);
    } else {
      void el.requestFullscreen?.().catch?.(() => undefined);
    }
  }, []);

  const ratioFromPointer = (clientX: number) => {
    const bar = progressRef.current;
    if (!bar) return 0;
    const rect = bar.getBoundingClientRect();
    if (!rect.width) return 0;
    return Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
  };

  const onProgressPointerDown = (e: PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.currentTarget.setPointerCapture?.(e.pointerId);
    setDragging(true);
    const ratio = ratioFromPointer(e.clientX);
    seekTo(ratio * duration);
  };

  const onProgressPointerMove = (e: PointerEvent<HTMLDivElement>) => {
    const ratio = ratioFromPointer(e.clientX);
    setHoverTime({ ratio, time: ratio * duration });
    if (dragging) seekTo(ratio * duration);
  };

  const onProgressPointerUp = (e: PointerEvent<HTMLDivElement>) => {
    if (!dragging) return;
    e.currentTarget.releasePointerCapture?.(e.pointerId);
    setDragging(false);
  };

  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.target instanceof HTMLInputElement) return;
    switch (e.key.toLowerCase()) {
      case ' ':
      case 'k':
        e.preventDefault();
        togglePlay();
        break;
      case 'm':
        e.preventDefault();
        toggleMute();
        break;
      case 'c':
        e.preventDefault();
        toggleCaptions();
        break;
      case 'f':
        e.preventDefault();
        toggleFullscreen();
        break;
      case 'arrowleft':
      case 'j':
        e.preventDefault();
        seekTo(currentTime - 5);
        break;
      case 'arrowright':
      case 'l':
        e.preventDefault();
        seekTo(currentTime + 5);
        break;
      case 'arrowup':
        e.preventDefault();
        changeVolume(volume + 0.1);
        break;
      case 'arrowdown':
        e.preventDefault();
        changeVolume(volume - 0.1);
        break;
      case 'escape':
        if (menu) { e.preventDefault(); setMenu(null); }
        break;
      default:
        break;
    }
  };

  const activeCue = captionLang !== 'off'
    ? cues.find(c => currentTime >= c.start && currentTime <= c.end)
    : undefined;

  const progressPct = duration > 0 ? Math.min(100, (currentTime / duration) * 100) : 0;
  const bufferedPct = duration > 0 ? Math.min(100, (buffered / duration) * 100) : 0;
  const showControls = controlsVisible || !isPlaying || Boolean(menu) || dragging;
  const speedLabel = speed === 1 ? t.normal : `${speed}x`;
  const captionLabel = captionLang === 'off'
    ? t.off
    : (LANGS.find(l => l.id === captionLang)?.label ?? captionLang.toUpperCase());

  return (
    <div
      ref={containerRef}
      className={`yt-player ${showControls ? 'is-controls-visible' : ''} ${fullscreen ? 'is-fullscreen' : ''}`}
      tabIndex={0}
      role="region"
      aria-label={title}
      onMouseMove={bumpControls}
      onMouseLeave={() => { if (isPlaying && !menu && !dragging) setControlsVisible(false); }}
      onKeyDown={onKeyDown}
    >
      <video
        key={lang}
        ref={videoRef}
        src={`/intro/welcome-${lang}.mp4`}
        poster="/map/flycam.webp"
        autoPlay
        muted
        playsInline
        preload="auto"
        aria-label={title}
        onClick={() => { if (menu) { setMenu(null); return; } togglePlay(); }}
        onDoubleClick={toggleFullscreen}
        onPlay={() => { setIsPlaying(true); setEnded(false); }}
        onPause={() => setIsPlaying(false)}
        onLoadedMetadata={e => {
          const el = e.currentTarget;
          setDuration(Number.isFinite(el.duration) ? el.duration : 0);
          el.playbackRate = speed;
        }}
        onTimeUpdate={e => setCurrentTime(e.currentTarget.currentTime)}
        onProgress={e => {
          const el = e.currentTarget;
          if (el.buffered.length > 0) setBuffered(el.buffered.end(el.buffered.length - 1));
        }}
        onVolumeChange={e => {
          setMuted(e.currentTarget.muted);
          setVolume(e.currentTarget.volume);
        }}
        onEnded={() => {
          setIsPlaying(false);
          setEnded(true);
          onEnded();
        }}
        onError={onError}
      >
        {captionLang !== 'off' && (
          <track
            key={captionLang}
            kind="captions"
            src={`/intro/welcome-${captionLang}.vtt`}
            srcLang={captionLang}
            label={LANGS.find(l => l.id === captionLang)?.label}
          />
        )}
      </video>

      {bezel && (
        <div className="yt-bezel" aria-hidden="true">
          {bezel === 'play' ? <Play size={28} fill="currentColor" /> : <Pause size={28} fill="currentColor" />}
        </div>
      )}

      {activeCue && (
        <div className="yt-captions" aria-live="polite">
          <span>{activeCue.text}</span>
        </div>
      )}

      {menu && (
        <div className="yt-menu" role="menu" aria-label={t.settings}>
          {menu === 'main' && (
            <>
              <button type="button" className="yt-menu-row" role="menuitem" onClick={() => setMenu('speed')}>
                <span>{t.speed}</span>
                <span className="yt-menu-val">{speedLabel}<ChevronRight size={16} /></span>
              </button>
              <button type="button" className="yt-menu-row" role="menuitem" onClick={() => setMenu('captions')}>
                <span>{t.subtitles}</span>
                <span className="yt-menu-val">{captionLabel}<ChevronRight size={16} /></span>
              </button>
            </>
          )}

          {menu === 'speed' && (
            <>
              <button type="button" className="yt-menu-header" onClick={() => setMenu('main')}>
                <ChevronLeft size={16} /><span>{t.speed}</span>
              </button>
              {SPEEDS.map(rate => (
                <button
                  key={rate}
                  type="button"
                  className="yt-menu-row"
                  role="menuitemradio"
                  aria-checked={speed === rate}
                  onClick={() => { setSpeed(rate); setMenu(null); }}
                >
                  <span className="yt-menu-check">{speed === rate && <Check size={15} />}</span>
                  <span>{rate === 1 ? t.normal : `${rate}x`}</span>
                </button>
              ))}
            </>
          )}

          {menu === 'captions' && (
            <>
              <button type="button" className="yt-menu-header" onClick={() => setMenu('main')}>
                <ChevronLeft size={16} /><span>{t.subtitles}</span>
              </button>
              <button
                type="button"
                className="yt-menu-row"
                role="menuitemradio"
                aria-checked={captionLang === 'off'}
                onClick={() => selectCaptionLang('off')}
              >
                <span className="yt-menu-check">{captionLang === 'off' && <Check size={15} />}</span>
                <span>{t.off}</span>
              </button>
              {LANGS.map(l => (
                <button
                  key={l.id}
                  type="button"
                  className="yt-menu-row"
                  role="menuitemradio"
                  aria-checked={captionLang === l.id}
                  onClick={() => selectCaptionLang(l.id)}
                >
                  <span className="yt-menu-check">{captionLang === l.id && <Check size={15} />}</span>
                  <span>{l.label}</span>
                </button>
              ))}
            </>
          )}
        </div>
      )}

      <div className="yt-controls" onClick={e => e.stopPropagation()}>
        <div
          ref={progressRef}
          className={`yt-progress-wrap ${dragging ? 'is-dragging' : ''}`}
          role="slider"
          tabIndex={0}
          aria-label={t.seek}
          aria-valuemin={0}
          aria-valuemax={Math.round(duration)}
          aria-valuenow={Math.round(currentTime)}
          aria-valuetext={`${formatTime(currentTime)} / ${formatTime(duration)}`}
          onPointerDown={onProgressPointerDown}
          onPointerMove={onProgressPointerMove}
          onPointerUp={onProgressPointerUp}
          onPointerLeave={() => { if (!dragging) setHoverTime(null); }}
        >
          {hoverTime && duration > 0 && (
            <span className="yt-hover-time" style={{ left: `${Math.min(94, Math.max(6, hoverTime.ratio * 100))}%` }}>
              {formatTime(hoverTime.time)}
            </span>
          )}
          <div className="yt-progress-track">
            <div className="yt-progress-buffered" style={{ width: `${bufferedPct}%` }} />
            <div className="yt-progress-played" style={{ width: `${progressPct}%` }} />
            <div className="yt-progress-thumb" style={{ left: `${progressPct}%` }} />
          </div>
        </div>

        <div className="yt-bar">
          <div className="yt-left">
            <button
              type="button"
              className="yt-btn"
              onClick={togglePlay}
              aria-label={ended ? t.replay : isPlaying ? t.pause : t.play}
              title={ended ? t.replay : isPlaying ? t.pause : t.play}
            >
              {ended ? <RotateCcw size={20} /> : isPlaying ? <Pause size={20} fill="currentColor" /> : <Play size={20} fill="currentColor" />}
            </button>

            <div className="yt-volume">
              <button
                type="button"
                className="yt-btn"
                onClick={toggleMute}
                aria-label={muted || volume === 0 ? t.unmute : t.mute}
                title={muted || volume === 0 ? t.unmute : t.mute}
              >
                {muted || volume === 0 ? <VolumeX size={20} /> : volume < 0.5 ? <Volume1 size={20} /> : <Volume2 size={20} />}
              </button>
              <input
                type="range"
                className="yt-volume-slider"
                min={0}
                max={1}
                step={0.05}
                value={muted ? 0 : volume}
                aria-label={t.volume}
                onChange={e => changeVolume(Number(e.target.value))}
              />
            </div>

            <span className="yt-time" aria-live="off">
              <span>{formatTime(currentTime)}</span>
              <span className="yt-time-sep"> / </span>
              <span className="yt-time-dur">{formatTime(duration)}</span>
            </span>
          </div>

          <div className="yt-right">
            <button
              type="button"
              className={`yt-btn yt-cc-btn ${captionLang !== 'off' ? 'is-active' : ''}`}
              aria-pressed={captionLang !== 'off'}
              aria-label={captionLang !== 'off' ? t.captionsOn : t.captionsOff}
              title={captionLang !== 'off' ? t.captionsOn : t.captionsOff}
              onClick={toggleCaptions}
            >
              <Subtitles size={20} />
            </button>

            <button
              type="button"
              className={`yt-btn yt-settings-btn ${menu ? 'is-open' : ''}`}
              aria-haspopup="menu"
              aria-expanded={Boolean(menu)}
              aria-label={t.settings}
              title={t.settings}
              onClick={() => setMenu(prev => (prev ? null : 'main'))}
            >
              <Settings size={19} />
            </button>

            <button
              type="button"
              className="yt-btn"
              aria-label={fullscreen ? t.exitFullscreen : t.fullscreen}
              title={fullscreen ? t.exitFullscreen : t.fullscreen}
              onClick={toggleFullscreen}
            >
              {fullscreen ? <Minimize size={19} /> : <Maximize size={19} />}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
