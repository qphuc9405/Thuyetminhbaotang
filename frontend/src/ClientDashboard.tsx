import { useEffect, useState, type FormEvent } from 'react';
import { ArrowRight, Camera, CheckCircle2, Clock3, Plus, QrCode, Ticket as TicketIcon, Wallet, X } from 'lucide-react';
import { portal, type Ticket, type TicketType } from './visitPortalApi';
import { MG } from './mg';
import { type Access, money, ticketStates, useRevision } from './workspace';
import VisitMeter from './VisitMeter';
import QrCamera from './QrCamera';
import VisitDialog from './VisitDialog';
import Tabs, { useTabs } from './Tabs';

export type ClientTicket = Ticket & { payment_path?: string | null; duration_seconds: number; web_remaining: number; web_consumed: number };
type Offer = { today: string; last_date: string; duration_seconds: number; types: { id: TicketType; price_vnd: number }[] };
const names: Record<TicketType, string> = { adult: 'Người lớn', student: 'Học sinh · sinh viên', senior: 'Người cao tuổi', child: 'Trẻ dưới 6 tuổi' };

const filters = [{ id: 'all', label: 'Tất cả' }, { id: 'available', label: 'Còn lượt hôm nay' }, { id: 'pending', label: 'Chờ thanh toán' }, { id: 'cancelled', label: 'Đã hủy' }];

