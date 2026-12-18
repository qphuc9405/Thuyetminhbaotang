import { useState, type FormEvent } from 'react';
import { ArrowRight, Clock3, Ticket } from 'lucide-react';
import { portal } from './visitPortalApi';
import { go, safeNext } from './navigation';

export default function AuthView({ register = false, admin = false }: { register?: boolean; admin?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const next = safeNext(new URLSearchParams(window.location.search).get('next'));
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const form = new FormData(e.currentTarget);
    const password = String(form.get('password') || '');
    const fullName = String(form.get('display_name') || '').trim().replace(/\s+/g, ' ');
    if (register && fullName.length < 2) { setError('Vui lòng nhập họ và tên.'); return; }
    if (password.length < 10) { setError('Mật khẩu cần ít nhất 10 ký tự.'); return; }
    if (register && password !== form.get('confirm')) { setError('Hai mật khẩu không trùng nhau.'); return; }
    setBusy(true); setError('');
    try {
      const email = String(form.get('email') || '').trim();
      await portal(register ? '/account/register' : '/account/login', 'POST', register ? { display_name: fullName, email, password } : { email, password });
      go(admin ? '/admin' : next);
    } catch (err) { setError((err as Error).message); setBusy(false); }
  };
  return <main className="auth-scene">
    <section className="panel auth-story"><a className="topbar-logo" href="/tickets">VĨ TUYẾN 17 · DI SẢN SỐ</a>
      <span className="eyebrow">HIỀN LƯƠNG – BẾN HẢI</span><h1>Một hành trình.<br />Những câu chuyện <em>còn mãi.</em></h1>
      <p>Khám phá di tích, lắng nghe lịch sử và lưu giữ những phút giây của riêng bạn.</p>
      <div className="auth-facts"><span><Ticket /> Vé điện tử</span><span><Clock3 /> Mỗi lượt 5 phút</span></div>
    </section>
    <section className="auth-form-side"><a className="auth-admin-link" href={admin ? '/login' : '/admin'}>{admin ? 'Dành cho khách tham quan' : 'Cổng quản trị →'}</a>
      <div className="auth-card"><p className="eyebrow">{admin ? 'KHÔNG GIAN QUẢN TRỊ' : 'CHÀO MỪNG BẠN'}</p>
        <h2>{admin ? 'Đăng nhập quản trị' : register ? 'Tạo tài khoản' : 'Đăng nhập'}</h2><p>{admin ? 'Quản lý khách hàng, vé và các phiên tham quan.' : 'Tài khoản của bạn kết nối vé và hành trình tham quan.'}</p>
        {error && <p className="ws-error" role="alert">{error}</p>}
        <form onSubmit={submit} className="ws-form">
          {register && <label>Họ và tên<input name="display_name" autoComplete="name" required minLength={2} maxLength={80} placeholder="Nguyễn Văn A" /></label>}
          <label>Email<input name="email" type="email" autoComplete="email" required maxLength={254} placeholder="ban@example.com" /></label>
          <label>Mật khẩu<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'} required minLength={10} maxLength={128} /></label>
          <small>Ít nhất 10 ký tự. Không chia sẻ mật khẩu với người khác.</small>
          {register && <label>Nhập lại mật khẩu<input name="confirm" type="password" autoComplete="new-password" required minLength={10} maxLength={128} /></label>}
          <button className="primary" disabled={busy}>{busy ? 'Đang xử lý…' : register ? 'Đăng ký tài khoản' : 'Đăng nhập'}<ArrowRight size={18} /></button>
        </form>
        {!admin && <p className="auth-switch">{register ? 'Đã có tài khoản?' : 'Lần đầu đến đây?'} <a href={`${register ? '/login' : '/register'}?next=${encodeURIComponent(next)}`}>{register ? 'Đăng nhập' : 'Đăng ký ngay'}</a></p>}
        <p className="demo-footnote">Thanh toán và thời lượng vé đang ở chế độ mô phỏng.</p>
      </div>
    </section>
  </main>;
}
