import { useEffect, useState, type FormEvent } from 'react';
import { Ticket as TicketIcon } from 'lucide-react';
import { Modal } from './common';
import { useLang } from './i18n';
import { mgUrl } from './mg';
import { portal, PortalError, type Account, type Ticket, type TicketType } from './visitPortalApi';
import AdminPanel from './AdminPanel';
import { formatDateTime, formatVisitDate, LOCALES, problemOf, problemText, type Problem } from './accountI18n';
import './visit-portal.css';

export const portalLabels = {
  vi: { title: 'Vé và tài khoản', login: 'Đăng nhập', register: 'Đăng ký', logout: 'Đăng xuất', password: 'Mật khẩu',
    tickets: 'Vé của tôi', admin: 'Quản trị', date: 'Ngày tham quan', guests: 'Số khách', order: 'Đặt vé', pay: 'Thanh toán demo',
    cancel: 'Hủy vé', download: 'Tải ảnh QR', qr: 'Mã QR vé', demo: 'Giá và thanh toán mô phỏng. Vé nhóm dùng một lần vào ngày đã đặt.',
    refresh: 'Cập nhật vé', orderId: 'Mã đơn', expired: 'Đã qua ngày tham quan',
    loading: 'Đang tải…', empty: 'Bạn chưa đặt vé.', pending: 'Chờ thanh toán', paid: 'Đã thanh toán demo', used: 'Đã sử dụng', cancelled: 'Đã hủy',
    types: 'Loại vé', unit: 'khách', total: 'Tổng', usedAt: 'Vào cửa lúc', limit: 'Tối đa {n} khách mỗi đơn.',
    adult: 'Người lớn', student: 'Học sinh, sinh viên', senior: 'Người cao tuổi', child: 'Trẻ em dưới 6 tuổi',
    email: 'Email', adminLogin: 'Đăng nhập bằng tài khoản quản trị để quản lý đơn vé và soát vé.', noAdmin: 'Tài khoản này không có quyền quản trị. Hãy đăng xuất và dùng tài khoản admin.',
    passwordHelp: 'Mật khẩu từ 10 đến 128 ký tự.' },
  en: { title: 'Tickets and account', login: 'Sign in', register: 'Sign up', logout: 'Sign out', password: 'Password',
    tickets: 'My tickets', admin: 'Administration', date: 'Visit date', guests: 'Visitors', order: 'Book tickets', pay: 'Simulate payment',
    cancel: 'Cancel', download: 'Download QR', qr: 'Ticket QR code', demo: 'Demo prices and payment. A group ticket admits the group once on the booked date.',
    refresh: 'Refresh tickets', orderId: 'Order ID', expired: 'Visit date has passed',
    loading: 'Loading…', empty: 'You have no bookings yet.', pending: 'Awaiting payment', paid: 'Demo payment completed', used: 'Used', cancelled: 'Cancelled',
    types: 'Ticket types', unit: 'visitors', total: 'Total', usedAt: 'Admitted at', limit: 'Up to {n} visitors per booking.',
    adult: 'Adult', student: 'Student', senior: 'Senior', child: 'Child under 6',
    email: 'Email', adminLogin: 'Sign in with an administrator account to manage orders and check tickets.', noAdmin: 'This account has no administrator rights. Please sign out and use an admin account.',
    passwordHelp: 'Password: 10 to 128 characters.' },
  zh: { title: '门票和账户', login: '登录', register: '注册', logout: '退出登录', password: '密码',
    tickets: '我的门票', admin: '管理', date: '参观日期', guests: '人数', order: '预订门票', pay: '模拟付款',
    cancel: '取消', download: '下载二维码', qr: '门票二维码', demo: '票价和付款均为模拟。团体票仅可在预约日期使用一次。',
    refresh: '刷新门票', orderId: '订单编号', expired: '参观日期已过',
    loading: '加载中…', empty: '还没有预订。', pending: '待付款', paid: '已模拟付款', used: '已使用', cancelled: '已取消',
    types: '门票类型', unit: '人', total: '合计', usedAt: '入场时间', limit: '每笔预订最多 {n} 人。',
    adult: '成人', student: '学生', senior: '老年人', child: '6 岁以下儿童',
    email: '电子邮箱', adminLogin: '请使用管理员账号登录，以管理订单和检票。', noAdmin: '该账号没有管理权限。请退出登录并使用管理员账号。',
    passwordHelp: '密码长度为10至128个字符。' },
};

