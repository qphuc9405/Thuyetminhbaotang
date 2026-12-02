import { useEffect, useId, useRef, useState } from 'react';
import { ArrowRight, ChevronDown, UserRound, X } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go } from './navigation';
import type { Access } from './workspace';
import VisitMeter from './VisitMeter';
import { useT } from './i18n';

const signOut = () => void portal('/account/logout', 'POST').then(() => go('/login', true));

/** `floating` (mặc định): nút nổi kèm đồng hồ lượt tham quan, như trang chủ và Nhà trưng bày.
 *  `toolbar`: viên thuốc trong hàng nút góc phải của trang khu (không hiện VisitMeter). */
export default function MuseumAccount({ access, onReplayIntro, variant = 'floating' }: { access: Access; onReplayIntro?: () => void; variant?: 'floating' | 'toolbar' }) {
  const [open, setOpen] = useState(false);
  if (variant === 'toolbar') return <ToolbarAccount access={access} onReplayIntro={onReplayIntro} />;
  return <aside className="museum-account"><button className="account-trigger" aria-expanded={open} onClick={() => setOpen(v => !v)}><UserRound size={19} /><span>{access.account?.display_name || access.account?.email}<small>{access.active ? 'Lượt tham quan đang chạy' : 'Tài khoản cá nhân'}</small></span></button>
    {!open && access.active && <div className="compact-meter"><VisitMeter access={access} /></div>}
    {open && <section className="account-popover"><button className="icon-button close" aria-label="Đóng tài khoản" onClick={() => setOpen(false)}><X /></button><h3>Tài khoản của bạn</h3><p>{access.account?.email}</p><VisitMeter access={access} /><nav>{onReplayIntro && <button className="text-button" onClick={onReplayIntro}>Xem lại lời chào & video →</button>}<a href="/profile">Thông tin cá nhân →</a><a href="/tickets">Vé & lượt còn lại →</a>{access.account?.role === 'admin' && <a href="/admin">Bảng quản trị →</a>}</nav><button className="secondary" onClick={signOut}>Đăng xuất</button></section>}
  </aside>;
}

function ToolbarAccount({ access, onReplayIntro }: { access: Access; onReplayIntro?: () => void }) {
  const t = useT();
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
    <div className="zi-account" ref={root} onKeyDown={e => { if (e.key === 'Escape' && open) { e.stopPropagation(); close(); } }}>
      <button type="button" ref={trigger} className="zi-account-trigger" aria-expanded={open} aria-controls={popId} aria-haspopup="true"
        aria-label={`${t('account')}: ${name}`} title={t('account')} onClick={() => setOpen(v => !v)}>
        <span className="zi-avatar" aria-hidden="true">{initial}</span><b>{name}</b><ChevronDown className="zi-chev" aria-hidden="true" />
      </button>
      {open && <section id={popId} className="zi-account-pop" aria-label={t('account')}>
        <header><span className="zi-avatar" aria-hidden="true">{initial}</span><div><b>{name}</b><span>{email}</span></div></header>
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
