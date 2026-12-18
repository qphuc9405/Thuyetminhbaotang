import { createContext, useContext, useEffect, useState, type KeyboardEvent, type MouseEvent } from 'react';
import { Loader2, Pause, Play, Volume2, VolumeX } from 'lucide-react';
import { cps, getAudio, seek, setMuted, speak, subscribe, toggle, type AudioState } from './audio';
import { useLang, useT, type Key } from './i18n';

const ttsMessages: Record<string, Key> = {
  elevenlabs_key_missing: 'ttsKeyMissing',
  tts_auth_error: 'ttsAuthError',
  tts_quota_exceeded: 'ttsQuotaExceeded',
  tts_network_error: 'ttsConnectionError',
  tts_timeout: 'ttsConnectionError',
};

export function useAudio(): AudioState {
  const [s, setS] = useState(getAudio);
  useEffect(() => subscribe(setS), []);
  return s;
}

const fmt = (s: number) => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

/** Sóng âm dạng khối: rộng 4–10, cao 10–20px, xen kẽ không đều nhưng cố định giữa các lần vẽ. */
const BARS = Array.from({ length: 48 }, (_, i) => ({
  width: 4 + Math.round(6 * Math.abs(Math.sin(i * 2.3 + 0.6))), height: 10 + Math.round(10 * Math.abs(Math.sin(i * 1.7) * Math.cos(i * 0.6))),
}));

/** false: tạm không tự phát thuyết minh (khách mở từ mã QR, chờ khách chạm "Nghe thuyết minh"). */
export const AutoPlayContext = createContext(true);

/** Thanh điều khiển giọng đọc và trạng thái chuyển sang giọng trình duyệt. */
export default function NarrationBar({ id, text, voiceId, autoPlay = true, compact = false }: {
  id: string; text: string; voiceId?: string; autoPlay?: boolean; compact?: boolean;
}) {
  const lang = useLang();
  const t = useT();
  const a = useAudio();
  const allowAutoPlay = useContext(AutoPlayContext);
  const key = `${id}|${lang}`;
  const mine = a.key === key;
  const status = mine ? a.status : 'idle';
  const pos = mine ? a.pos : 0;
  const total = mine && a.dur ? a.dur : Math.max(1, text.length / cps(lang));
  const [hover, setHover] = useState<number | null>(null);

  useEffect(() => {
    if (autoPlay && allowAutoPlay && text && !getAudio().muted) void speak(key, text, lang, voiceId);
    // Không dừng âm thanh khi unmount ở đây: lối thoát khu vực gọi stopAll() tập trung,
    // còn đổi hiện vật thì speak() mới tự dừng tiếng cũ.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, text]);

  const playing = status === 'playing';
  const loading = status === 'loading';
  const toggleThis = () => toggle(key, text, lang, voiceId);
  const canSeek = mine && a.engine !== null && a.engine !== 'browser' && (playing || status === 'paused');
  const at = (e: MouseEvent<HTMLElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    return box.width ? Math.max(0, Math.min(1, (e.clientX - box.left) / box.width)) : 0;
  };
  const wave = (e: MouseEvent<HTMLElement>) => { if (!canSeek || !seek(key, at(e))) toggleThis(); };
  const waveKeys = (e: KeyboardEvent) => {
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? 0.99 : e.key === 'ArrowRight' ? pos + 5 / total : e.key === 'ArrowLeft' ? pos - 5 / total : null;
    if (to === null) return;
    e.stopPropagation(); // trang chủ đề dùng mũi tên để đổi hiện vật
    e.preventDefault();
    if (canSeek) seek(key, to);
  };
  const action = t(playing || loading ? 'pause' : 'play');
  const sound = t(a.muted ? 'soundOff' : 'soundOn');
  return (
    <div className={`narration ${compact ? 'compact' : ''}`}>
      <div className="narration-bar" data-state={status}
        title={mine && a.engine === 'browser' && a.fallback ? t('browserVoice') : mine && a.blocked ? t('tapToPlay') : undefined}>
        <button type="button" className="narration-play play" onClick={toggleThis} aria-label={action} title={action}>
          {loading ? <Loader2 size={18} className="spin" /> : playing ? <Pause size={17} fill="currentColor" /> : <Play size={17} fill="currentColor" />}
        </button>
        <div className="narration-wave" role="slider" tabIndex={0} aria-label={t('narrationSeek')} aria-valuemin={0} aria-valuemax={Math.round(total)}
          aria-valuenow={Math.round(pos * total)} aria-valuetext={`${fmt(pos * total)} / ${fmt(total)}`} aria-disabled={!canSeek}
          onClick={wave} onKeyDown={waveKeys} onMouseMove={e => setHover(at(e))} onMouseLeave={() => setHover(null)}>
          {BARS.map((b, i) => <i key={i} style={{ flexGrow: b.width, height: b.height }} className={i / BARS.length < pos ? 'done' : ''} />)}
          {hover !== null && <span className="wave-tip" style={{ left: `${hover * 100}%` }} aria-hidden="true">{fmt(hover * total)}</span>}
        </div>
        <span className="narration-time">{fmt(pos * total)} / {fmt(total)}</span>
        <button type="button" className="narration-mute" aria-pressed={a.muted} onClick={() => setMuted(!a.muted)} aria-label={sound} title={sound}>
          {a.muted ? <VolumeX size={16} /> : <Volume2 size={16} />}
        </button>
      </div>
      {mine && loading && <small className="narration-note">{t('narrationLoading')}</small>}
      {mine && a.blocked && <small className="narration-note">{t('tapToPlay')}</small>}
      {mine && (a.fallback || a.ttsError) && <small className="narration-note" role="status">
        {t(a.fallback ? (a.ttsError ? ttsMessages[a.ttsError] ?? 'browserVoice' : 'browserVoice') : 'voiceUnavailable')}{' '}
        <button type="button" className="pill-button" onClick={() => void speak(key, text, lang, voiceId)}>{t('retryVoice')}</button>
      </small>}
    </div>
  );
}
