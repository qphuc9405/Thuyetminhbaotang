import { useEffect, useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';
import type { Access } from './workspace';
import VisitMeter from './VisitMeter';

export default function ProfilePanel({ access }: { access: Access }) {
  const [name, setName] = useState(access.account?.display_name ?? '');
  const [notice, setNotice] = useState(''); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwNotice, setPwNotice] = useState(''); const [pwError, setPwError] = useState(''); const [pwBusy, setPwBusy] = useState(false);
  useEffect(() => { const ctrl = new AbortController(); void portal<{ display_name: string }>('/account/profile', 'GET', undefined, ctrl.signal).then(v => setName(v.display_name), () => undefined); return () => ctrl.abort(); }, []);
  const save = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError(''); setNotice('');
    try { await portal('/account/profile', 'PATCH', { display_name: name }); setNotice('Đã lưu thông tin cá nhân.'); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  const changePassword = async (event: FormEvent) => {
    event.preventDefault(); setPwError(''); setPwNotice('');
    if (newPassword.length < 10) { setPwError('Mật khẩu mới cần ít nhất 10 ký tự.'); return; }
    if (newPassword !== confirmPassword) { setPwError('Hai mật khẩu mới không trùng nhau.'); return; }
    if (newPassword === currentPassword) { setPwError('Mật khẩu mới cần khác mật khẩu hiện tại.'); return; }
    setPwBusy(true);
    try {
      await portal('/account/password', 'POST', { current_password: currentPassword, new_password: newPassword });
      setCurrentPassword(''); setNewPassword(''); setConfirmPassword('');
      setPwNotice('Đã đổi mật khẩu thành công.');
    } catch (err) { setPwError((err as Error).message); } finally { setPwBusy(false); }
  };
  return <section className="ws-card profile-card"><span className="eyebrow">TÀI KHOẢN CÁ NHÂN</span><h1>Thông tin của bạn</h1>
    {notice && <p role="status" className="ws-success">{notice}</p>}{error && <p role="alert" className="ws-error">{error}</p>}
    <form className="ws-form" onSubmit={save}><label>Họ và tên<input value={name} onChange={e => setName(e.target.value)} autoComplete="name" required minLength={2} maxLength={80} placeholder="Nguyễn Văn A" /></label><label>Email<input value={access.account?.email ?? ''} readOnly /></label><button className="primary" disabled={busy}>Lưu thông tin</button></form>
    <div className="profile-password"><h2>Đổi mật khẩu</h2>
      {pwNotice && <p role="status" className="ws-success">{pwNotice}</p>}{pwError && <p role="alert" className="ws-error">{pwError}</p>}
      <form className="ws-form" onSubmit={changePassword}>
        <label>Mật khẩu hiện tại<input type="password" value={currentPassword} onChange={e => setCurrentPassword(e.target.value)} autoComplete="current-password" required maxLength={128} /></label>
        <label>Mật khẩu mới<input type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)} autoComplete="new-password" required minLength={10} maxLength={128} /></label>
        <label>Nhập lại mật khẩu mới<input type="password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} autoComplete="new-password" required minLength={10} maxLength={128} /></label>
        <small>Mật khẩu mới từ 10 đến 128 ký tự; các phiên đăng nhập khác sẽ được đăng xuất.</small>
        <button className="primary" disabled={pwBusy}>Đổi mật khẩu</button>
      </form>
    </div>
    <VisitMeter access={access} />
    {access.account?.role !== 'admin' && <label className="renew-choice"><input type="checkbox" checked={access.auto_renew ?? true} onChange={e => { setError(''); void portal('/account/preferences', 'PATCH', { auto_renew: e.target.checked }).catch(err => setError((err as Error).message)); }} />Tự dùng lượt tiếp theo khi hết giờ</label>}
    <p>Đã mua {access.purchased_units ?? 0} lượt · Còn {access.available_today ?? 0} lượt chưa bắt đầu hôm nay.</p><a className="secondary" href="/tickets">Quản lý vé của tôi →</a>
  </section>;
}
