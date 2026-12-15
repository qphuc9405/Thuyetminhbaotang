import { useCallback, useEffect, useRef, useState } from 'react';
import { Landmark, LogOut, Ticket, UserRound } from 'lucide-react';
import App from './App';
import MuseumIntro from './MuseumIntro';
import type { ZoneId } from './data';
import AdminSetup from './AdminSetup';
import AdminWorkspace from './AdminWorkspace';
import AuthView from './AuthView';
import ClientDashboard from './ClientDashboard';
import ProfilePanel from './ProfilePanel';
import MuseumAccount from './MuseumAccount';
import PaymentPage from './PaymentPage';
import { PortalError, portal } from './visitPortalApi';
import { LangContext } from './i18n';
import { LanguageSwitch, problemOf, problemText, ta, useStoredLang, type Problem } from './accountI18n';
import { go, safeNext } from './navigation';
import type { Access } from './workspace';
import './workspace.css';

export default function SiteEntry() {
  const [access, setAccess] = useState<Access>();
  const [error, setError] = useState<Problem>();
  const [retry, setRetry] = useState(0);
  const [renewing, setRenewing] = useState(false);
  const [journey, setJourney] = useState<{ id: string; owner: string; visited: ZoneId[] }>();
  const [journeyError, setJourneyError] = useState<Problem>();
  const [journeyRetry, setJourneyRetry] = useState(0);
  const [introOpen, setIntroOpen] = useState(true);
  const [introduced, setIntroduced] = useState(false);
  const attempted = useRef(false);
  const [lang, chooseLang] = useStoredLang();
  const t = (key: Parameters<typeof ta>[1]) => ta(lang, key);
  const path = window.location.pathname.replace(/\/$/, '') || '/';
  const auth = path === '/login' || path === '/register';
  const setup = path === '/admin/setup';
  const admin = path === '/admin';
  const museum = !['/tickets', '/profile', '/pay', '/login', '/register', '/admin', '/admin/setup'].includes(path);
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
        setAccess(state); setError(undefined);
        if (state.allowed) setRenewing(false);
        if (!state.account && !auth && !admin && !setup) {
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
          if (!auth && !admin && !setup) go('/login?next=' + encodeURIComponent(safeNext(path)), true);
        } else { setAccess(undefined); setError(problemOf(err)); }
      } finally { inFlight = false; }
    };
    void refresh();
    const timer = window.setInterval(() => { if (document.visibilityState !== 'hidden') void refresh(); }, museum ? 1000 : 5000);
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
    setJourneyError(undefined);
    void portal<{ id: string; visited: ZoneId[] }>('/account/journeys', 'POST', undefined, ctrl.signal).then(value => {
      if (!ctrl.signal.aborted) { setJourney({ ...value, owner }); setIntroOpen(true); setIntroduced(false); }
    }, err => { if (!ctrl.signal.aborted) setJourneyError(problemOf(err)); });
    return () => ctrl.abort();
  }, [museum, access?.allowed, access?.account?.id, journeyRetry]);
  const markVisited = useCallback(async (zone: ZoneId) => {
    if (!journey) return [];
    const saved = await portal<{ visited: ZoneId[] }>(`/account/journeys/${journey.id}/visited`, 'POST', { zone_id: zone });
    setJourney(current => current?.id === journey.id ? { ...current, visited: [...new Set([...current.visited, ...saved.visited])] } : current);
    return saved.visited;
  }, [journey?.id]);
  useEffect(() => {
    const returned = (event: PageTransitionEvent) => {
      if (!museum || !event.persisted) return;
      setJourney(undefined); setIntroOpen(true); setIntroduced(false); setJourneyRetry(v => v + 1);
    };
    window.addEventListener('pageshow', returned);
    return () => window.removeEventListener('pageshow', returned);
  }, [museum]);
  if (auth) return <AuthView register={path === '/register'} />;
  if (admin && access && !access.account) return <AuthView admin />;
  if (museum && access?.allowed && access.account) {
    if (!journey || journey.owner !== access.account.id) return <main className="museum-entry-loading" lang={lang}><Landmark /><h1>{t('entryPreparing')}</h1>{journeyError && <><p role="alert">{problemText(journeyError, lang)}</p><button onClick={() => setJourneyRetry(v => v + 1)}>{t('tryAgain')}</button></>}</main>;
    return <>{introOpen ? <MuseumIntro access={access} replay={introduced} onEnter={() => { setIntroOpen(false); setIntroduced(true); }} /> : <div hidden={renewing}><App key={access.account.id + ':' + journey.id} initialVisited={journey.visited} onZoneVisited={markVisited}
        account={variant => <MuseumAccount access={access} variant={variant} onReplayIntro={() => setIntroOpen(true)} />} /></div>}
      {renewing && <div className="renew-overlay" role="status" lang={lang}>{t('renewing')}</div>}</>;
  }
  const signOut = () => void portal('/account/logout', 'POST').then(() => go('/login', true));
  return <LangContext.Provider value={lang}><div className="workspace-shell" lang={lang}>
    <header className="workspace-header"><a className="workspace-brand" href="/tickets"><Landmark />{t('brandName')}<span>{t('brandTag')}</span></a><nav aria-label={t('navLabel')}><a href="/tickets" aria-current={path === '/tickets' ? 'page' : undefined}><Ticket size={18} />{t('navTickets')}</a><a href="/">{t('navMuseum')}</a>{access?.account?.role === 'admin' && <a href="/admin" aria-current={admin ? 'page' : undefined}>{t('navAdmin')}</a>}</nav>
      <LanguageSwitch lang={lang} onChange={chooseLang} />
      {access?.account && <div className="header-account"><a href="/profile"><UserRound size={18} /><span>{access.account.display_name || access.account.email.split('@')[0]}</span></a><button className="icon-button" aria-label={t('logout')} title={t('logout')} onClick={signOut}><LogOut size={18} /></button></div>}</header>
    <main className={`workspace-body${admin ? ' admin-body' : ''}`}>
      {error ? <section className="ws-card ws-empty"><h1>{t('connectFail')}</h1><p className="ws-error" role="alert">{problemText(error, lang)}</p><button className="primary" onClick={() => setRetry(v => v + 1)}>{t('tryAgain')}</button></section>
        : setup ? <section className="ws-card setup-card"><h1>{t('setupTitle')}</h1><AdminSetup /></section>
        : !access?.account ? <p className="loading-screen" role="status">{t('checkingSession')}</p>
        : admin ? access.account.role === 'admin' ? <AdminWorkspace key={access.account.id} /> : <section className="ws-card"><h1>{t('noAdminRight')}</h1><button className="primary" onClick={signOut}>{t('switchAccount')}</button></section>
        : path === '/profile' ? <ProfilePanel key={access.account.id} access={access} />
        : path === '/pay' ? <PaymentPage />
        : museum ? <p role="status">{t('openingJourney')}</p>
        : <ClientDashboard key={access.account.id} access={access} />}
    </main><footer className="workspace-footer"><span>{t('footerMotto')}</span><span>{t('footerDemo')}</span></footer>
  </div></LangContext.Provider>;
}
