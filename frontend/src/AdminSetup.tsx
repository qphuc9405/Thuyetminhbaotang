import { useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';
import { useLang } from './i18n';
import { PORTAL_TEXT } from './portalI18n';

export default function AdminSetup() {
  const lang = useLang();
  const t = PORTAL_TEXT[lang];
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const token = new URLSearchParams(window.location.hash.slice(1)).get('token');
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const password = String(values.get('password') || '');
    const fullName = String(values.get('display_name') || '').trim().replace(/\s+/g, ' ');
    if (fullName.length < 2) { setError(t.errNameRequired); return; }
    if (password.length < 10) { setError(t.errPassLength); return; }
    if (password !== values.get('confirm')) { setError(t.errPassMismatch); return; }
    setBusy(true); setError('');
    try {
      await portal('/account/admin-setup', 'POST', { token, display_name: fullName, email: values.get('email'), password });
      window.location.replace('/admin');
    } catch (err) { setError((err as Error).message); setBusy(false); }
  };
  if (!token) return <p role="alert">{t.setupNoToken}</p>;
  return <>
    <p>{t.setupIntro}</p>
    {error && <p role="alert" className="portal-error">{error}</p>}
    <form className="portal-form" onSubmit={submit}>
      <label>{t.fullName}<input name="display_name" autoComplete="name" required minLength={2} maxLength={80} /></label>
      <label>{t.adminEmail}<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
      <label>{t.adminPassword}<input name="password" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>
      <small>{t.passRangeNote}</small>
      <label>{t.confirmPassword}<input name="confirm" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>
      <button disabled={busy}>{busy ? t.creating : t.createAdminBtn}</button>
    </form>
  </>;
}