type Offer = { today: string; last_date?: string; price_vnd: number; max_guests?: number; types?: { id: TicketType; price_vnd: number }[] };
const TYPE_ORDER: TicketType[] = ['adult', 'student', 'senior', 'child'];

export function ticketSummary(ticket: Ticket, names: Record<TicketType, string>) {
  const items = ticket.items ?? { adult: ticket.quantity };
  return TYPE_ORDER.filter(kind => items[kind]).map(kind => `${items[kind]} ${names[kind]}`).join(', ');
}

export default function VisitPortal({ onClose, standalone = false, adminOnly = false, onChange }: {
  onClose: () => void; standalone?: boolean; adminOnly?: boolean; onChange?: () => void;
}) {
  const lang = useLang();
  const l = portalLabels[lang];
  const [account, setAccount] = useState<Account | null>();
  const [registration, setRegistration] = useState(false);
  const [admin, setAdmin] = useState(adminOnly);
  const [offer, setOffer] = useState<Offer>();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [counts, setCounts] = useState<Partial<Record<TicketType, number>>>({ adult: 1 });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Problem>();
  const [reload, setReload] = useState(0);
  const price = (amount: number) => new Intl.NumberFormat(LOCALES[lang], { style: 'currency', currency: 'VND', maximumFractionDigits: 0 }).format(amount);

  useEffect(() => {
    const ctrl = new AbortController();
    const fail = (err: Error) => { if (!ctrl.signal.aborted) setError(problemOf(err)); };
    portal<Account>('/account/me', 'GET', undefined, ctrl.signal).then(setAccount, err => {
      if (err instanceof PortalError && err.status === 401) setAccount(null);
      else fail(err);
    });
    portal<Offer>('/tickets/offer', 'GET', undefined, ctrl.signal).then(setOffer, fail);
    return () => ctrl.abort();
  }, []);

  useEffect(() => {
    if (!account || busy || admin) return;
    const ctrl = new AbortController();
    let loading = false;
    const refresh = () => {
      if (loading || ctrl.signal.aborted || document.visibilityState === 'hidden') return;
      loading = true;
      portal<{ items: Ticket[] }>('/tickets', 'GET', undefined, ctrl.signal).then(result => {
        if (!ctrl.signal.aborted) setTickets(result.items);
      }, err => {
        if (ctrl.signal.aborted) return;
        if (err instanceof PortalError && err.status === 401) { setAccount(null); setTickets([]); }
        else setError(problemOf(err));
      }).finally(() => { loading = false; });
    };
    refresh();
    const timer = window.setInterval(refresh, 15000);
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', refresh);
    return () => {
      ctrl.abort(); window.clearInterval(timer);
      window.removeEventListener('focus', refresh); document.removeEventListener('visibilitychange', refresh);
    };
  }, [account, busy, admin, reload]);

  const act = async (action: () => Promise<void>) => {
    setBusy(true);
    setError(undefined);
    try { await action(); onChange?.(); } catch (err) { setError(problemOf(err)); }
    finally { setBusy(false); }
  };

  const authenticate = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const password = String(data.get('password') || '');
    if (password.length < 10 || password.length > 128) {
      setError({ key: 'errPasswordRange' });
      return;
    }
    void act(async () => setAccount(await portal<Account>(registration ? '/account/register' : '/account/login',
      'POST', { email: String(data.get('email') || '').trim(), password })));
  };
  const book = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void act(async () => {
      const items = Object.fromEntries(Object.entries(counts).filter(([, count]) => count));
      const ticket = await portal<Ticket>('/tickets', 'POST', { visit_date: data.get('visit_date'), items });
      setTickets(current => [ticket, ...current]);
    });
  };
  const transition = (ticket: Ticket, action: 'pay-demo' | 'cancel') => void act(async () => {
    const changed = await portal<Ticket>(`/tickets/${ticket.id}/${action}`, 'POST');
    setTickets(current => current.map(row => row.id === changed.id ? changed : row));
  });

  const body = <div className="visit-portal">
      {error && <p role="alert" className="portal-error">{problemText(error, lang)}</p>}
      {account === undefined && !error && <p role="status">{l.loading}</p>}
      {account === null && <>
        <p>{adminOnly ? l.adminLogin : l.demo}</p>
        <div className="portal-actions">
          <button type="button" aria-pressed={!registration} onClick={() => setRegistration(false)}>{l.login}</button>
          {!adminOnly && <button type="button" aria-pressed={registration} onClick={() => { setRegistration(true); setError(undefined); }}>{l.register}</button>}
        </div>
        <form className="portal-form" onSubmit={authenticate}>
          <label>{l.email}<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
          <label>{l.password}<input name="password" type="password" autoComplete={registration ? 'new-password' : 'current-password'} required minLength={10} maxLength={128} aria-describedby="portal-password-help" /></label>
          <small id="portal-password-help">{l.passwordHelp}</small>
          <button disabled={busy}>{registration ? l.register : l.login}</button>
        </form>
      </>}
      {account && <>
        <div className="portal-actions">
          <span className="portal-account">{account.email}</span>
          {account.role === 'admin' && !adminOnly && <>
            <button type="button" aria-pressed={!admin} onClick={() => setAdmin(false)}>{l.tickets}</button>
            <button type="button" aria-pressed={admin} onClick={() => setAdmin(true)}>{l.admin}</button>
          </>}
          <button type="button" disabled={busy} onClick={() => void act(async () => {
            await portal('/account/logout', 'POST');
            setAccount(null); setTickets([]); setAdmin(adminOnly); setRegistration(false);
          })}>{l.logout}</button>
        </div>
        {adminOnly && account.role !== 'admin' ? <p role="alert">{l.noAdmin}</p> : admin && account.role === 'admin' ? <AdminPanel /> : <>
          <p>{l.demo}</p>
          {offer && (() => {
            const types = offer.types ?? [{ id: 'adult' as TicketType, price_vnd: offer.price_vnd }];
            const max = offer.max_guests ?? 10;
            const guests = types.reduce((sum, type) => sum + (counts[type.id] ?? 0), 0);
            const total = types.reduce((sum, type) => sum + (counts[type.id] ?? 0) * type.price_vnd, 0);
            return <form className="portal-form" onSubmit={book}>
              <label>{l.date}<input name="visit_date" type="date" required defaultValue={offer.today} min={offer.today} max={offer.last_date} /></label>
              <fieldset className="portal-types">
                <legend>{l.types}</legend>
                {types.map(type => <label key={type.id}>{l[type.id]} · {price(type.price_vnd)}
                  <input type="number" min={0} max={max} value={counts[type.id] ?? 0}
                    onChange={event => setCounts({ ...counts, [type.id]: Math.max(0, Math.floor(Number(event.target.value) || 0)) })} />
                </label>)}
              </fieldset>
              {guests > max && <p role="alert" className="portal-error">{l.limit.replace('{n}', String(max))}</p>}
              <button disabled={busy || guests < 1 || guests > max}>{l.order} · {guests} {l.unit} · {l.total} {price(total)}</button>
            </form>;
          })()}
          <h3>{l.tickets}</h3>
          <div className="portal-actions"><button type="button" disabled={busy} onClick={() => { setError(undefined); setReload(n => n + 1); }}>{l.refresh}</button></div>
          {!tickets.length && <p>{l.empty}</p>}
          {tickets.map(ticket => {
            const qrUrl = mgUrl(`/api/tickets/${ticket.id}/qr`);
            const expired = !!offer && ticket.visit_date < offer.today;
            return <article key={ticket.id} className="portal-card">
              <span>{l.orderId}: <code>{ticket.id}</code></span>
              <strong>{formatVisitDate(ticket.visit_date, lang, '2-digit')} · {ticket.quantity} · {price(ticket.total_vnd)}</strong>
              <span>{ticketSummary(ticket, l)}</span>
              <span>{l[ticket.status]}{ticket.status === 'used' && ticket.used_at
                ? ` · ${l.usedAt} ${formatDateTime(ticket.used_at, lang)}` : ''}</span>
              {expired && ticket.status !== 'used' && ticket.status !== 'cancelled' && <span>{l.expired}</span>}
              {ticket.status === 'pending' && <div className="portal-actions">
                <button type="button" disabled={busy || expired} onClick={() => transition(ticket, 'pay-demo')}>{l.pay}</button>
                <button type="button" disabled={busy} onClick={() => transition(ticket, 'cancel')}>{l.cancel}</button>
              </div>}
              {ticket.status === 'paid' && !expired && <div className="portal-qr">
                <img src={qrUrl} alt={l.qr} width={144} height={144} />
                <a href={qrUrl} download={`ve-${ticket.id}.png`}>{l.download}</a>
              </div>}
            </article>;
          })}
        </>}
      </>}
    </div>;
  return standalone ? body : <Modal title={l.title} icon={<TicketIcon aria-hidden="true" />} onClose={onClose} wide onMap>{body}</Modal>;
}
