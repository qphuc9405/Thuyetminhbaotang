import { useEffect, useState } from 'react';
import { CheckCircle2, LoaderCircle } from 'lucide-react';
import { portal } from './visitPortalApi';

export default function PaymentPage() {
  const [success, setSuccess] = useState(false), [error, setError] = useState('');
  useEffect(() => {
    let token = new URLSearchParams(window.location.hash.slice(1)).get('token');
    try { token ||= sessionStorage.getItem('museum-payment-token'); } catch { /* storage may be blocked */ }
    if (!token) { setError('Không tìm thấy mã thanh toán. Hãy mở lại QR của đơn vé.'); return; }
    let alive = true;
    void portal('/tickets/payment/scan', 'POST', { code: 'museum-payment:' + token }).then(() => {
      try { sessionStorage.removeItem('museum-payment-token'); } catch { /* storage may be blocked */ }
      if (alive) setSuccess(true);
    }, err => { if (alive) setError((err as Error).message); });
    return () => { alive = false; };
  }, []);
  return <section className="ws-card payment-result">{success ? <><CheckCircle2 /><span className="eyebrow">THANH TOÁN MÔ PHỎNG THÀNH CÔNG</span><h1>Vé đã sẵn sàng.</h1><p>Trạng thái đã cập nhật cho tài khoản của bạn và quản trị viên. Lượt 5 phút bắt đầu khi bạn vào bảo tàng.</p><a className="primary" href="/">Bắt đầu tham quan →</a></> : error ? <><h1>Chưa thể thanh toán</h1><p className="ws-error" role="alert">{error}</p></> : <><LoaderCircle className="spin" /><h1>Đang xác nhận QR…</h1></>}<a className="secondary" href="/tickets">Về quản lý vé</a><small>Đây là thanh toán giả. Không có tiền thật được chuyển.</small></section>;
}
