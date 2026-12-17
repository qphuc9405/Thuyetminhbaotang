import { useEffect, useState, type FormEvent } from 'react';
import { ArrowRight, Camera, CheckCircle2, Clock3, Plus, QrCode, Ticket as TicketIcon, Wallet } from 'lucide-react';
import { portal, type Ticket, type TicketType } from './visitPortalApi';
import { MG } from './mg';
import { type Access, useRevision } from './workspace';
import { useLang } from './i18n';
import { formatMoney, formatVisitDate, problemOf, problemText, ta, type AccountKey, type Problem } from './accountI18n';
import VisitMeter from './VisitMeter';
import QrCamera from './QrCamera';
import VisitDialog from './VisitDialog';

export type ClientTicket = Ticket & { payment_path?: string | null; duration_seconds: number; web_remaining: number; web_consumed: number };
type Offer = { today: string; last_date: string; duration_seconds: number; types: { id: TicketType; price_vnd: number }[] };
const TYPE_KEYS: Record<TicketType, AccountKey> = { adult: 'tAdult', student: 'tStudent', senior: 'tSenior', child: 'tChild' };
const STATE_KEYS: Record<ClientTicket['status'], AccountKey> = { pending: 'statePending', paid: 'statePaid', used: 'stateUsed', cancelled: 'stateCancelled' };
const FILTERS: [string, AccountKey][] = [['all', 'fAll'], ['available', 'fAvailable'], ['pending', 'fPending'], ['cancelled', 'fCancelled']];

