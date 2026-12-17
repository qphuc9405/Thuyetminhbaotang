import { useEffect, useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';
import type { Access } from './workspace';
import VisitMeter from './VisitMeter';
import { useLang } from './i18n';
import { problemOf, problemText, ta, type AccountKey, type Problem } from './accountI18n';

export default function ProfilePanel({ access }: { access: Access }) {
  const lang = useLang();
  const t = (key: AccountKey, vars?: Record<string, string | number>) => ta(lang, key, vars);
  const [name, setName] = useState(access.account?.display_name ?? '');
  const [notice, setNotice] = useState(false); const [error, setError] = useState<Problem>(); const [busy, setBusy] = useState(false);
  useEffect(() => { const ctrl = new AbortController(); void portal<{ display_name: string }>('/account/profile', 'GET', undefined, ctrl.signal).then(v => setName(v.display_name), () => undefined); return () => ctrl.abort(); }, []);
  const save = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError(undefined);
    try { await portal('/account/profile', 'PATCH', { display_name: name }); setNotice(true); }
    catch (err) { setError(problemOf(err)); } finally { setBusy(false); }
  };
  return <section className="ws-card profile-card"><span className="eyebrow">{t('profileEyebrow')}</span><h1>{t('profileTitle')}</h1>
    {notice && <p role="status" className="ws-success">{t('profileSaved')}</p>}{error && <p role="alert" className="ws-error">{problemText(error, lang)}</p>}
    <form className="ws-form" onSubmit={save}><label>{t('displayName')}<input value={name} onChange={e => setName(e.target.value)} maxLength={80} placeholder={t('displayNamePh')} /></label><label>{t('email')}<input value={access.account?.email ?? ''} readOnly /></label><button className="primary" disabled={busy}>{t('saveProfile')}</button></form>
    <VisitMeter access={access} />
    {access.account?.role !== 'admin' && <label className="renew-choice"><input type="checkbox" checked={access.auto_renew ?? true} onChange={e => { setError(undefined); void portal('/account/preferences', 'PATCH', { auto_renew: e.target.checked }).catch(err => setError(problemOf(err))); }} />{t('autoRenew')}</label>}
    <p>{t('profileSummary', { a: access.purchased_units ?? 0, b: access.available_today ?? 0 })}</p><a className="secondary" href="/tickets">{t('manageTickets')}</a>
  </section>;
}
