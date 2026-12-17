import { useEffect, useState, type FormEvent } from 'react';
import { Activity, ArrowRight, Clock3, LayoutDashboard, Settings2, ShieldCheck, Ticket, Users, BookOpen, ScanLine, ScrollText } from 'lucide-react';
import { portal } from './visitPortalApi';
import { money, useRevision } from './workspace';
import AdminTicketOrders from './AdminTicketOrders';
import AdminPanel from './AdminPanel';

type User = { id: string; email: string; role: string; disabled: boolean; display_name: string };
type LiveVisit = { account_id: string; email: string; started_at: number; expires_at: number; duration_seconds: number };
type Settings = { duration_seconds: number; prices: Record<string, number> };
type Stats = { visitors: number; admissions: number; demo_total_vnd: number; tickets: Record<string, number> };
const pages = [{ id: 'overview', name: 'Tổng quan', icon: LayoutDashboard }, { id: 'orders', name: 'Đơn & vé', icon: Ticket },
  { id: 'users', name: 'Khách hàng', icon: Users }, { id: 'visits', name: 'Lượt đang chạy', icon: Activity },
  { id: 'gate', name: 'Soát vé tại cửa', icon: ScanLine }, { id: 'content', name: 'Nội dung & tư liệu', icon: BookOpen },
  { id: 'settings', name: 'Cấu hình mô phỏng', icon: Settings2 }, { id: 'audit', name: 'Nhật ký quản trị', icon: ScrollText }];

