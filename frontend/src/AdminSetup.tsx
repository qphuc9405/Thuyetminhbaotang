import { useState, type FormEvent } from 'react';
import { portal } from './visitPortalApi';

export default function AdminSetup() {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const token = new URLSearchParams(window.location.hash.slice(1)).get('token');
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const password = String(values.get('password') || '');
    const fullName = String(values.get('display_name') || '').trim().replace(/\s+/g, ' ');
    if (fullName.length < 2) { setError('Vui lòng nhập họ và tên.'); return; }
    if (password.length < 10) { setError('Mật khẩu cần ít nhất 10 ký tự.'); return; }
    if (password !== values.get('confirm')) { setError('Hai mật khẩu không trùng nhau.'); return; }
    setBusy(true); setError('');
    try {
      await portal('/account/admin-setup', 'POST', { token, display_name: fullName, email: values.get('email'), password });
      window.location.replace('/admin');
    } catch (err) { setError((err as Error).message); setBusy(false); }
  };
  if (!token) return <p role="alert">Hãy mở link thiết lập riêng được tạo trên máy chủ. Trang này không cho phép đăng ký admin công khai.</p>;
  return <>
    <p>Tạo tài khoản quản trị đầu tiên bằng link riêng, dùng một lần. Bạn tự đặt mật khẩu; hệ thống không có mật khẩu admin mặc định.</p>
    {error && <p role="alert" className="portal-error">{error}</p>}
    <form className="portal-form" onSubmit={submit}>
      <label>Họ và tên<input name="display_name" autoComplete="name" required minLength={2} maxLength={80} /></label>
      <label>Email quản trị<input name="email" type="email" autoComplete="email" required maxLength={254} /></label>
      <label>Mật khẩu quản trị<input name="password" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>
      <small>Mật khẩu từ 10 đến 128 ký tự.</small>
      <label>Nhập lại mật khẩu<input name="confirm" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>
      <button disabled={busy}>{busy ? 'Đang tạo…' : 'Tạo tài khoản quản trị'}</button>
    </form>
  </>;
}
