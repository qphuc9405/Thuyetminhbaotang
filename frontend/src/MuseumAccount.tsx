import { useEffect, useId, useRef, useState, type CSSProperties } from 'react';
import { ArrowRight, ChevronDown, Clock3, UserRound, X } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go } from './navigation';
import type { Access } from './workspace';
import VisitMeter, { useVisitClock, useVisitWarning } from './VisitMeter';
import './account-menu.css';
import { useT } from './i18n';
import { useAT } from './accountI18n';

const signOut = () => void portal('/account/logout', 'POST').then(() => go('/login', true));

export type AccountVariant = 'floating' | 'toolbar' | 'map';

/** `floating` (mặc định): nút nổi kèm đồng hồ lượt tham quan, ở Nhà trưng bày.
 *  `toolbar`: viên thuốc trong hàng nút góc phải của trang khu (không hiện VisitMeter).
 *  `map`: cùng viên thuốc như 4 khu, đặt trong hàng nút của bản đồ 5 khu; vòng quanh avatar là thời gian còn lại. */
export default function MuseumAccount({ access, onReplayIntro, variant = 'floating' }: { access: Access; onReplayIntro?: () => void; variant?: AccountVariant }) {
  const [open, setOpen] = useState(false);
  const t = useT(); const at = useAT();
  if (variant === 'toolbar') return <ToolbarAccount access={access} onReplayIntro={onReplayIntro} />;
  if (variant === 'map') return <ToolbarAccount access={access} onReplayIntro={onReplayIntro} clock />;
  return <aside className="museum-account"><button className="account-trigger" aria-expanded={open} onClick={() => setOpen(v => !v)}><UserRound size={19} /><span>{access.account?.display_name || access.account?.email}<small>{at(access.active ? 'accRunning' : 'accPersonal')}</small></span></button>
    {!open && access.active && <div className="compact-meter"><VisitMeter access={access} /></div>}
    {open && <section className="account-popover"><button className="icon-button close" aria-label={at('accClose')} onClick={() => setOpen(false)}><X /></button><h3>{at('accYours')}</h3><p>{access.account?.email}</p><VisitMeter access={access} /><nav>{onReplayIntro && <button className="text-button" onClick={onReplayIntro}>{t('accountReplay')} →</button>}<a href="/profile">{t('accountProfile')} →</a><a href="/tickets">{t('accountTickets')} →</a>{access.account?.role === 'admin' && <a href="/admin">{t('accountAdmin')} →</a>}</nav><button className="secondary" onClick={signOut}>{t('logout')}</button></section>}
  </aside>;
}

function ToolbarAccount({ access, onReplayIntro, clock: withClock = false }: { access: Access; onReplayIntro?: () => void; clock?: boolean }) {
  const t = useT();
  const clock = useVisitClock(access, withClock);
  const warning = useVisitWarning(access, clock);
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const popId = useId();
  const email = access.account?.email ?? '';
  const name = access.account?.display_name || email.split('@')[0];
  const initial = (name.trim()[0] ?? '?').toUpperCase();
  const close = () => { setOpen(false); trigger.current?.focus(); };
  useEffect(() => {
    if (!open) return;
    const outside = (e: PointerEvent) => { if (e.target instanceof Node && !root.current?.contains(e.target)) setOpen(false); };
    window.addEventListener('pointerdown', outside);
    return () => window.removeEventListener('pointerdown', outside);
  }, [open]);
  return (
    <div className={`zi-account${withClock ? ' zi-account-map' : ''}`} ref={root} onKeyDown={e => { if (e.key === 'Escape' && open) { e.stopPropagation(); close(); } }}>
      <button type="button" ref={trigger} className="zi-account-trigger" aria-expanded={open} aria-controls={popId} aria-haspopup="true"
        aria-label={`${t('account')}: ${name}`} title={t('account')} onClick={() => setOpen(v => !v)}>
        {withClock
          ? <span className={`zi-avatar-ring ${clock?.tone ?? 'idle'}`} style={{ '--zi-progress': `${clock?.percent ?? 0}%` } as CSSProperties} aria-hidden="true"><span className="zi-avatar">{initial}</span></span>
          : <span className="zi-avatar" aria-hidden="true">{initial}</span>}
        {withClock
          ? <span className="zi-account-text"><b>{name}</b><small className={clock?.tone || undefined}><Clock3 aria-hidden="true" />{clock ? t('accountTimeLeft', { x: clock.time }) : t(access.account?.role === 'admin' ? 'accountAdmin' : 'meterIdle')}</small></span>
          : <b>{name}</b>}
        <ChevronDown className="zi-chev" aria-hidden="true" />
      </button>
      {warning && !open && <p className={`zi-account-alert ${clock?.tone ?? ''}`} role="status">{warning}</p>}
      {open && <section id={popId} className="zi-account-pop" aria-label={t('account')}>
        <header><span className="zi-avatar" aria-hidden="true">{initial}</span><div><b>{name}</b><span>{email}</span></div></header>
        {withClock && <VisitMeter access={access} />}
        <nav>
          <a href="/profile">{t('accountProfile')}<ArrowRight aria-hidden="true" /></a>
          <a href="/tickets">{t('accountTickets')}<ArrowRight aria-hidden="true" /></a>
          {onReplayIntro && <button type="button" onClick={() => { setOpen(false); onReplayIntro(); }}>{t('accountReplay')}<ArrowRight aria-hidden="true" /></button>}
          {access.account?.role === 'admin' && <a href="/admin">{t('accountAdmin')}<ArrowRight aria-hidden="true" /></a>}
        </nav>
        <button type="button" className="zi-logout" onClick={signOut}>{t('logout')}</button>
      </section>}
    </div>
  );
}
