import { useState, type FormEvent, type ReactNode } from 'react';
import { ArrowRight, AudioLines, Camera, Check, Clock, Eye, EyeOff, Info, Landmark, LockKeyhole, Mail, MapPin, ShieldCheck, Ticket } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go, safeNext } from './navigation';
import { AUTH_COPY, knownServerError, LanguageSwitch, problemOf, useStoredLang, type AuthKey, type ServerProblem } from './accountI18n';
import './auth.css';

const C = AUTH_COPY;
type CopyKey = AuthKey;
/** Lỗi lưu dạng khóa (dịch lại khi đổi ngôn ngữ) hoặc lỗi gốc từ máy chủ. */
type AuthError = { key: CopyKey } | ServerProblem;
const SERVER_ERRORS: Partial<Record<number, CopyKey>> = { 401: 'err401', 403: 'err403', 409: 'err409', 422: 'err422', 429: 'err429' };

const STRENGTH_STEPS = [3, 6, 10, 14];

export default function AuthView({ register = false, admin = false }: { register?: boolean; admin?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<AuthError | null>(null);
  const [lang, chooseLang] = useStoredLang();
  const [reveal, setReveal] = useState(false);
  const [length, setLength] = useState(0);
  const t = (key: CopyKey) => C[key][lang];
  const next = safeNext(new URLSearchParams(window.location.search).get('next'));
  const isRegister = register && !admin;
  const errorText = (e: AuthError) => {
    if ('key' in e) return t(e.key);
    // Tiếng Việt giữ nguyên thông điệp máy chủ; ngôn ngữ khác dịch theo code/thông điệp đã biết, rồi theo mã trạng thái.
    if (lang === 'vi') return e.message;
    const known = e.status === undefined ? undefined : SERVER_ERRORS[e.status];
    return knownServerError(e, lang) ?? (known ? t(known) : e.message);
  };
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const form = new FormData(e.currentTarget);
    const password = String(form.get('password') || '');
    if (password.length < 10) { setError({ key: 'errShort' }); return; }
    if (register && password !== form.get('confirm')) { setError({ key: 'errMismatch' }); return; }
    setBusy(true); setError(null);
    try {
      await portal(register ? '/account/register' : '/account/login', 'POST', { email: String(form.get('email') || '').trim(), password });
      go(admin ? '/admin' : next);
    } catch (err) { setError(problemOf(err)); setBusy(false); }
  };
  const nextQuery = `?next=${encodeURIComponent(next)}`;
  const strength = STRENGTH_STEPS.filter(step => length >= step).length;
  const EyeIcon = reveal ? EyeOff : Eye;

  return <main className="auth-scene" lang={lang}>
    <div className="auth-photo" role="img" aria-label={t('photo')} />
    <div className="auth-veil" aria-hidden="true" />

    <header className="auth-topbar">
      <a className="auth-brand" href="/tickets"><span className="auth-mark"><Landmark /></span><span><strong>{t('brand')}</strong><small>{t('brandSub')}</small></span></a>
      <div className="auth-actions">
        <LanguageSwitch className="auth-chip auth-lang" lang={lang} onChange={chooseLang} label={t('language')} />
        <a className="auth-chip auth-admin-link" href={admin ? '/login' : '/admin'} aria-label={admin ? t('visitorPortal') : t('adminPortal')}>
          <ShieldCheck aria-hidden="true" /><span className="auth-chip-text">{admin ? t('visitorPortal') : t('adminPortal')}</span>
        </a>
      </div>
    </header>

    <section className="auth-story">
      <span className="auth-eyebrow">{t('eyebrow')}</span>
      <h1>{t('title1')}<br className="auth-br" /> {t('title2')}<br className="auth-br" /> <em>{t('title3')}</em></h1>
      <p className="auth-lead">{t('lead')}</p>
      <div className="auth-facts">
        <Fact icon={<MapPin />} title={t('zones')} text={t('zonesSub')} />
        <Fact icon={<AudioLines />} title={t('narration')} text="Tiếng Việt · English · 中文" />
        <Fact icon={<Ticket />} title={t('ticket')} text={t('perPass')} />
      </div>
      <p className="auth-caption"><Camera aria-hidden="true" />{t('caption')}</p>
    </section>

    <section className="auth-form-side">
      <div className="auth-column">
        <div className="auth-card">
          {!admin && <nav className={`auth-tabs${isRegister ? ' is-register' : ''}`} aria-label={t('modes')}>
            <span className="auth-tab-pill" aria-hidden="true" />
            <a href={`/login${nextQuery}`} aria-current={isRegister ? undefined : 'page'}>{t('signIn')}</a>
            <a href={`/register${nextQuery}`} aria-current={isRegister ? 'page' : undefined}>{t('create')}</a>
          </nav>}
          <h2>{admin ? t('hAdmin') : isRegister ? t('hRegister') : t('hLogin')}</h2>
          <p className="auth-sub">{admin ? t('subAdmin') : isRegister ? t('subRegister') : t('subLogin')}</p>
          {error && <p className="ws-error" role="alert">{errorText(error)}</p>}
          <form onSubmit={submit} className="auth-form">
            <div className="auth-field">
              <div className="auth-label"><label htmlFor="auth-email">{t('email')}</label></div>
              <div className="auth-input"><Mail aria-hidden="true" /><input id="auth-email" name="email" type="email" autoComplete="email" required maxLength={254} placeholder={t('emailPh')} /></div>
            </div>
            <div className="auth-field">
              <div className="auth-label"><label htmlFor="auth-password">{t('password')}</label>{register && <small id="auth-password-hint">{t('minLength')}</small>}</div>
              <div className="auth-input"><LockKeyhole aria-hidden="true" />
                <input id="auth-password" name="password" type={reveal ? 'text' : 'password'} autoComplete={register ? 'new-password' : 'current-password'} required minLength={10} maxLength={128}
                  aria-describedby={register ? 'auth-password-hint' : 'auth-password-note'} onChange={e => setLength(e.target.value.length)} />
                <button type="button" className="auth-eye" aria-label={reveal ? t('hide') : t('show')} aria-pressed={reveal} onClick={() => setReveal(v => !v)}><EyeIcon aria-hidden="true" /></button>
              </div>
              {register && <div className="auth-strength" role="meter" aria-label={t('strength')} aria-valuemin={0} aria-valuemax={4} aria-valuenow={strength}>
                {STRENGTH_STEPS.map((step, i) => <i key={step} className={i < strength ? 'ok' : undefined} />)}
              </div>}
            </div>
            {register && <div className="auth-field">
              <div className="auth-label"><label htmlFor="auth-confirm">{t('confirm')}</label></div>
              <div className="auth-input"><Check aria-hidden="true" /><input id="auth-confirm" name="confirm" type={reveal ? 'text' : 'password'} autoComplete="new-password" required minLength={10} maxLength={128} /></div>
            </div>}
            {!register && <p className="auth-hint" id="auth-password-note"><Info aria-hidden="true" />{t('noShare')}</p>}
            <button className="auth-submit" disabled={busy}>{busy ? t('busy') : isRegister ? t('create') : t('signIn')}<ArrowRight size={18} aria-hidden="true" /></button>
          </form>
          {!admin && <p className="auth-switch">{isRegister ? t('haveAccount') : t('newHere')} <a href={`${isRegister ? '/login' : '/register'}${nextQuery}`}>{isRegister ? t('signIn') : t('create')}</a></p>}
          <div className="auth-divider" />
          <p className="auth-demo"><ShieldCheck aria-hidden="true" />{t('demo')}</p>
        </div>
        <div className="auth-mini-facts">
          <span><MapPin aria-hidden="true" />{t('zones')}</span>
          <span><AudioLines aria-hidden="true" />{t('narrationMini')}</span>
          <span><Clock aria-hidden="true" />{t('perPass')}</span>
        </div>
      </div>
    </section>
  </main>;
}

function Fact({ icon, title, text }: { icon: ReactNode; title: string; text: string }) {
  return <div className="auth-fact"><span className="auth-fact-icon" aria-hidden="true">{icon}</span><div><strong>{title}</strong><span>{text}</span></div></div>;
}
