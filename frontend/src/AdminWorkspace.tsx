import { useEffect, useState, type FormEvent } from 'react';
import { Activity, ArrowRight, Clock3, LayoutDashboard, Settings2, ShieldCheck, Ticket, Users, BookOpen, ScanLine, ScrollText } from 'lucide-react';
import { portal } from './visitPortalApi';
import { money, useRevision } from './workspace';
import { useLang } from './i18n';
import { tAdmin, type AdminKey } from './adminI18n';
import { formatDateTime, problemOf, problemText, type Problem } from './accountI18n';
import AdminTicketOrders from './AdminTicketOrders';
import AdminPanel from './AdminPanel';

type User = { id: string; email: string; role: string; disabled: boolean; display_name: string };
type LiveVisit = { account_id: string; email: string; started_at: number; expires_at: number; duration_seconds: number };
type Settings = { duration_seconds: number; prices: Record<string, number> };
type Stats = { visitors: number; admissions: number; demo_total_vnd: number; tickets: Record<string, number> };
const pages: { id: string; name: AdminKey; icon: typeof Users }[] = [{ id: 'overview', name: 'pOverview', icon: LayoutDashboard }, { id: 'orders', name: 'pOrders', icon: Ticket },
  { id: 'users', name: 'pUsers', icon: Users }, { id: 'visits', name: 'pVisits', icon: Activity },
  { id: 'gate', name: 'pGate', icon: ScanLine }, { id: 'content', name: 'pContent', icon: BookOpen },
  { id: 'settings', name: 'pSettings', icon: Settings2 }, { id: 'audit', name: 'pAudit', icon: ScrollText }];
const PRICE_KEYS: Record<string, AdminKey> = { adult: 'priceAdult', student: 'priceStudent', senior: 'priceSenior', child: 'priceChild' };

