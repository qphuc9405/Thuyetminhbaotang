import { useEffect, useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';
import type { Access } from './workspace';
import VisitMeter from './VisitMeter';

export default function ProfilePanel({ access }: { access: Access }) {
  const [name, setName] = useState(access.account?.display_name ?? '');
  const [notice, setNotice] = useState(''); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  useEffect(() => { const ctrl = new AbortController(); void portal<{ display_name: string }>('/account/profile', 'GET', undefined, ctrl.signal).then(v => setName(v.display_name), () => undefined); return () => ctrl.abort(); }, []);
  const save = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError('');
    try { await portal('/account/profile', 'PATCH', { display_name: name }); setNotice('Đã lưu thông tin cá nhân.'); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  return <section className="ws-card profile-card"><span className="eyebrow">TÀI KHOẢN CÁ NHÂN</span><h1>Thông tin của bạn</h1>
    {notice && <p role="status" className="ws-success">{notice}</p>}{error && <p role="alert" className="ws-error">{error}</p>}
    <form className="ws-form" onSubmit={save}><label>Họ và tên<input value={name} onChange={e => setName(e.target.value)} autoComplete="name" required minLength={2} maxLength={80} placeholder="Nguyễn Văn A" /></label><label>Email<input value={access.account?.email ?? ''} readOnly /></label><button className="primary" disabled={busy}>Lưu thông tin</button></form>
    <VisitMeter access={access} />
    {access.account?.role !== 'admin' && <label className="renew-choice"><input type="checkbox" checked={access.auto_renew ?? true} onChange={e => { setError(''); void portal('/account/preferences', 'PATCH', { auto_renew: e.target.checked }).catch(err => setError((err as Error).message)); }} />Tự dùng lượt tiếp theo khi hết giờ</label>}
    <p>Đã mua {access.purchased_units ?? 0} lượt · Còn {access.available_today ?? 0} lượt chưa bắt đầu hôm nay.</p><a className="secondary" href="/tickets">Quản lý vé của tôi →</a>
  </section>;
}
