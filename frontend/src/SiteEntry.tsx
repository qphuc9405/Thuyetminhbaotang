import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { Landmark, LogOut, Ticket, UserRound } from 'lucide-react';
import AuthView from './AuthView';
import MuseumAccount, { AccountContext } from './MuseumAccount';
import { PortalError, portal } from './visitPortalApi';
import { LangContext, type Lang } from './i18n';
import { PORTAL_TEXT, PortalLangSwitch, readSavedLang, saveSavedLang } from './portalI18n';
import { go, safeNext } from './navigation';
import type { Access } from './workspace';

const App = lazy(() => import('./App'));
const MuseumIntro = lazy(() => import('./MuseumIntro'));
const AdminSetup = lazy(() => import('./AdminSetup'));
const AdminWorkspace = lazy(() => import('./AdminWorkspace'));
const ClientDashboard = lazy(() => import('./ClientDashboard'));
const ProfilePanel = lazy(() => import('./ProfilePanel'));
const PaymentPage = lazy(() => import('./PaymentPage'));
const PaymentResult = lazy(() => import('./PaymentResult'));

export default function SiteEntry() {
  const [lang, setLangState] = useState<Lang>(readSavedLang);
  const setLang = (next: Lang) => { setLangState(next); saveSavedLang(next); };
  const [access, setAccess] = useState<Access>();
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  const [renewing, setRenewing] = useState(false);
  const [journey, setJourney] = useState<{ id: string; owner: string }>();
  const [journeyError, setJourneyError] = useState('');
  const [journeyRetry, setJourneyRetry] = useState(0);
  const [introOpen, setIntroOpen] = useState(true);
  const [introduced, setIntroduced] = useState(false);
  const attempted = useRef(false);
  const path = window.location.pathname.replace(/\/$/, '') || '/';
  const auth = path === '/login' || path === '/register';
  const setup = path === '/admin/setup';
  const admin = path === '/admin';
  const paymentResult = path === '/payment-result'; // VNPAY chuyển về; xem được khi chưa đăng nhập
  const museum = !['/payment-result', '/tickets', '/profile', '/pay', '/login', '/register', '/admin', '/admin/setup'].includes(path);
  const pt = PORTAL_TEXT[lang];

  useEffect(() => {
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang;
  }, [lang]);

  useEffect(() => {
    const token = path === '/pay' ? new URLSearchParams(window.location.hash.slice(1)).get('token') : null;
    if (token) { try { sessionStorage.setItem('museum-payment-token', token); } catch { /* reopen QR after login */ } }
    const ctrl = new AbortController(); let inFlight = false;
    const refresh = async () => {
      if (inFlight || ctrl.signal.aborted) return;
      inFlight = true;
      try {
        let state = await portal<Access>(museum && attempted.current ? '/account/visit/heartbeat' : '/account/access',
          museum && attempted.current ? 'POST' : 'GET', undefined, ctrl.signal);
        if (ctrl.signal.aborted) return;
        if (museum && state.account && !attempted.current) {
          attempted.current = true;
          if (!state.allowed && state.can_enter) state = await portal<Access>('/account/visit/start', 'POST', undefined, ctrl.signal);
        }
        if (ctrl.signal.aborted) return;
        setAccess(state); setError('');
        if (state.allowed) setRenewing(false);
        if (!state.account && !auth && !admin && !setup && !paymentResult) {
          const next = safeNext(museum ? '/' + window.location.search + window.location.hash : path);
          go('/login?next=' + encodeURIComponent(next), true);
        } else if (auth && state.account) {
          go(safeNext(new URLSearchParams(window.location.search).get('next')), true);
        } else if (museum && state.account && !state.allowed) {
          go('/tickets?reason=' + (state.reason === 'ticket_required' ? 'no-pass' : 'expired'), true);
        }
      } catch (err) {
        if (ctrl.signal.aborted) return;
        if (err instanceof PortalError && (err.status === 401 || err.status === 403)) {
          setAccess({ allowed: false, account: null, reason: 'login_required' });
          if (!auth && !admin && !setup && !paymentResult) go('/login?next=' + encodeURIComponent(safeNext(path)), true);
        } else { setAccess(undefined); setError((err as Error).message); }
      } finally { inFlight = false; }
    };
    void refresh();
    // 15 giây/lần: hết lượt đã có hẹn giờ theo expires_at (bên dưới) và kênh /account/events báo thay đổi vé ngay,
    // nên heartbeat chỉ là lưới an toàn; 1 giây/lần làm mỗi khách đang xem tốn 1 request/giây trên VPS.
    const timer = window.setInterval(() => { if (document.visibilityState !== 'hidden') void refresh(); }, museum ? 15000 : 5000);
    const changed = () => { if (!museum || document.visibilityState !== 'hidden') void refresh(); };
    window.addEventListener('focus', changed); window.addEventListener('museum-account-changed', changed); window.addEventListener('museum-data-changed', changed);
    document.addEventListener('visibilitychange', changed);
    return () => { ctrl.abort(); clearInterval(timer); window.removeEventListener('focus', changed); window.removeEventListener('museum-account-changed', changed); window.removeEventListener('museum-data-changed', changed); document.removeEventListener('visibilitychange', changed); };
  }, [retry]);
  useEffect(() => {
    if (!access?.account || typeof EventSource === 'undefined') return;
    let source: EventSource | undefined;
    const connect = () => {
      if (document.visibilityState === 'hidden') { source?.close(); source = undefined; return; }
      if (source) return;
      source = new EventSource('/mg/api/account/events');
      source.onmessage = () => window.dispatchEvent(new Event('museum-data-changed'));
      source.addEventListener('signed-out', () => window.dispatchEvent(new Event('museum-account-changed')));
    };
    connect(); document.addEventListener('visibilitychange', connect);
    return () => { source?.close(); document.removeEventListener('visibilitychange', connect); };
  }, [access?.account?.id]);
  useEffect(() => {
    if (!museum || !access?.active) return;
    const timer = window.setTimeout(() => {
      setRenewing(true);
      if (!access.auto_renew || !access.available_today) go('/tickets?reason=expired', true);
      else window.dispatchEvent(new Event('museum-data-changed'));
    }, Math.max(0, access.active.expires_at - (access.server_now ?? Date.now() / 1000)) * 1000);
    return () => clearTimeout(timer);
  }, [access?.active?.id, access?.active?.expires_at, access?.server_now, access?.auto_renew, access?.available_today]);
  useEffect(() => {
    if (!museum || !access?.allowed || !access.account || journey?.owner === access.account.id) return;
    const ctrl = new AbortController(); const owner = access.account.id;
    setJourneyError('');
    void portal<{ id: string }>('/account/journeys', 'POST', undefined, ctrl.signal).then(value => {
      if (!ctrl.signal.aborted) { setJourney({ ...value, owner }); setIntroOpen(true); setIntroduced(false); }
    }, err => { if (!ctrl.signal.aborted) setJourneyError((err as Error).message); });
    return () => ctrl.abort();
  }, [museum, access?.allowed, access?.account?.id, journeyRetry]);
  useEffect(() => {
    const returned = (event: PageTransitionEvent) => {
      if (!museum || !event.persisted) return;
      setJourney(undefined); setIntroOpen(true); setIntroduced(false); setJourneyRetry(v => v + 1);
    };
    window.addEventListener('pageshow', returned);
    return () => window.removeEventListener('pageshow', returned);
  }, [museum]);
  const replayIntro = () => setIntroOpen(true);
  if (auth) return <LangContext.Provider value={lang}><AuthView register={path === '/register'} onLangChange={setLang} /></LangContext.Provider>;
  if (admin && access && !access.account) return <LangContext.Provider value={lang}><AuthView admin onLangChange={setLang} /></LangContext.Provider>;
  if (museum && access?.allowed && access.account) {
    if (!journey || journey.owner !== access.account.id) return <main className="museum-entry-loading"><Landmark /><h1>{pt.preparingJourney}</h1>{journeyError && <><p role="alert">{journeyError}</p><button onClick={() => setJourneyRetry(v => v + 1)}>{pt.retry}</button></>}</main>;
    return <LangContext.Provider value={lang}><Suspense fallback={<main className="museum-entry-loading"><Landmark /><h1>{pt.openingJourney}</h1></main>}>{introOpen ? <MuseumIntro access={access} replay={introduced} onEnter={() => { setIntroOpen(false); setIntroduced(true); }} /> : <div hidden={renewing}><AccountContext.Provider value={{ access, onReplayIntro: replayIntro }}><App key={access.account.id + ':' + journey.id} /></AccountContext.Provider></div>}</Suspense>
      {!introOpen && <MuseumAccount access={access} onReplayIntro={replayIntro} />}
      {renewing && <div className="renew-overlay" role="status">{pt.renewingPass}</div>}</LangContext.Provider>;
  }
  const signOut = () => void portal('/account/logout', 'POST').then(() => go('/login', true));
  const fallback = <p className="loading-screen" role="status">{pt.checkingSession}</p>;
  return <LangContext.Provider value={lang}><div className="workspace-shell">
    <header className="topbar workspace-header"><a className="topbar-logo" href="/tickets">{pt.brand}</a><nav aria-label={pt.navLabel}><a href="/tickets" aria-current={path === '/tickets' ? 'page' : undefined}><Ticket size={18} />{pt.myTickets}</a><a href="/">{pt.enterMuseumArrow}</a>{access?.account?.role === 'admin' && <a href="/admin" aria-current={admin ? 'page' : undefined}>{pt.adminNav}</a>}</nav>
      <div className="header-right"><PortalLangSwitch lang={lang} onChange={setLang} tone="dark" />
        {access?.account && <div className="header-account"><a href="/profile"><UserRound size={18} /><span>{access.account.display_name || access.account.email.split('@')[0]}</span></a><button className="icon-button" aria-label={pt.signOut} title={pt.signOut} onClick={signOut}><LogOut size={18} /></button></div>}
      </div></header>
    <main className={`workspace-body${admin ? ' admin-body' : ''}`}>
      <Suspense fallback={fallback}>
        {paymentResult ? <PaymentResult /> : error ? <section className="ws-card ws-empty"><h1>{pt.connErrorTitle}</h1><p className="ws-error" role="alert">{error}</p><button className="primary" onClick={() => setRetry(v => v + 1)}>{pt.retry}</button></section>
          : setup ? <section className="ws-card setup-card"><h1>{pt.adminSetupTitle}</h1><AdminSetup /></section>
          : !access?.account ? <p className="loading-screen" role="status">{pt.checkingSession}</p>
          : admin ? access.account.role === 'admin' ? <AdminWorkspace key={access.account.id} /> : <section className="ws-card"><h1>{pt.noAdminTitle}</h1><button className="primary" onClick={signOut}>{pt.switchAccount}</button></section>
          : path === '/profile' ? <ProfilePanel key={access.account.id} access={access} />
          : path === '/pay' ? <PaymentPage />
          : museum ? <p role="status">{pt.openingJourney}</p>
          : <ClientDashboard key={access.account.id} access={access} />}
      </Suspense>
    </main><footer className="workspace-footer"><span>{pt.footerLeft}</span><span>{pt.footerRight}</span></footer>
  </div></LangContext.Provider>;
}
