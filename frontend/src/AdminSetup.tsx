import { useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';
import { useLang } from './i18n';
import { problemOf, problemText, ta, type AccountKey, type Problem } from './accountI18n';

export default function AdminSetup() {
  const lang = useLang();
  const t = (key: AccountKey) => ta(lang, key);
  const [error, setError] = useState<Problem>();
  const [busy, setBusy] = useState(false);
  const token = new URLSearchParams(window.location.hash.slice(1)).get('token');
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const password = String(values.get('password') || '');
    if (password.length < 10) { setError({ key: 'setupShort' }); return; }
    if (password !== values.get('confirm')) { setError({ key: 'setupMismatch' }); return; }
    setBusy(true); setError(undefined);
    try {
      await portal('/account/admin-setup', 'POST', { token, email: values.get('email'), password });
      window.location.replace('/admin');
    } catch (err) { setError(problemOf(err)); setBusy(false); }
  };
  if (!token) return <p role="alert">{t('setupNoToken')}</p>;
  return <>
    <p>{t('setupIntro')}</p>
    {error && <p role="alert" className="portal-error">{problemText(error, lang)}</p>}
    <form className="portal-form" onSubmit={submit}>
      <label>{t('setupEmail')}<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
      <label>{t('setupPassword')}<input name="password" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>
      <small>{t('setupHint')}</small>
      <label>{t('setupConfirm')}<input name="confirm" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>
      <button disabled={busy}>{t(busy ? 'setupBusy' : 'setupSubmit')}</button>
    </form>
  </>;
}
