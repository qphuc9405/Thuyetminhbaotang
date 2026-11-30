import { useEffect, useState, type FormEvent } from 'react';
import { portal, type OrderPage } from './visitPortalApi';
import { portalLabels, ticketSummary } from './VisitPortal';

const states = { pending: 'Chờ thanh toán', paid: 'Đã thanh toán demo', used: 'Đã vào cửa', cancelled: 'Đã hủy' };

export default function AdminTicketOrders({ revision }: { revision: number }) {
  const [draft, setDraft] = useState({ q: '', date: '', status: '' });
  const [filter, setFilter] = useState(draft);
  const [page, setPage] = useState(1);
  const [reload, setReload] = useState(0);
  const [data, setData] = useState<OrderPage>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    const refresh = () => { if (document.visibilityState !== 'hidden') setReload(n => n + 1); };
    const timer = window.setInterval(refresh, 15000);
    window.addEventListener('focus', refresh);
    window.addEventListener('museum-data-changed', refresh);
    return () => { window.clearInterval(timer); window.removeEventListener('focus', refresh); window.removeEventListener('museum-data-changed', refresh); };
  }, []);
  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true); setError(''); setData(undefined);
    const params = new URLSearchParams({ page: String(page), page_size: '25' });
    if (filter.q.trim()) params.set('q', filter.q.trim());
    if (filter.date) params.set('visit_date', filter.date);
    if (filter.status) params.set('status', filter.status);
    portal<OrderPage>(`/tickets/orders?${params}`, 'GET', undefined, ctrl.signal)
      .then(result => { if (!ctrl.signal.aborted) setData(result); }, err => { if (!ctrl.signal.aborted) setError((err as Error).message); })
      .finally(() => { if (!ctrl.signal.aborted) setLoading(false); });
    return () => ctrl.abort();
  }, [filter, page, reload, revision]);
  const search = (event: FormEvent) => { event.preventDefault(); setPage(1); setFilter({ ...draft }); };
  return <section className="portal-orders" aria-label="Quản lý đơn vé">
    <h3>Đơn vé</h3>
    <p>Mỗi đơn vị vé cấp một lượt dùng web. QR soát tại cửa được quản lý riêng với thời gian tham quan.</p>
    <form className="portal-form portal-inline" onSubmit={search}>
      <label>Tìm mã đơn hoặc email<input value={draft.q} maxLength={254} onChange={e => setDraft({ ...draft, q: e.target.value })} /></label>
      <label>Ngày của đơn vé<input type="date" value={draft.date} onChange={e => setDraft({ ...draft, date: e.target.value })} /></label>
      <label>Trạng thái đơn<select value={draft.status} onChange={e => setDraft({ ...draft, status: e.target.value })}>
        <option value="">Tất cả</option>{Object.entries(states).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
      </select></label>
      <button disabled={loading}>Lọc đơn</button>
      <button type="button" disabled={loading} onClick={() => setReload(n => n + 1)}>Làm mới đơn vé</button>
    </form>
    {loading && <p role="status">Đang tải đơn vé…</p>}
    {error && <p role="alert" className="portal-error">{error}</p>}
    {data && <>
      <p>{data.total} đơn phù hợp · Trang {page}/{Math.max(1, Math.ceil(data.total / data.page_size))}</p>
      {!data.items.length ? <p>Không có đơn vé phù hợp.</p> : <div className="portal-table-scroll"><table>
        <thead><tr><th>Mã đơn / khách</th><th>Ngày / loại vé</th><th>Tổng demo</th><th>Trạng thái</th><th>Lượt web</th><th>Thao tác</th></tr></thead>
        <tbody>{data.items.map(order => <tr key={order.id}>
          <td><code>{order.id}</code><br />{order.email}</td>
          <td>{order.visit_date}<br />{ticketSummary(order, portalLabels.vi)}</td>
          <td>{order.total_vnd.toLocaleString('vi-VN')} ₫</td>
          <td>{states[order.status]}{order.used_at && <><br />{new Date(order.used_at * 1000).toLocaleString('vi-VN')}</>}</td>
          <td>{order.web_consumed ?? 0} đã dùng<br />{order.web_remaining ?? 0} còn lại</td>
          <td>{order.status === 'pending' && <button type="button" className="text-button danger" disabled={loading} onClick={() => {
            setLoading(true); void portal(`/admin/orders/${order.id}/cancel`, 'POST').then(() => setReload(n => n + 1), err => { setError((err as Error).message); setLoading(false); });
          }}>Hủy đơn chờ</button>}</td>
        </tr>)}</tbody>
      </table></div>}
      <div className="portal-actions">
        <button type="button" disabled={loading || page <= 1} onClick={() => setPage(n => n - 1)}>Trang trước</button>
        <button type="button" disabled={loading || page * data.page_size >= data.total} onClick={() => setPage(n => n + 1)}>Trang sau</button>
      </div>
    </>}
  </section>;
}
