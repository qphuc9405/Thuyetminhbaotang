import { useState, type FormEvent } from 'react';
import { ArrowRight, Clock3, Ticket } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go, safeNext } from './navigation';
import { useLang, type Lang } from './i18n';
import { PORTAL_TEXT, PortalLangSwitch } from './portalI18n';

export default function AuthView({ register = false, admin = false, onLangChange }: { register?: boolean; admin?: boolean; onLangChange?: (l: Lang) => void }) {
  const lang = useLang();
  const t = PORTAL_TEXT[lang];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const next = safeNext(new URLSearchParams(window.location.search).get('next'));
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const form = new FormData(e.currentTarget);
    const password = String(form.get('password') || '');
    const fullName = String(form.get('display_name') || '').trim().replace(/\s+/g, ' ');
    if (register && fullName.length < 2) { setError(t.errNameRequired); return; }
    if (password.length < 10) { setError(t.errPassLength); return; }
    if (register && password !== form.get('confirm')) { setError(t.errPassMismatch); return; }
    setBusy(true); setError('');
    try {
      const email = String(form.get('email') || '').trim();
      await portal(register ? '/account/register' : '/account/login', 'POST', register ? { display_name: fullName, email, password } : { email, password });
      go(admin ? '/admin' : next);
    } catch (err) { setError((err as Error).message); setBusy(false); }
  };
  return <main className="auth-scene">
    <section className="panel auth-story"><a className="topbar-logo" href="/tickets">{t.brand}</a>
      <span className="eyebrow">{t.placeSub}</span><h1>{t.authHeroTitle1}<br />{t.authHeroTitle2}<em>{t.authHeroEm}</em></h1>
      <p>{t.authHeroDesc}</p>
      <div className="auth-facts"><span><Ticket /> {t.authFactTicket}</span><span><Clock3 /> {t.authFactDuration}</span></div>
    </section>
    <section className="auth-form-side">
      <div className="auth-top-bar">
        {onLangChange && <PortalLangSwitch lang={lang} onChange={onLangChange} tone="light" />}
        <a className="auth-admin-link" href={admin ? '/login' : '/admin'}>{admin ? t.authForVisitor : t.authAdminPortal}</a>
      </div>
      <div className="auth-card"><p className="eyebrow">{admin ? t.authEyebrowAdmin : t.authEyebrowVisitor}</p>
        <h2>{admin ? t.authTitleAdmin : register ? t.authTitleRegister : t.authTitleLogin}</h2><p>{admin ? t.authDescAdmin : t.authDescVisitor}</p>
        {error && <p className="ws-error" role="alert">{error}</p>}
        <form onSubmit={submit} className="ws-form">
          {register && <label>{t.fullName}<input name="display_name" autoComplete="name" required minLength={2} maxLength={80} placeholder={t.fullNamePlaceholder} /></label>}
          <label>{t.email}<input name="email" type="email" autoComplete="email" required maxLength={254} placeholder={t.emailPlaceholder} /></label>
          <label>{t.password}<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'} required minLength={10} maxLength={128} /></label>
          <small>{t.passwordHint}</small>
          {register && <label>{t.confirmPassword}<input name="confirm" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>}
          <button className="primary" disabled={busy}>{busy ? t.processing : register ? t.registerBtn : t.loginBtn}<ArrowRight size={18} /></button>
        </form>
        {!admin && <p className="auth-switch">{register ? t.alreadyHaveAccount : t.firstTimeHere} <a href={`${register ? '/login' : '/register'}?next=${encodeURIComponent(next)}`}>{register ? t.loginBtn : t.registerNow}</a></p>}
        <p className="demo-footnote">{t.demoFootnote}</p>
      </div>
    </section>
  </main>;
}