export default function AdminWorkspace() {
  const lang = useLang();
  const t = (key: AdminKey, vars?: Record<string, string | number>) => tAdmin(lang, key, vars);
  const [page, setPage] = useState('overview');
  const [stats, setStats] = useState<Stats>(); const [users, setUsers] = useState<User[]>([]);
  const [userTotal, setUserTotal] = useState(0), [userPage, setUserPage] = useState(1);
  const [q, setQ] = useState(''); const [search, setSearch] = useState('');
  const [visits, setVisits] = useState<LiveVisit[]>([]); const [settings, setSettings] = useState<Settings>();
  const [audit, setAudit] = useState<{ action: string; actor_id: string; target: string; at: number }[]>([]);
  const [error, setError] = useState<Problem>(), [notice, setNotice] = useState(false), [busy, setBusy] = useState(false);
  const [tick, setTick] = useState(Date.now());
  const revision = useRevision();
  useEffect(() => { const t = setInterval(() => setTick(Date.now()), 1000); return () => clearInterval(t); }, []);
  useEffect(() => {
    const ctrl = new AbortController();
    const get = <T,>(path: string) => portal<T>(path, 'GET', undefined, ctrl.signal);
    void Promise.all([get<Stats>('/admin/stats').then(setStats), get<{ items: LiveVisit[] }>('/admin/visits').then(v => setVisits(v.items)),
      page === 'users' ? get<{ items: User[]; total: number }>(`/admin/users?q=${encodeURIComponent(search)}&page=${userPage}`).then(v => { setUsers(v.items); setUserTotal(v.total); }) : Promise.resolve(),
      page === 'audit' ? get<{ items: typeof audit }>('/admin/audit').then(v => setAudit(v.items)) : Promise.resolve(),
    ]).catch(err => { if (!ctrl.signal.aborted) setError(problemOf(err)); });
    return () => ctrl.abort();
  }, [page, revision, search, userPage]);
  useEffect(() => { if (page === 'settings') void portal<Settings>('/admin/settings').then(setSettings, err => setError(problemOf(err))); }, [page]);
  const act = async (action: () => Promise<void>) => {
    setBusy(true); setError(undefined); setNotice(false);
    try { await action(); setNotice(true); window.dispatchEvent(new Event('museum-data-changed')); }
    catch (err) { setError(problemOf(err)); } finally { setBusy(false); }
  };
  const createUser = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault(); const form = event.currentTarget; const values = new FormData(form);
    void act(async () => { await portal('/admin/users', 'POST', Object.fromEntries(values)); form.reset(); });
  };
  return <div className="admin-layout"><aside className="admin-sidebar"><span className="admin-mark"><ShieldCheck /> {t('studio')}</span><h2>{t('sideTitle1')}<br />{t('sideTitle2')}</h2><nav aria-label={t('navAria')}>{pages.map(p => <button key={p.id} aria-current={p.id === page ? 'page' : undefined} onClick={() => { setPage(p.id); setError(undefined); setNotice(false); }}><p.icon size={19} />{t(p.name)}{p.id === 'visits' && visits.length > 0 && <b>{visits.length}</b>}</button>)}</nav><div className="sidebar-foot"><span className="live-dot" />{t('liveSync')}<br /><small>{t('demoMode')}</small></div></aside>
    <div className="admin-main"><header className="page-heading"><div><span className="eyebrow">{t('headEyebrow')}</span><h1>{t(pages.find(p => p.id === page)?.name ?? 'pOverview')}</h1></div><span className="status-pill paid">{t('demoWorkspace')}</span></header>
      {error && <p role="alert" className="ws-error">{problemText(error, lang)}</p>}{notice && <p role="status" className="ws-success">{t('updated')}</p>}
      {page === 'overview' && <><div className="metric-grid">{[[Users, stats?.visitors ?? 0, t('mVisitors')], [Ticket, Object.values(stats?.tickets ?? {}).reduce((a, b) => a + b, 0), t('mOrders')], [Activity, visits.length, t('pVisits')], [Clock3, stats?.admissions ?? 0, t('mAdmissions')]].map(([Icon, value, text], i) => { const C = Icon as typeof Users; return <div className="metric" key={i}><span className="soft-icon"><C /></span><div><strong>{String(value)}</strong><span>{String(text)}</span></div></div>; })}</div>
        <section className="admin-overview-hero"><span className="eyebrow">{t('ovEyebrow')}</span><h2>{t('ovTitle1')}<br />{t('ovTitle2')}</h2><p>{t('ovRevenue')}</p><strong>{money(stats?.demo_total_vnd ?? 0, lang)}</strong><button className="primary" onClick={() => setPage('orders')}>{t('ovLedger')}<ArrowRight size={18} /></button></section><LiveTable visits={visits} now={tick} busy={busy} onEnd={id => void act(async () => { await portal(`/admin/visits/${id}/end`, 'POST'); })} /></>}
      {page === 'orders' && <section className="ws-card"><AdminTicketOrders revision={revision} /></section>}
      {page === 'visits' && <LiveTable visits={visits} now={tick} busy={busy} onEnd={id => void act(async () => { await portal(`/admin/visits/${id}/end`, 'POST'); })} />}
      {page === 'users' && <><section className="ws-card"><div className="card-heading"><div><h2>{t('usersTitle')}</h2><p>{t('usersCount', { n: userTotal })}</p></div><form className="ws-inline" onSubmit={e => { e.preventDefault(); setUserPage(1); setSearch(q); }}><input aria-label={t('usersSearch')} value={q} onChange={e => setQ(e.target.value)} placeholder={t('usersSearchPh')} /><button className="secondary">{t('search')}</button></form></div><div className="ws-table-wrap"><table className="ws-table"><thead><tr><th>{t('thAccount')}</th><th>{t('thRole')}</th><th>{t('thStatus')}</th><th>{t('thActions')}</th></tr></thead><tbody>{users.map(u => <tr key={u.id}><td><strong>{u.display_name || u.email.split('@')[0]}</strong><small>{u.email}</small></td><td>{t(u.role === 'admin' ? 'roleAdmin' : 'roleVisitor')}</td><td><span className={`status-pill ${u.disabled ? 'cancelled' : 'paid'}`}>{t(u.disabled ? 'locked' : 'activeAccount')}</span></td><td>{u.role !== 'admin' && <button disabled={busy} className="secondary small" onClick={() => void act(async () => { await portal(`/admin/users/${u.id}`, 'PATCH', { disabled: !u.disabled }); })}>{t(u.disabled ? 'unlock' : 'lock')}</button>}</td></tr>)}</tbody></table></div><div className="ws-inline"><button className="secondary" disabled={userPage <= 1} onClick={() => setUserPage(n => n - 1)}>{t('prev')}</button><span>{t('pageN', { n: userPage })}</span><button className="secondary" disabled={userPage * 25 >= userTotal} onClick={() => setUserPage(n => n + 1)}>{t('next')}</button></div></section>
        <section className="ws-card"><h2>{t('createUser')}</h2><form className="ws-form user-create" onSubmit={createUser}><label>{t('email')}<input type="email" name="email" required maxLength={254} /></label><label>{t('initialPassword')}<input type="password" name="password" minLength={10} maxLength={128} required /></label><label>{t('thRole')}<select name="role"><option value="visitor">{t('roleVisitor')}</option><option value="admin">{t('roleAdminOption')}</option></select></label><button className="primary" disabled={busy}>{t('createUser')}</button></form></section></>}
      {page === 'gate' && <section className="ws-card legacy-admin"><AdminPanel section="gate" /></section>}
      {page === 'content' && <section className="ws-card legacy-admin"><AdminPanel section="content" /></section>}
      {page === 'settings' && settings && <section className="ws-card config-card"><h2>{t('settingsTitle')}</h2><p>{t('settingsNote')}</p><form className="ws-form" onSubmit={e => { e.preventDefault(); void act(async () => { setSettings(await portal<Settings>('/admin/settings', 'PATCH', settings)); }); }}><label>{t('durationMinutes')}<input type="number" min={1} max={60} step={1} value={settings.duration_seconds / 60} onChange={e => setSettings({ ...settings, duration_seconds: Number(e.target.value) * 60 })} /></label>{Object.entries(settings.prices).map(([k, value]) => <label key={k}>{t('priceOf', { x: PRICE_KEYS[k] ? t(PRICE_KEYS[k]) : k })}<input type="number" min={0} max={10000000} step={1} value={value} onChange={e => setSettings({ ...settings, prices: { ...settings.prices, [k]: Number(e.target.value) } })} /></label>)}<button className="primary" disabled={busy}>{t('saveSettings')}</button></form></section>}
      {page === 'audit' && <section className="ws-card"><h2>{t('auditTitle')}</h2><div className="ws-table-wrap"><table className="ws-table"><thead><tr><th>{t('thTime')}</th><th>{t('thActions')}</th><th>{t('thTarget')}</th></tr></thead><tbody>{audit.map((r, i) => <tr key={i}><td>{formatDateTime(r.at, lang)}</td><td>{r.action}</td><td><code>{r.target}</code></td></tr>)}</tbody></table>{!audit.length && <p className="ws-empty">{t('auditEmpty')}</p>}</div></section>}
    </div></div>;
}
function LiveTable({ visits, now, busy, onEnd }: { visits: LiveVisit[]; now: number; busy: boolean; onEnd: (id: string) => void }) { const lang = useLang(); const t = (key: AdminKey, vars?: Record<string, string>) => tAdmin(lang, key, vars); return <section className="ws-card"><div className="card-heading"><h2>{t('liveTitle')}</h2><span className="status-pill paid"><span className="live-dot" /> {t('live')}</span></div>{!visits.length ? <div className="ws-empty"><Activity /><p>{t('liveEmpty')}</p></div> : <div className="ws-table-wrap"><table className="ws-table"><thead><tr><th>{t('thVisitor')}</th><th>{t('thRemaining')}</th><th>{t('thProgress')}</th><th>{t('thControls')}</th></tr></thead><tbody>{visits.map(v => { const seconds = Math.max(0, Math.ceil(v.expires_at - now / 1000)); return <tr key={v.account_id}><td>{v.email}</td><td>{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</td><td><progress value={seconds} max={v.duration_seconds} aria-label={t('timeOf', { x: v.email })} /></td><td><button className="text-button danger" disabled={busy} onClick={() => onEnd(v.account_id)}>{t('endVisit')}</button></td></tr>; })}</tbody></table></div>}</section>; }
