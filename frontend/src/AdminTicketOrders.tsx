import { useEffect, useState, type FormEvent } from 'react';
import { portal, type OrderPage } from './visitPortalApi';
import { portalLabels, ticketSummary } from './VisitPortal';
import { useLang } from './i18n';
import { tAdmin, type AdminKey } from './adminI18n';
import { formatDateTime, formatMoney, formatVisitDate, problemOf, problemText, type Problem } from './accountI18n';

const states: Record<string, AdminKey> = { pending: 'osPending', paid: 'osPaid', used: 'osUsed', cancelled: 'osCancelled' };

export default function AdminTicketOrders({ revision }: { revision: number }) {
  const lang = useLang();
  const t = (key: AdminKey, vars?: Record<string, string | number>) => tAdmin(lang, key, vars);
  const [draft, setDraft] = useState({ q: '', date: '', status: '' });
  const [filter, setFilter] = useState(draft);
  const [page, setPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [data, setData] = useState<OrderPage>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Problem>();
  useEffect(() => {
    const refresh = () => { if (document.visibilityState !== 'hidden') setReload(n => n + 1); };
    const timer = window.setInterval(refresh, 15000);
    window.addEventListener('focus', refresh);
    window.addEventListener('museum-data-changed', refresh);
    return () => { window.clearInterval(timer); window.removeEventListener('focus', refresh); window.removeEventListener('museum-data-changed', refresh); };
  }, []);
  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true); setError(undefined); setData(undefined);
    const params = new URLSearchParams({ page: String(page), page_size: '25' });
    if (filter.q.trim()) params.set('q', filter.q.trim());
    if (filter.date) params.set('visit_date', filter.date);
    if (filter.status) params.set('status', filter.status);
    portal<OrderPage>(`/tickets/orders?${params}`, 'GET', undefined, ctrl.signal)
      .then(result => { if (!ctrl.signal.aborted) setData(result); }, err => { if (!ctrl.signal.aborted) setError(problemOf(err)); })
      .finally(() => { if (!ctrl.signal.aborted) setLoading(false); });
    return () => ctrl.abort();
  }, [filter, page, reload, revision]);
  const search = (event: FormEvent) => { event.preventDefault(); setPage(1); setFilter({ ...draft }); };
  return <section className="portal-orders" aria-label={t('ordersAria')}>
    <h3>{t('ordersTitle')}</h3>
    <p>{t('ordersNote')}</p>
    <form className="portal-form portal-inline" onSubmit={search}>
      <label>{t('ordersSearch')}<input value={draft.q} maxLength={254} onChange={e => setDraft({ ...draft, q: e.target.value })} /></label>
      <label>{t('ordersDate')}<input type="date" value={draft.date} onChange={e => setDraft({ ...draft, date: e.target.value })} /></label>
      <label>{t('ordersStatus')}<select value={draft.status} onChange={e => setDraft({ ...draft, status: e.target.value })}>
        <option value="">{t('all')}</option>{Object.entries(states).map(([id, key]) => <option key={id} value={id}>{t(key)}</option>)}
      </select></label>
      <button disabled={loading}>{t('ordersFilter')}</button>
      <button type="button" disabled={loading} onClick={() => setReload(n => n + 1)}>{t('ordersRefresh')}</button>
    </form>
    {loading && <p role="status">{t('ordersLoading')}</p>}
    {error && <p role="alert" className="portal-error">{problemText(error, lang)}</p>}
    {data && <>
      <p>{t('ordersCount', { n: data.total, p: page, t: Math.max(1, Math.ceil(data.total / data.page_size)) })}</p>
      {!data.items.length ? <p>{t('ordersEmpty')}</p> : <div className="portal-table-scroll"><table>
        <thead><tr><th>{t('thOrder')}</th><th>{t('thDateTypes')}</th><th>{t('thDemoTotal')}</th><th>{t('thStatus')}</th><th>{t('thWebVisits')}</th><th>{t('thActions')}</th></tr></thead>
        <tbody>{data.items.map(order => <tr key={order.id}>
          <td><code>{order.id}</code><br />{order.email}</td>
          <td>{formatVisitDate(order.visit_date, lang, '2-digit')}<br />{ticketSummary(order, portalLabels[lang])}</td>
          <td>{formatMoney(order.total_vnd, lang)}</td>
          <td>{t(states[order.status])}{order.used_at && <><br />{formatDateTime(order.used_at, lang)}</>}</td>
          <td>{t('webUsed', { n: order.web_consumed ?? 0 })}<br />{t('webLeft', { n: order.web_remaining ?? 0 })}</td>
          <td>{order.status === 'pending' && <button type="button" className="text-button danger" disabled={loading} onClick={() => {
            setLoading(true); void portal(`/admin/orders/${order.id}/cancel`, 'POST').then(() => setReload(n => n + 1), err => { setError(problemOf(err)); setLoading(false); });
          }}>{t('cancelPending')}</button>}</td>
        </tr>)}</tbody>
      </table></div>}
      <div className="portal-actions">
        <button type="button" disabled={loading || page <= 1} onClick={() => setPage(n => n - 1)}>{t('prevPage')}</button>
        <button type="button" disabled={loading || page * data.page_size >= data.total} onClick={() => setPage(n => n + 1)}>{t('nextPage')}</button>
      </div>
    </>}
  </section>;
}
