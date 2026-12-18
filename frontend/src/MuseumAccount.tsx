import { createContext, useState } from 'react';
import { UserRound, X } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go } from './navigation';
import type { Access } from './workspace';
import VisitMeter from './VisitMeter';
import { useT } from './i18n';

type AccountInfo = { access: Access; onReplayIntro?: () => void };
/** Tài khoản của lượt tham quan, để thanh trên của các khu vực hiện avatar. */
export const AccountContext = createContext<AccountInfo | null>(null);

export const accountName = (access: Access) => access.account?.display_name || access.account?.email || '';

/** Nội dung tài khoản và đồng hồ lượt, dùng ở avatar thanh trên và thẻ nổi của bản đồ. */
export function AccountPanel({ access, onReplayIntro, onClose }: AccountInfo & { onClose: () => void }) {
  const t = useT();
  return <section className="account-popover" aria-label={t('accountTitle')}>
    <button type="button" className="icon-button close" aria-label={t('accountClose')} title={t('accountClose')} onClick={onClose}><X size={18} aria-hidden="true" /></button>
    <h3>{access.account?.display_name?.trim() || t('accountTitle')}</h3><p>{t(access.account?.role === 'admin' ? 'roleAdmin' : 'roleVisitor')} · {access.account?.email}</p><VisitMeter access={access} />
    <nav aria-label={t('account')}>
      {onReplayIntro && <button type="button" className="text-button" onClick={onReplayIntro}>{t('replayIntro')}</button>}
      <a href="/profile">{t('profileLink')}</a><a href="/tickets">{t('ticketsLink')}</a>
      {access.account?.role === 'admin' && <a href="/admin">{t('adminLink')}</a>}
    </nav>
    <button type="button" className="secondary" onClick={() => void portal('/account/logout', 'POST').then(() => go('/login', true))}>{t('signOut')}</button>
  </section>;
}

/** Thẻ tài khoản nổi trên bản đồ tổng quan (các khu vực dùng avatar ở thanh trên). */
export default function MuseumAccount({ access, onReplayIntro }: AccountInfo) {
  const t = useT();
  const [open, setOpen] = useState(false);
  return <aside className="museum-account"><button type="button" className="account-trigger" aria-expanded={open} onClick={() => setOpen(v => !v)}><UserRound size={19} aria-hidden="true" /><span>{accountName(access)}<small>{t(access.account?.role === 'admin' ? 'roleAdmin' : 'roleVisitor')}{access.active ? ` · ${t('accountRunning')}` : ''}</small></span></button>
    {!open && access.active && <div className="compact-meter"><VisitMeter access={access} /></div>}
    {open && <AccountPanel access={access} onReplayIntro={onReplayIntro} onClose={() => setOpen(false)} />}
  </aside>;
}