export default function ClientDashboard({ access }: { access: Access }) {
  const revision = useRevision();
  const [offer, setOffer] = useState<Offer>();
  const [orders, setOrders] = useState<ClientTicket[]>([]);
  const [counts, setCounts] = useState<Record<TicketType, number>>({ adult: 1, student: 0, senior: 0, child: 0 });
  const [date, setDate] = useState('');
  const [filter, setFilter] = useState('all');
  const tabIds = useTabs();
  const [payment, setPayment] = useState<ClientTicket>();
  const [camera, setCamera] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  useEffect(() => {
    const ctrl = new AbortController();
    void Promise.all([portal<Offer>('/tickets/offer', 'GET', undefined, ctrl.signal),
      portal<{ items: ClientTicket[] }>('/tickets', 'GET', undefined, ctrl.signal)]).then(([o, rows]) => {
      if (ctrl.signal.aborted) return; setOffer(o); setOrders(rows.items); setDate(v => v || o.today);
      setPayment(current => current && rows.items.find(r => r.id === current.id && r.status === 'pending'));
    }, err => { if (!ctrl.signal.aborted) setError((err as Error).message); });
    return () => ctrl.abort();
  }, [revision]);
  const act = async (action: () => Promise<void>) => {
    if (busy) return; setBusy(true); setError(''); setNotice('');
    try { await action(); window.dispatchEvent(new Event('museum-data-changed')); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  const book = (event: FormEvent) => {
    event.preventDefault();
    void act(async () => {
      const ticket = await portal<ClientTicket>('/tickets', 'POST', { visit_date: date, items: counts });
      setOrders(rows => [ticket, ...rows]); setPayment(ticket); setNotice('Đơn đã tạo. Quét QR để thanh toán mô phỏng.');
    });
  };
  const scan = async (code: string) => {
    await portal('/tickets/payment/scan', 'POST', { code });
    setCamera(false); setPayment(undefined); setNotice('Thanh toán demo thành công. Vé đã cập nhật cho bạn và quản trị viên.');
    window.dispatchEvent(new Event('museum-data-changed'));
  };
  const total = offer?.types.reduce((v, t) => v + t.price_vnd * counts[t.id], 0) ?? 0;
  const quantity = Object.values(counts).reduce((a, b) => a + b, 0);
  const shown = orders.filter(row => filter === 'all' || (filter === 'available' ? row.web_remaining > 0 && row.visit_date === offer?.today : row.status === filter));
  const reason = new URLSearchParams(window.location.search).get('reason');
  return <>
    <section className="dashboard-hero"><div><span className="eyebrow">VÉ & HÀNH TRÌNH CỦA BẠN</span><h1>Chạm vào lịch sử.<br /><em>Bắt đầu từ một tấm vé.</em></h1><p>Mỗi đơn vị vé mở một lượt tham quan {Math.round((offer?.duration_seconds ?? 300) / 60)} phút. Thời gian chỉ bắt đầu khi bạn vào bảo tàng.</p>
      <div className="hero-actions"><a className="primary" href="/">{access.allowed ? 'Tiếp tục tham quan' : 'Vào bảo tàng'}<ArrowRight size={18} /></a><button className="secondary" onClick={() => setCamera(true)}><Camera size={18} />Quét QR thanh toán</button></div>
    </div><div className="hero-ticket" aria-hidden="true"><TicketIcon /><span>VĨ TUYẾN 17</span><strong>{String(access.available_today ?? 0).padStart(2, '0')}</strong><small>LƯỢT SẴN SÀNG HÔM NAY</small></div></section>
    {reason && <p className="ws-note" role="status">{reason === 'expired' ? 'Lượt tham quan đã kết thúc. Bạn có thể dùng lượt còn lại hoặc mua thêm vé.' : 'Bạn cần vé đã thanh toán cho hôm nay để bắt đầu tham quan.'}</p>}
    {error && <p className="ws-error" role="alert">{error}</p>}{notice && <p className="ws-success" role="status"><CheckCircle2 size={18} />{notice}</p>}
    <div className="metric-grid"><Metric icon={<Wallet />} label="Vé đã mua" value={access.purchased_units ?? 0} /><Metric icon={<TicketIcon />} label="Lượt còn hôm nay" value={access.available_today ?? 0} /><Metric icon={<Clock3 />} label="Lượt đã bắt đầu" value={access.consumed_units ?? 0} /><Metric icon={<QrCode />} label="Vé chờ thanh toán" value={access.pending_units ?? 0} /></div>
    {access.active && <section className="ws-card current-visit"><VisitMeter access={access} /><a href="/">Trở lại hành trình <ArrowRight size={16} /></a></section>}
    <div className="client-columns"><section className="ws-card booking-card"><div className="card-heading"><span className="soft-icon"><Plus /></span><div><h2>Đặt vé tham quan</h2><p>Chọn ngày và số lượt bạn muốn trải nghiệm.</p></div></div>
      {offer && <form className="ws-form" onSubmit={book}><label>Ngày tham quan<input type="date" value={date} min={offer.today} max={offer.last_date} onChange={e => setDate(e.target.value)} required /></label>
        <div className="ticket-type-list">{offer.types.map(t => <label key={t.id} className="ticket-type"><span><strong>{names[t.id]}</strong><small>{money(t.price_vnd)} / lượt</small></span><input aria-label={`Số vé ${names[t.id]}`} type="number" min={0} max={10} value={counts[t.id]} onChange={e => setCounts(v => ({ ...v, [t.id]: Math.max(0, Math.min(10, Math.floor(Number(e.target.value) || 0))) }))} /></label>)}</div>
        <div className="booking-total"><span>{quantity} lượt · tối đa 10 / đơn</span><strong>{money(total)}</strong></div>
        <button className="primary" disabled={busy || quantity < 1 || quantity > 10}>{busy ? 'Đang tạo đơn…' : 'Tạo đơn & hiện QR'}<ArrowRight size={18} /></button><small>Giá và thanh toán mô phỏng · Không chuyển tiền thật.</small>
      </form>}
    </section><section className="ws-card ticket-history"><div className="card-heading"><div><h2>Vé của tôi</h2><p>Trạng thái tự cập nhật sau khi thanh toán.</p></div><span className="count-badge">{orders.length} đơn</span></div>
      <Tabs label="Lọc vé" ids={tabIds} value={filter} onChange={setFilter} items={filters} />
      <div role="tabpanel" id={tabIds.panelId} aria-labelledby={tabIds.tabId(filter)}>
      {!shown.length && <div className="ws-empty"><TicketIcon /><h3>Chưa có vé phù hợp</h3><p>Tạo đơn mới để bắt đầu hành trình của bạn.</p></div>}
      {shown.map(row => <article className="digital-ticket" key={row.id}><div className="ticket-top"><span className={`status-pill ${row.status}`}>{access.active?.ticket_id === row.id ? 'Đang tham quan' : row.visit_date < (offer?.today ?? '') && row.status !== 'cancelled' ? 'Đã qua ngày sử dụng' : row.status !== 'pending' && row.status !== 'cancelled' && row.web_remaining === 0 ? 'Đã dùng hết lượt web' : ticketStates[row.status]}</span><strong>{money(row.total_vnd)}</strong></div>
        <h3>{new Date(row.visit_date + 'T00:00:00').toLocaleDateString('vi-VN', { day: '2-digit', month: 'long', year: 'numeric' })}</h3>
        <p>{row.quantity} lượt × {Math.round(row.duration_seconds / 60)} phút · Đã bắt đầu {row.web_consumed} · Còn {row.web_remaining}</p><small>Mã đơn · {row.id}</small>
        {row.visit_date < (offer?.today ?? '') && <span className="status-pill cancelled">Đã qua ngày sử dụng</span>}
        <div className="ticket-actions">{row.status === 'pending' && <><button className="primary small" disabled={busy || row.visit_date < (offer?.today ?? '')} onClick={() => setPayment(row)}>Hiện QR thanh toán</button><button className="text-button danger" disabled={busy} onClick={() => void act(async () => { await portal(`/tickets/${row.id}/cancel`, 'POST'); setNotice('Đã hủy đơn vé.'); })}>Hủy đơn</button></>}
          {row.status === 'paid' && <details><summary>QR soát vé tại cửa</summary><img width={150} height={150} src={`${MG}/api/tickets/${row.id}/qr`} alt="QR soát vé tại cửa" /><p>QR này dùng để nhân viên ghi nhận vào cửa, khác với QR thanh toán.</p></details>}
        </div></article>)}
      </div>
    </section></div>
    {payment && <VisitDialog title="Thanh toán QR mô phỏng" className="payment-dialog" onClose={() => setPayment(undefined)}><button className="icon-button close" aria-label="Đóng thanh toán" onClick={() => setPayment(undefined)}><X size={18} aria-hidden="true" /></button><span className="eyebrow">THANH TOÁN MÔ PHỎNG</span><h2>Quét mã. Nhận vé.</h2><p>Đơn …{payment.id.slice(-8)} · {payment.quantity} lượt tham quan</p>
      <img className="payment-code" width={250} height={250} src={`${MG}/api/tickets/${payment.id}/payment-qr?origin=${encodeURIComponent(window.location.origin)}`} alt="QR thanh toán mô phỏng" /><strong className="payment-amount">{money(payment.total_vnd)}</strong><p>Dùng camera quét QR để xác nhận thanh toán giả. Nếu mở trên cùng điện thoại, dùng nút bên dưới.</p>
      {payment.payment_path && <a className="primary" href={payment.payment_path}>Mở thanh toán mô phỏng<ArrowRight size={18} /></a>}<button className="secondary" onClick={() => { setPayment(undefined); setCamera(true); }}><Camera size={18} />Mở camera quét mã</button><small>Không phải giao dịch ngân hàng. Không có tiền thật được chuyển.</small>
    </VisitDialog>}
    {camera && <QrCamera onCode={scan} onClose={() => setCamera(false)} />}
  </>;
}
function Metric({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) { return <div className="metric"><span className="soft-icon">{icon}</span><div><strong>{value}</strong><span>{label}</span></div></div>; }
