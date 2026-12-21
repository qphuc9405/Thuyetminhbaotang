import { useEffect, useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';
import type { Access } from './workspace';
import { useLang } from './i18n';
import { PORTAL_TEXT } from './portalI18n';
import VisitMeter from './VisitMeter';

export default function ProfilePanel({ access }: { access: Access }) {
  const lang = useLang();
  const t = PORTAL_TEXT[lang];
  const [name, setName] = useState(access.account?.display_name ?? '');
  const [notice, setNotice] = useState(''); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwNotice, setPwNotice] = useState(''); const [pwError, setPwError] = useState(''); const [pwBusy, setPwBusy] = useState(false);
  useEffect(() => { const ctrl = new AbortController(); void portal<{ display_name: string }>('/account/profile', 'GET', undefined, ctrl.signal).then(v => setName(v.display_name), () => undefined); return () => ctrl.abort(); }, []);
  const save = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError(''); setNotice('');
    try { await portal('/account/profile', 'PATCH', { display_name: name }); setNotice(t.profileSaved); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  const changePassword = async (event: FormEvent) => {
    event.preventDefault(); setPwError(''); setPwNotice('');
    if (newPassword.length < 10) { setPwError(t.errNewPassLength); return; }
    if (newPassword !== confirmPassword) { setPwError(t.errNewPassMismatch); return; }
    if (newPassword === currentPassword) { setPwError(t.errNewPassSame); return; }
    setPwBusy(true);
    try {
      await portal('/account/password', 'POST', { current_password: currentPassword, new_password: newPassword });
      setCurrentPassword(''); setNewPassword(''); setConfirmPassword('');
      setPwNotice(t.passwordChanged);
    } catch (err) { setPwError((err as Error).message); } finally { setPwBusy(false); }
  };
  return <section className="ws-card profile-card"><span className="eyebrow">{t.profileEyebrow}</span><h1>{t.profileTitle}</h1>
    {notice && <p role="status" className="ws-success">{notice}</p>}{error && <p role="alert" className="ws-error">{error}</p>}
    <form className="ws-form" onSubmit={save}><label>{t.fullName}<input value={name} onChange={e => setName(e.target.value)} autoComplete="name" required minLength={2} maxLength={80} placeholder={t.fullNamePlaceholder} /></label><label>{t.email}<input value={access.account?.email ?? ''} readOnly /></label><button className="primary" disabled={busy}>{t.saveProfileBtn}</button></form>
    <div className="profile-password"><h2>{t.changePasswordTitle}</h2>
      {pwNotice && <p role="status" className="ws-success">{pwNotice}</p>}{pwError && <p role="alert" className="ws-error">{pwError}</p>}
      <form className="ws-form" onSubmit={changePassword}>
        <label>{t.currentPassword}<input type="password" value={currentPassword} onChange={e => setCurrentPassword(e.target.value)} autoComplete="current-password" required maxLength={128} /></label>
        <label>{t.newPassword}<input type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)} autoComplete="new-password" required minLength={10} maxLength={128} /></label>
        <label>{t.confirmNewPassword}<input type="password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} autoComplete="new-password" required minLength={10} maxLength={128} /></label>
        <small>{t.passwordPolicyNote}</small>
        <button className="primary" disabled={pwBusy}>{t.changePasswordTitle}</button>
      </form>
    </div>
    <VisitMeter access={access} />
    {access.account?.role !== 'admin' && <label className="renew-choice"><input type="checkbox" checked={access.auto_renew ?? true} onChange={e => { setError(''); void portal('/account/preferences', 'PATCH', { auto_renew: e.target.checked }).catch(err => setError((err as Error).message)); }} />{t.autoRenewLabel}</label>}
    <p>{t.profilePassSummary(access.purchased_units ?? 0, access.available_today ?? 0)}</p><a className="secondary" href="/tickets">{t.manageMyTickets}</a>
  </section>;
}
