import { useEffect, useState, type FormEvent } from 'react';
import { ArrowRight, Camera, CheckCircle2, Clock3, Plus, QrCode, Ticket as TicketIcon, Wallet, X } from 'lucide-react';
import { portal, type Ticket, type TicketType } from './visitPortalApi';
import { MG } from './mg';
import { type Access, money, useRevision } from './workspace';
import { useLang } from './i18n';
import { LOCALE, PORTAL_TEXT, TICKET_STATE_LABELS, TICKET_TYPE_NAMES } from './portalI18n';
import VisitMeter from './VisitMeter';
import QrCamera from './QrCamera';
import VnpayCheckout from './VnpayCheckout';
import { VNPAY_TEXT } from './vnpayText';
import VisitDialog from './VisitDialog';
import Tabs, { useTabs } from './Tabs';

export type TicketVisit = { started_at: number; expires_at: number; ended_at: number | null; end_reason: string | null; duration_seconds: number };
export type ClientTicket = Ticket & { payment_path?: string | null; duration_seconds: number; web_remaining: number; web_consumed: number; visits?: TicketVisit[] };
type Offer = { today: string; payment?: 'demo' | 'vnpay'; last_date: string; duration_seconds: number; types: { id: TicketType; price_vnd: number }[] };

export default function ClientDashboard({ access }: { access: Access }) {
  const lang = useLang();
  const t = PORTAL_TEXT[lang];
  const v = VNPAY_TEXT[lang];
  const names = TICKET_TYPE_NAMES[lang];
  const states = TICKET_STATE_LABELS[lang];
  const filters = [
    { id: 'all', label: t.filterAll },
    { id: 'available', label: t.filterAvailable },
    { id: 'pending', label: t.filterPending },
    { id: 'cancelled', label: t.filterCancelled },
    { id: 'visited', label: t.filterVisited },
  ];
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
  const vnpay = offer?.payment === 'vnpay';
  useEffect(() => {
    const ctrl = new AbortController();
    void Promise.all([portal<Offer>('/tickets/offer', 'GET', undefined, ctrl.signal),
      portal<{ items: ClientTicket[] }>('/tickets', 'GET', undefined, ctrl.signal)]).then(([o, rows]) => {
      if (ctrl.signal.aborted) return; setOffer(o); setOrders(rows.items); setDate(v => v || o.today);
    }, err => { if (!ctrl.signal.aborted) setError((err as Error).message); });
    return () => ctrl.abort();
  }, [revision]);
  // Đơn đang mở hộp thanh toán đã đổi trạng thái (IPN của VNPAY hoặc thiết bị khác): đóng hộp và báo kết quả.
  useEffect(() => {
    const current = payment && orders.find(r => r.id === payment.id);
    if (!payment || current?.status === 'pending') return;
    setPayment(undefined);
    if (vnpay && current?.status === 'paid') setNotice(v.paidNotice);
  }, [orders]);
  const act = async (action: () => Promise<void>) => {
    if (busy) return; setBusy(true); setError(''); setNotice('');
    try { await action(); window.dispatchEvent(new Event('museum-data-changed')); }
    catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  const book = (event: FormEvent) => {
    event.preventDefault();
    void act(async () => {
      const ticket = await portal<ClientTicket>('/tickets', 'POST', { visit_date: date, items: counts });
      setOrders(rows => [ticket, ...rows]); setPayment(ticket); setNotice(vnpay ? v.createdNotice : t.orderCreatedNotice);
    });
  };
  const scan = async (code: string) => {
    await portal('/tickets/payment/scan', 'POST', { code });
    setCamera(false); setPayment(undefined); setNotice(t.demoPaySuccessNotice);
    window.dispatchEvent(new Event('museum-data-changed'));
  };
  const total = offer?.types.reduce((v, item) => v + item.price_vnd * counts[item.id], 0) ?? 0;
  const quantity = Object.values(counts).reduce((a, b) => a + b, 0);
  const shown = orders.filter(row => filter === 'all' || (filter === 'visited' ? !!row.visits?.length || !!row.used_at
    : filter === 'available' ? row.web_remaining > 0 && row.visit_date === offer?.today : row.status === filter));
  const clock = (sec: number) => { const d = new Date(sec * 1000);
    return `${d.toLocaleTimeString(LOCALE[lang], { hour: '2-digit', minute: '2-digit' })}, ${d.toLocaleDateString(LOCALE[lang], { day: '2-digit', month: '2-digit', year: 'numeric' })}`; };
  const visitState = (v: TicketVisit) => v.ended_at ? t.visitStopped : v.expires_at * 1000 < Date.now() ? t.visitExpired : t.visitActive;
  const reason = new URLSearchParams(window.location.search).get('reason');
  return <>
    <section className="dashboard-hero"><div><span className="eyebrow">{t.ticketsEyebrow}</span><h1>{t.ticketsHero1}<br /><em>{t.ticketsHero2}</em></h1><p>{t.ticketsHeroDesc(Math.round((offer?.duration_seconds ?? 300) / 60))}</p>
      <div className="hero-actions"><a className="primary" href="/">{access.allowed ? t.continueVisit : t.enterMuseum}<ArrowRight size={18} /></a>{!vnpay && <button className="secondary" onClick={() => setCamera(true)}><Camera size={18} />{t.scanPaymentQr}</button>}</div>
    </div><div className="hero-ticket" aria-hidden="true"><TicketIcon /><span>{t.parallel17}</span><strong>{String(access.available_today ?? 0).padStart(2, '0')}</strong><small>{t.readyToday}</small></div></section>
    {reason && <p className="ws-note" role="status">{reason === 'expired' ? t.reasonExpired : t.reasonNoPass}</p>}
    {error && <p className="ws-error" role="alert">{error}</p>}{notice && <p className="ws-success" role="status"><CheckCircle2 size={18} />{notice}</p>}
    <div className="metric-grid"><Metric icon={<Wallet />} label={t.metricPurchased} value={access.purchased_units ?? 0} /><Metric icon={<TicketIcon />} label={t.metricAvailable} value={access.available_today ?? 0} /><Metric icon={<Clock3 />} label={t.metricConsumed} value={access.consumed_units ?? 0} /><Metric icon={<QrCode />} label={t.metricPending} value={access.pending_units ?? 0} /></div>
    {access.active && <section className="ws-card current-visit"><VisitMeter access={access} /><a href="/">{t.backToJourney} <ArrowRight size={16} /></a></section>}
    <div className="client-columns"><section className="ws-card booking-card"><div className="card-heading"><span className="soft-icon"><Plus /></span><div><h2>{t.bookTitle}</h2><p>{t.bookSubtitle}</p></div></div>
      {offer && <form className="ws-form" onSubmit={book}><label>{t.visitDate}<input type="date" value={date} min={offer.today} max={offer.last_date} onChange={e => setDate(e.target.value)} required /></label>
        <div className="ticket-type-list">{offer.types.map(item => <label key={item.id} className="ticket-type"><span><strong>{names[item.id]}</strong><small>{money(item.price_vnd)} / {t.perPass}</small></span><input aria-label={t.ticketCountAria(names[item.id])} type="number" min={0} max={10} value={counts[item.id]} onChange={e => setCounts(v => ({ ...v, [item.id]: Math.max(0, Math.min(10, Math.floor(Number(e.target.value) || 0))) }))} /></label>)}</div>
        <div className="booking-total"><span>{t.passesLimit(quantity)}</span><strong>{money(total)}</strong></div>
        <button className="primary" disabled={busy || quantity < 1 || quantity > 10}>{busy ? t.creatingOrder : t.createOrderBtn}<ArrowRight size={18} /></button><small>{vnpay ? v.bookingNote : t.demoBookingNote}</small>
      </form>}
    </section><section className="ws-card ticket-history"><div className="card-heading"><div><h2>{t.myTickets}</h2><p>{t.myTicketsDesc}</p></div><span className="count-badge">{t.ordersCount(orders.length)}</span></div>
      <Tabs label={t.filterTicketsAria} ids={tabIds} value={filter} onChange={setFilter} items={filters} />
      <div role="tabpanel" id={tabIds.panelId} aria-labelledby={tabIds.tabId(filter)}>
      {!shown.length && <div className="ws-empty"><TicketIcon /><h3>{t.emptyTicketsTitle}</h3><p>{t.emptyTicketsDesc}</p></div>}
      {shown.map(row => <article className="digital-ticket" key={row.id}><div className="ticket-top"><span className={`status-pill ${row.status}`}>{access.active?.ticket_id === row.id ? t.statusVisiting : row.visit_date < (offer?.today ?? '') && row.status !== 'cancelled' ? t.statusPastDate : row.status !== 'pending' && row.status !== 'cancelled' && row.web_remaining === 0 ? t.statusWebExhausted : states[row.status]}</span><strong>{money(row.total_vnd)}</strong></div>
        <h3>{new Date(row.visit_date + 'T00:00:00').toLocaleDateString(LOCALE[lang], { day: '2-digit', month: 'long', year: 'numeric' })}</h3>
        <p>{t.ticketMeta(row.quantity, Math.round(row.duration_seconds / 60), row.web_consumed, row.web_remaining)}</p><small>{t.orderIdPrefix} {row.id}</small>
        {row.visit_date < (offer?.today ?? '') && <span className="status-pill cancelled">{t.statusPastDate}</span>}
        <div className="ticket-actions">{row.status === 'pending' && <><button className="primary small" disabled={busy || row.visit_date < (offer?.today ?? '')} onClick={() => setPayment(row)}>{t.showPayQr}</button><button className="text-button danger" disabled={busy} onClick={() => void act(async () => { await portal(`/tickets/${row.id}/cancel`, 'POST'); setNotice(t.orderCancelledNotice); })}>{t.cancelOrder}</button></>}
          {!!row.visits?.length && <details className="visit-log" open={filter === 'visited'}><summary>{t.visitsTitle(row.visits.length)}</summary>
            <ol>{row.visits.map((v, i) => <li key={v.started_at}>{t.visitLine(i + 1, clock(v.started_at), Math.round(v.duration_seconds / 60))} · {visitState(v)}</li>)}</ol>
            {row.used_at && <p>{t.gateAdmitted(clock(row.used_at))}</p>}</details>}
          {!row.visits?.length && row.used_at && <small>{t.gateAdmitted(clock(row.used_at))}</small>}
          {row.status === 'paid' && <details><summary>{t.gateQrSummary}</summary><img width={150} height={150} src={`${MG}/api/tickets/${row.id}/qr`} alt={t.gateQrSummary} loading="lazy" /><p>{t.gateQrNote}</p></details>}
        </div></article>)}
      </div>
    </section></div>
    {payment && vnpay && <VisitDialog title={payment.total_vnd ? v.title : v.freeTitle} className="payment-dialog" onClose={() => setPayment(undefined)}><button className="icon-button close" aria-label={t.closePaymentAria} onClick={() => setPayment(undefined)}><X size={18} aria-hidden="true" /></button>
      {payment.total_vnd ? <><span className="eyebrow">{v.eyebrow}</span><h2>{v.heading}</h2><p>{t.payDialogOrder(payment.id.slice(-8), payment.quantity)}</p><VnpayCheckout ticketId={payment.id} amount={payment.total_vnd} /></>
        : <><h2>{v.freeTitle}</h2><p>{v.freeHint}</p><button className="primary" disabled={busy} onClick={() => void act(async () => { await portal(`/tickets/${payment.id}/pay-demo`, 'POST'); })}>{v.freeConfirm}</button></>}
    </VisitDialog>}
    {payment && !vnpay && <VisitDialog title={t.payDialogTitle} className="payment-dialog" onClose={() => setPayment(undefined)}><button className="icon-button close" aria-label={t.closePaymentAria} onClick={() => setPayment(undefined)}><X size={18} aria-hidden="true" /></button><span className="eyebrow">{t.payDialogEyebrow}</span><h2>{t.payDialogHeading}</h2><p>{t.payDialogOrder(payment.id.slice(-8), payment.quantity)}</p>
      <img className="payment-code" width={250} height={250} src={`${MG}/api/tickets/${payment.id}/payment-qr?origin=${encodeURIComponent(window.location.origin)}`} alt={t.payDialogQrAlt} /><strong className="payment-amount">{money(payment.total_vnd)}</strong><p>{t.payDialogHint}</p>
      {payment.payment_path && <a className="primary" href={payment.payment_path}>{t.openDemoPay}<ArrowRight size={18} /></a>}<button className="secondary" onClick={() => { setPayment(undefined); setCamera(true); }}><Camera size={18} />{t.openCameraScan}</button><small>{t.noRealMoneyNote}</small>
    </VisitDialog>}
    {camera && <QrCamera onCode={scan} onClose={() => setCamera(false)} />}
  </>;
}
function Metric({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) { return <div className="metric"><span className="soft-icon">{icon}</span><div><strong>{value}</strong><span>{label}</span></div></div>; }