export default function ClientDashboard({ access }: { access: Access }) {
  const revision = useRevision();
  const lang = useLang();
  const t = (key: AccountKey, vars?: Record<string, string | number>) => ta(lang, key, vars);
  const money = (v: number) => formatMoney(v, lang);
  const name = (type: TicketType) => t(TYPE_KEYS[type]);
  const perVisit = (x: string) => t('perVisit', { x });
  const countOf = (x: string) => t('countOf', { x });
  const [offer, setOffer] = useState<Offer>();
  const [orders, setOrders] = useState<ClientTicket[]>([]);
  const [counts, setCounts] = useState<Record<TicketType, number>>({ adult: 1, student: 0, senior: 0, child: 0 });
  const [date, setDate] = useState('');
  const [filter, setFilter] = useState('all');
  const [payment, setPayment] = useState<ClientTicket>();
  const [camera, setCamera] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Problem>();
  const [notice, setNotice] = useState<AccountKey>();
  useEffect(() => {
    const ctrl = new AbortController();
    void Promise.all([portal<Offer>('/tickets/offer', 'GET', undefined, ctrl.signal),
      portal<{ items: ClientTicket[] }>('/tickets', 'GET', undefined, ctrl.signal)]).then(([o, rows]) => {
      if (ctrl.signal.aborted) return; setOffer(o); setOrders(rows.items); setDate(v => v || o.today);
      setPayment(current => current && rows.items.find(r => r.id === current.id && r.status === 'pending'));
    }, err => { if (!ctrl.signal.aborted) setError(problemOf(err)); });
    return () => ctrl.abort();
  }, [revision]);
  const act = async (action: () => Promise<void>) => {
    if (busy) return; setBusy(true); setError(undefined); setNotice(undefined);
    try { await action(); window.dispatchEvent(new Event('museum-data-changed')); }
    catch (err) { setError(problemOf(err)); } finally { setBusy(false); }
  };
  const book = (event: FormEvent) => {
    event.preventDefault();
    void act(async () => {
      const ticket = await portal<ClientTicket>('/tickets', 'POST', { visit_date: date, items: counts });
      setOrders(rows => [ticket, ...rows]); setPayment(ticket); setNotice('orderCreated');
    });
  };
  const scan = async (code: string) => {
    await portal('/tickets/payment/scan', 'POST', { code });
    setCamera(false); setPayment(undefined); setNotice('paySuccess');
    window.dispatchEvent(new Event('museum-data-changed'));
  };
  const total = offer?.types.reduce((v, t) => v + t.price_vnd * counts[t.id], 0) ?? 0;
  const quantity = Object.values(counts).reduce((a, b) => a + b, 0);
  const shown = orders.filter(row => filter === 'all' || (filter === 'available' ? row.web_remaining > 0 && row.visit_date === offer?.today : row.status === filter));
  const reason = new URLSearchParams(window.location.search).get('reason');
  return <>
    <section className="dashboard-hero"><div><span className="eyebrow">{t('dashEyebrow')}</span><h1>{t('dashTitle1')}<br /><em>{t('dashTitle2')}</em></h1><p>{t('dashLead', { m: Math.round((offer?.duration_seconds ?? 300) / 60) })}</p>
      <div className="hero-actions"><a className="primary" href="/">{t(access.allowed ? 'continueVisit' : 'enterMuseum')}<ArrowRight size={18} /></a><button className="secondary" onClick={() => setCamera(true)}><Camera size={18} />{t('scanPayQr')}</button></div>
    </div><div className="hero-ticket" aria-hidden="true"><TicketIcon /><span>{t('heroBrand')}</span><strong>{String(access.available_today ?? 0).padStart(2, '0')}</strong><small>{t('readyToday')}</small></div></section>
    {reason && <p className="ws-note" role="status">{t(reason === 'expired' ? 'reasonExpired' : 'reasonNoPass')}</p>}
    {error && <p className="ws-error" role="alert">{problemText(error, lang)}</p>}{notice && <p className="ws-success" role="status"><CheckCircle2 size={18} />{t(notice)}</p>}
    <div className="metric-grid"><Metric icon={<Wallet />} label={t('mPurchased')} value={access.purchased_units ?? 0} /><Metric icon={<TicketIcon />} label={t('mAvailable')} value={access.available_today ?? 0} /><Metric icon={<Clock3 />} label={t('mConsumed')} value={access.consumed_units ?? 0} /><Metric icon={<QrCode />} label={t('mPending')} value={access.pending_units ?? 0} /></div>
    {access.active && <section className="ws-card current-visit"><VisitMeter access={access} /><a href="/">{t('backToJourney')} <ArrowRight size={16} /></a></section>}
    <div className="client-columns"><section className="ws-card booking-card"><div className="card-heading"><span className="soft-icon"><Plus /></span><div><h2>{t('bookTitle')}</h2><p>{t('bookSub')}</p></div></div>
      {offer && <form className="ws-form" onSubmit={book}><label>{t('visitDate')}<input type="date" value={date} min={offer.today} max={offer.last_date} onChange={e => setDate(e.target.value)} required /></label>
        <div className="ticket-type-list">{offer.types.map(t => <label key={t.id} className="ticket-type"><span><strong>{name(t.id)}</strong><small>{perVisit(money(t.price_vnd))}</small></span><input aria-label={countOf(name(t.id))} type="number" min={0} max={10} value={counts[t.id]} onChange={e => setCounts(v => ({ ...v, [t.id]: Math.max(0, Math.min(10, Math.floor(Number(e.target.value) || 0))) }))} /></label>)}</div>
        <div className="booking-total"><span>{t('bookTotal', { n: quantity })}</span><strong>{money(total)}</strong></div>
        <button className="primary" disabled={busy || quantity < 1 || quantity > 10}>{t(busy ? 'creating' : 'createOrder')}<ArrowRight size={18} /></button><small>{t('demoPrice')}</small>
      </form>}
    </section><section className="ws-card ticket-history"><div className="card-heading"><div><h2>{t('navTickets')}</h2><p>{t('myTicketsSub')}</p></div><span className="count-badge">{t('orderCount', { n: orders.length })}</span></div>
      <div className="filter-tabs" role="group" aria-label={t('filterLabel')}>{FILTERS.map(([id, key]) => <button key={id} aria-pressed={filter === id} onClick={() => setFilter(id)}>{t(key)}</button>)}</div>
      {!shown.length && <div className="ws-empty"><TicketIcon /><h3>{t('emptyTitle')}</h3><p>{t('emptyText')}</p></div>}
      {shown.map(row => <article className="digital-ticket" key={row.id}><div className="ticket-top"><span className={`status-pill ${row.status}`}>{t(access.active?.ticket_id === row.id ? 'stVisiting' : row.visit_date < (offer?.today ?? '') && row.status !== 'cancelled' ? 'stPastDate' : row.status !== 'pending' && row.status !== 'cancelled' && row.web_remaining === 0 ? 'stUsedUp' : STATE_KEYS[row.status])}</span><strong>{money(row.total_vnd)}</strong></div>
        <h3>{formatVisitDate(row.visit_date, lang)}</h3>
        <p>{t('ticketLine', { q: row.quantity, m: Math.round(row.duration_seconds / 60), c: row.web_consumed, r: row.web_remaining })}</p><small>{t('orderIdLine', { x: row.id })}</small>
        {row.visit_date < (offer?.today ?? '') && <span className="status-pill cancelled">{t('stPastDate')}</span>}
        <div className="ticket-actions">{row.status === 'pending' && <><button className="primary small" disabled={busy || row.visit_date < (offer?.today ?? '')} onClick={() => setPayment(row)}>{t('showPayQr')}</button><button className="text-button danger" disabled={busy} onClick={() => void act(async () => { await portal(`/tickets/${row.id}/cancel`, 'POST'); setNotice('orderCancelled'); })}>{t('cancelOrder')}</button></>}
          {row.status === 'paid' && <details><summary>{t('gateQr')}</summary><img width={150} height={150} src={`${MG}/api/tickets/${row.id}/qr`} alt={t('gateQr')} /><p>{t('gateQrNote')}</p></details>}
        </div></article>)}
    </section></div>
    {payment && <VisitDialog title={t('payDialogTitle')} className="payment-dialog" onClose={() => setPayment(undefined)}><button className="icon-button close" aria-label={t('closePayment')} onClick={() => setPayment(undefined)}>×</button><span className="eyebrow">{t('payEyebrow')}</span><h2>{t('payHeading')}</h2><p>{t('payOrder', { id: payment.id.slice(-8), q: payment.quantity })}</p>
      <img className="payment-code" width={250} height={250} src={`${MG}/api/tickets/${payment.id}/payment-qr?origin=${encodeURIComponent(window.location.origin)}`} alt={t('payQrAlt')} /><strong className="payment-amount">{money(payment.total_vnd)}</strong><p>{t('payHelp')}</p>
      {payment.payment_path && <a className="primary" href={payment.payment_path}>{t('openPayment')}<ArrowRight size={18} /></a>}<button className="secondary" onClick={() => { setPayment(undefined); setCamera(true); }}><Camera size={18} />{t('openCamera')}</button><small>{t('notBank')}</small>
    </VisitDialog>}
    {camera && <QrCamera onCode={scan} onClose={() => setCamera(false)} />}
  </>;
}
function Metric({ icon, label, value }: { icon: React.ReactNode; label: string; value: number }) { return <div className="metric"><span className="soft-icon">{icon}</span><div><strong>{value}</strong><span>{label}</span></div></div>; }
