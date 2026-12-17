import { useEffect, useState } from 'react';
import { Clock3 } from 'lucide-react';
import type { Access } from './workspace';
import { useT } from './i18n';

export type VisitClock = { seconds: number; percent: number; tone: '' | 'warning' | 'urgent'; time: string };

/** Đếm ngược lượt đang chạy theo hạn của máy chủ (bù lệch giờ máy khách); null khi chưa có lượt. */
export function useVisitClock(access: Access, enabled = true): VisitClock | null {
  const [now, setNow] = useState(Date.now());
  const [offset, setOffset] = useState(() => (access.server_now ?? Date.now() / 1000) - Date.now() / 1000);
  useEffect(() => { setOffset((access.server_now ?? Date.now() / 1000) - Date.now() / 1000); }, [access.server_now]);
  const running = enabled && !!access.active;
  useEffect(() => {
    if (!running) return;
    const timer = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(timer);
  }, [running]);
  if (!running || !access.active) return null;
  const seconds = Math.min(access.active.duration_seconds, Math.max(0, Math.ceil(access.active.expires_at - (now / 1000 + offset))));
  const percent = Math.max(0, Math.min(100, seconds / access.active.duration_seconds * 100));
  return { seconds, percent, tone: seconds <= 15 ? 'urgent' : seconds <= 60 ? 'warning' : '', time: `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}` };
}

/** Câu nhắc khi lượt sắp hết (≤ 60 giây), dùng chung cho đồng hồ đầy đủ và nút tài khoản. */
export function useVisitWarning(access: Access, clock: VisitClock | null) {
  const t = useT();
  if (!clock || clock.seconds <= 0 || clock.seconds > 60) return '';
  return `${t(clock.seconds <= 15 ? 'meterEndSoon' : 'meterUnderMinute')} ${t(access.auto_renew && (access.available_today ?? 0) > 0 ? 'meterAutoNext' : 'meterBackToTickets')}`;
}

export default function VisitMeter({ access }: { access: Access }) {
  const t = useT();
  const clock = useVisitClock(access);
  const warning = useVisitWarning(access, clock);
  if (!clock) return <div className="visit-meter idle"><Clock3 size={20} /><span>{t(access.account?.role === 'admin' ? 'meterAdmin' : 'meterIdle')}</span></div>;
  return <div className={`visit-meter ${clock.tone}`}>
    <div className="meter-title"><span><Clock3 size={18} /> {t('meterActive')}</span><strong aria-label={t('meterLeft')}>{clock.time}</strong></div>
    <progress aria-label={t('meterPercent')} value={clock.percent} max={100} />
    <small>{t('meterSummary', { p: Math.round(clock.percent), n: access.available_today ?? 0 })}</small>
    {warning && <p role="status">{warning}</p>}
  </div>;
}
