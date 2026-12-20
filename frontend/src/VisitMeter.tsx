import { useEffect, useState } from 'react';
import { Clock3 } from 'lucide-react';
import { useT } from './i18n';
import type { Access } from './workspace';

export default function VisitMeter({ access }: { access: Access }) {
  const t = useT();
  const [now, setNow] = useState(Date.now());
  const [offset, setOffset] = useState(() => (access.server_now ?? Date.now() / 1000) - Date.now() / 1000);
  useEffect(() => { setOffset((access.server_now ?? Date.now() / 1000) - Date.now() / 1000); }, [access.server_now]);
  useEffect(() => { const timer = window.setInterval(() => setNow(Date.now()), 250); return () => window.clearInterval(timer); }, []);
  if (!access.active) return <div className="visit-meter idle"><Clock3 size={18} aria-hidden="true" /><span>{t(access.account?.role === 'admin' ? 'meterAdmin' : 'meterIdle')}</span></div>;
  const seconds = Math.min(access.active.duration_seconds, Math.max(0, Math.ceil(access.active.expires_at - (now / 1000 + offset))));
  const percent = Math.max(0, Math.min(100, seconds / access.active.duration_seconds * 100));
  return <div className={`visit-meter ${seconds <= 15 ? 'urgent' : seconds <= 60 ? 'warning' : ''}`}>
    <div className="meter-title"><span><Clock3 size={18} aria-hidden="true" /> {t('meterActive')}</span><strong aria-label={t('meterLeft')}>{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</strong></div>
    <progress aria-label={t('meterPercent')} value={percent} max={100} />
    <small>{t('meterSpare', { p: Math.round(percent), u: access.consumed_units ?? 0, x: access.available_today ?? 0 })}</small>
    {seconds > 0 && seconds <= 60 && <p role="status">{t(seconds <= 15 ? 'meterEnding' : 'meterMinute')} {t(access.auto_renew && (access.available_today ?? 0) > 0 ? 'meterRenew' : 'meterReturn')}</p>}
  </div>;
}