export default function AdminWorkspace() {
  const [page, setPage] = useState('overview');
  const [stats, setStats] = useState<Stats>(); const [users, setUsers] = useState<User[]>([]);
  const [userTotal, setUserTotal] = useState(0), [userPage, setUserPage] = useState(1);
  const [q, setQ] = useState(''); const [search, setSearch] = useState('');
  const [visits, setVisits] = useState<LiveVisit[]>([]); const [settings, setSettings] = useState<Settings>();
  const [audit, setAudit] = useState<{ action: string; actor_id: string; target: string; at: number }[]>([]);
  const [error, setError] = useState(''), [notice, setNotice] = useState(''), [busy, setBusy] = useState(false);
  const [tick, setTick] = useState(Date.now());
  const revision = useRevision();
  useEffect(() => { const t = setInterval(() => setTick(Date.now()), 1000); return () => clearInterval(t); }, []);
  useEffect(() => {
    const ctrl = new AbortController();
    const get = <T,>(path: string) => portal<T>(path, 'GET', undefined, ctrl.signal);
    void Promise.all([get<Stats>('/admin/stats').then(setStats), get<{ items: LiveVisit[] }>('/admin/visits').then(v => setVisits(v.items)),
      page === 'users' ? get<{ items: User[]; total: number }>(`/admin/users?q=${encodeURIComponent(search)}&page=${userPage}`).then(v => { setUsers(v.items); setUserTotal(v.total); }) : Promise.resolve(),
      page === 'audit' ? get<{ items: typeof audit }>('/admin/audit').then(v => setAudit(v.items)) : Promise.resolve(),
    ]).catch(err => { if (!ctrl.signal.aborted) setError((err as Error).message); });
    return () => ctrl.abort();
  }, [page, revision, search, userPage]);
  useEffect(() => { if (page === 'settings') void portal<Settings>('/admin/settings').then(setSettings, err => setError((err as Error).message)); }, [page]);
  const act = async (action: () => Promise<void>) => {
    setBusy(true); setError(''); setNotice('');
    try { await action(); setNotice('Đã cập nhật thành công.'); window.dispatchEvent(new Event('museum-data-changed')); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  const createUser = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault(); const form = event.currentTarget; const values = new FormData(form);
    void act(async () => { await portal('/admin/users', 'POST', Object.fromEntries(values)); form.reset(); });
  };
  return <div className="admin-layout"><aside className="admin-sidebar"><span className="admin-mark"><ShieldCheck /> ADMIN STUDIO</span><h2>Điều hành<br />trải nghiệm.</h2><nav aria-label="Chức năng quản trị">{pages.map(p => <button key={p.id} aria-current={p.id === page ? 'page' : undefined} onClick={() => { setPage(p.id); setError(''); setNotice(''); }}><p.icon size={19} />{p.name}{p.id === 'visits' && visits.length > 0 && <b>{visits.length}</b>}</button>)}</nav><div className="sidebar-foot"><span className="live-dot" />Đồng bộ trực tiếp<br /><small>Chế độ thanh toán giả</small></div></aside>
    <div className="admin-main"><header className="page-heading"><div><span className="eyebrow">VĨ TUYẾN 17 · QUẢN TRỊ</span><h1>{pages.find(p => p.id === page)?.name}</h1></div><span className="status-pill paid">DEMO WORKSPACE</span></header>
      {error && <p role="alert" className="ws-error">{error}</p>}{notice && <p role="status" className="ws-success">{notice}</p>}
      {page === 'overview' && <><div className="metric-grid">{[[Users, stats?.visitors ?? 0, 'Tài khoản khách'], [Ticket, Object.values(stats?.tickets ?? {}).reduce((a, b) => a + b, 0), 'Đơn vé'], [Activity, visits.length, 'Lượt đang chạy'], [Clock3, stats?.admissions ?? 0, 'Lượt soát tại cửa']].map(([Icon, value, text], i) => { const C = Icon as typeof Users; return <div className="metric" key={i}><span className="soft-icon"><C /></span><div><strong>{String(value)}</strong><span>{String(text)}</span></div></div>; })}</div>
        <section className="admin-overview-hero"><span className="eyebrow">TÌNH HÌNH HOẠT ĐỘNG</span><h2>Mọi lượt tham quan,<br />trong một không gian.</h2><p>Tổng tiền mô phỏng đã xác nhận</p><strong>{money(stats?.demo_total_vnd ?? 0)}</strong><button className="primary" onClick={() => setPage('orders')}>Xem sổ đơn vé<ArrowRight size={18} /></button></section><LiveTable visits={visits} now={tick} busy={busy} onEnd={id => void act(async () => { await portal(`/admin/visits/${id}/end`, 'POST'); })} /></>}
      {page === 'orders' && <section className="ws-card"><AdminTicketOrders revision={revision} /></section>}
      {page === 'visits' && <LiveTable visits={visits} now={tick} busy={busy} onEnd={id => void act(async () => { await portal(`/admin/visits/${id}/end`, 'POST'); })} />}
      {page === 'users' && <><section className="ws-card"><div className="card-heading"><div><h2>Danh sách tài khoản</h2><p>{userTotal} tài khoản phù hợp</p></div><form className="ws-inline" onSubmit={e => { e.preventDefault(); setUserPage(1); setSearch(q); }}><input aria-label="Tìm khách hàng theo email" value={q} onChange={e => setQ(e.target.value)} placeholder="Tìm email…" /><button className="secondary">Tìm</button></form></div><div className="ws-table-wrap"><table className="ws-table"><thead><tr><th>Tài khoản</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>{users.map(u => <tr key={u.id}><td><strong>{u.display_name || u.email.split('@')[0]}</strong><small>{u.email}</small></td><td>{u.role === 'admin' ? 'Quản trị' : 'Khách tham quan'}</td><td><span className={`status-pill ${u.disabled ? 'cancelled' : 'paid'}`}>{u.disabled ? 'Đã khóa' : 'Đang hoạt động'}</span></td><td>{u.role !== 'admin' && <button disabled={busy} className="secondary small" onClick={() => void act(async () => { await portal(`/admin/users/${u.id}`, 'PATCH', { disabled: !u.disabled }); })}>{u.disabled ? 'Mở khóa' : 'Khóa tài khoản'}</button>}</td></tr>)}</tbody></table></div><div className="ws-inline"><button className="secondary" disabled={userPage <= 1} onClick={() => setUserPage(n => n - 1)}>Trước</button><span>Trang {userPage}</span><button className="secondary" disabled={userPage * 25 >= userTotal} onClick={() => setUserPage(n => n + 1)}>Sau</button></div></section>
        <section className="ws-card"><h2>Tạo tài khoản</h2><form className="ws-form user-create" onSubmit={createUser}><label>Email<input type="email" name="email" required maxLength={254} /></label><label>Mật khẩu ban đầu<input type="password" name="password" minLength={10} maxLength={128} required /></label><label>Vai trò<select name="role"><option value="visitor">Khách tham quan</option><option value="admin">Quản trị viên</option></select></label><button className="primary" disabled={busy}>Tạo tài khoản</button></form></section></>}
      {page === 'gate' && <section className="ws-card legacy-admin"><AdminPanel section="gate" /></section>}
      {page === 'content' && <section className="ws-card legacy-admin"><AdminPanel section="content" /></section>}
      {page === 'settings' && settings && <section className="ws-card config-card"><h2>Điều chỉnh mô phỏng</h2><p>Thay đổi áp dụng cho đơn mới. Vé đã mua giữ nguyên thời lượng và giá tại lúc đặt.</p><form className="ws-form" onSubmit={e => { e.preventDefault(); void act(async () => { setSettings(await portal<Settings>('/admin/settings', 'PATCH', settings)); }); }}><label>Thời lượng mỗi lượt (phút)<input type="number" min={1} max={60} step={1} value={settings.duration_seconds / 60} onChange={e => setSettings({ ...settings, duration_seconds: Number(e.target.value) * 60 })} /></label>{Object.entries(settings.prices).map(([k, value]) => <label key={k}>Giá {({ adult: 'người lớn', student: 'học sinh, sinh viên', senior: 'người cao tuổi', child: 'trẻ em' } as Record<string, string>)[k]} (₫)<input type="number" min={0} max={10000000} step={1} value={value} onChange={e => setSettings({ ...settings, prices: { ...settings.prices, [k]: Number(e.target.value) } })} /></label>)}<button className="primary" disabled={busy}>Lưu cấu hình</button></form></section>}
      {page === 'audit' && <section className="ws-card"><h2>Nhật ký thao tác</h2><div className="ws-table-wrap"><table className="ws-table"><thead><tr><th>Thời gian</th><th>Thao tác</th><th>Đối tượng</th></tr></thead><tbody>{audit.map((r, i) => <tr key={i}><td>{new Date(r.at * 1000).toLocaleString('vi-VN')}</td><td>{r.action}</td><td><code>{r.target}</code></td></tr>)}</tbody></table>{!audit.length && <p className="ws-empty">Chưa có thao tác quản trị.</p>}</div></section>}
    </div></div>;
}
function LiveTable({ visits, now, busy, onEnd }: { visits: LiveVisit[]; now: number; busy: boolean; onEnd: (id: string) => void }) { return <section className="ws-card"><div className="card-heading"><h2>Đang tham quan</h2><span className="status-pill paid"><span className="live-dot" /> Trực tiếp</span></div>{!visits.length ? <div className="ws-empty"><Activity /><p>Chưa có lượt tham quan đang chạy.</p></div> : <div className="ws-table-wrap"><table className="ws-table"><thead><tr><th>Khách tham quan</th><th>Còn lại</th><th>Tiến độ</th><th>Điều khiển</th></tr></thead><tbody>{visits.map(v => { const seconds = Math.max(0, Math.ceil(v.expires_at - now / 1000)); return <tr key={v.account_id}><td>{v.email}</td><td>{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</td><td><progress value={seconds} max={v.duration_seconds} aria-label={`Thời gian của ${v.email}`} /></td><td><button className="text-button danger" disabled={busy} onClick={() => onEnd(v.account_id)}>Kết thúc lượt</button></td></tr>; })}</tbody></table></div>}</section>; }
