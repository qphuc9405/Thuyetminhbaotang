import { useState } from 'react';
import { UserRound, X } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go } from './navigation';
import type { Access } from './workspace';
import VisitMeter from './VisitMeter';

export default function MuseumAccount({ access, onReplayIntro }: { access: Access; onReplayIntro?: () => void }) {
  const [open, setOpen] = useState(false);
  return <aside className="museum-account"><button className="account-trigger" aria-expanded={open} onClick={() => setOpen(v => !v)}><UserRound size={19} /><span>{access.account?.display_name || access.account?.email}<small>{access.active ? 'Lượt tham quan đang chạy' : 'Tài khoản cá nhân'}</small></span></button>
    {!open && access.active && <div className="compact-meter"><VisitMeter access={access} /></div>}
    {open && <section className="account-popover"><button className="icon-button close" aria-label="Đóng tài khoản" onClick={() => setOpen(false)}><X /></button><h3>Tài khoản của bạn</h3><p>{access.account?.email}</p><VisitMeter access={access} /><nav>{onReplayIntro && <button className="text-button" onClick={onReplayIntro}>Xem lại lời chào & video →</button>}<a href="/profile">Thông tin cá nhân →</a><a href="/tickets">Vé & lượt còn lại →</a>{access.account?.role === 'admin' && <a href="/admin">Bảng quản trị →</a>}</nav><button className="secondary" onClick={() => void portal('/account/logout', 'POST').then(() => go('/login', true))}>Đăng xuất</button></section>}
  </aside>;
}
