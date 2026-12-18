import { useEffect, useState, type FormEvent } from 'react';
import { MG, mgGet, type MuseumZone } from './mg';
import { zones } from './data';
import { useLang, ZONE_TEXT } from './i18n';
import { portal, type DaySummary, type Entry, type EntryKind, type Evidence, type Ticket, type TicketType } from './visitPortalApi';
import { portalLabels, ticketSummary } from './VisitPortal';
import AdminTicketOrders from './AdminTicketOrders';

const kinds: Record<EntryKind, string> = { history: 'Lịch sử', source: 'Nguồn tham khảo', exhibit: 'Hiện vật', zone: 'Thông tin khu vực' };
type Draft = Omit<Entry, 'id' | 'evidence'>;
const blank: Draft = { kind: 'history', zone_id: 'bridge', title: '', text: '', url: null, chunk_id: null, published: false };
type Feedback = { id: string; created_at: number | null; language: string | null; zone_id: string | null; question: string | null; answer: string | null; mode: string | null };
type Stats = { visitors: number; admissions: number; demo_total_vnd: number; tickets: Record<string, number>; published: Record<string, number> };

/** Route sâu khớp whitelist của backend (api/place_qr.py). */
const QR_PATH = /^#(bridge|flag|monument|union|museum(\/topic-[1-4](\/[a-z0-9-]+)?)?)$/;
const qrSrc = (path: string) => `${MG}/api/qr/place?path=${encodeURIComponent(path)}&origin=${encodeURIComponent(window.location.origin + window.location.pathname)}`;

/** In mã QR cho 5 khu vực và mọi hiện vật của Nhà trưng bày (khách quét → mở đúng điểm, tự mở trợ lý). */
function PlaceQrSheet() {
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState<{ path: string; name: string; group: string }[]>([]);
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);
  // Tải một lần khi mở lần đầu. Không đưa `rows` vào deps: setRows(base) sẽ làm effect chạy lại và huỷ request hiện vật.
  useEffect(() => {
    if (!open || loaded) return;
    setLoaded(true);
    const base = zones.map(z => ({ path: z.href, name: ZONE_TEXT[z.id].title.vi, group: 'Khu vực' }));
    setRows(base);
    mgGet<MuseumZone>('/api/zones/museum').then(m => setRows([...base, ...m.topics.topics.flatMap(topic =>
      topic.items.map(item => ({ path: `#museum/${topic.id}/${item.id}`, name: item.label.vi, group: `Chủ đề ${topic.no}: ${topic.short.vi}` })))]
      .filter(r => QR_PATH.test(r.path))), err => { setLoaded(false); setError(`Không tải được danh sách hiện vật (${(err as Error).message}).`); });
  }, [open, loaded]);
  const print = () => {
    document.body.classList.add('printing-qr');
    window.addEventListener('afterprint', () => document.body.classList.remove('printing-qr'), { once: true });
    window.print();
  };
  return <details className="qr-sheet" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary><h3>In mã QR điểm tham quan</h3></summary>
    {open && <>
      <p>Mỗi mã mở thẳng điểm tham quan hoặc hiện vật và tự mở khung trợ lý với gợi ý của điểm đó.</p>
      <div className="portal-actions"><button type="button" onClick={print}>In lưới mã QR</button></div>
      {error && <p className="portal-error" role="alert">{error}</p>}
      <ul className="qr-print-grid" aria-label="Mã QR điểm tham quan">
        {rows.map(row => <li key={row.path}>
          <img src={qrSrc(row.path)} alt={`Mã QR: ${row.name}`} loading="lazy" width={160} height={160} />
          <strong>{row.name}</strong><small>{row.group}</small>
          <a className="qr-download" href={qrSrc(row.path)} download={`qr-${row.path.slice(1).replace(/\//g, '-')}.png`}>Tải PNG</a>
        </li>)}
      </ul>
    </>}
  </details>;
}

export default function AdminPanel({ section = 'all' }: { section?: 'all' | 'gate' | 'content' }) {
  const lang = useLang();
  const [entries, setEntries] = useState<Entry[]>([]);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [stats, setStats] = useState<Stats>();
  const [downVotes, setDownVotes] = useState<Feedback[]>([]);
  const [draft, setDraft] = useState<Draft>(blank);
  const [editing, setEditing] = useState<string>();
  const [deleting, setDeleting] = useState<string>();
  const [qrCode, setQR] = useState('');
  const [ticket, setTicket] = useState<Ticket>();
  const [day, setDay] = useState<DaySummary>();
  const [dayDate, setDayDate] = useState('');
  const names = portalLabels.vi;
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [orderRevision, setOrderRevision] = useState(0);

  const loadDay = async (date = dayDate) => setDay(await portal<DaySummary>(`/tickets/day${date ? `?visit_date=${date}` : ''}`));
  const refreshStats = async () => {
    await Promise.all([portal<Stats>('/admin/stats').then(setStats), loadDay()]);
  };
  const refresh = async () => {
    // danh sách 👎 là phụ: lỗi thì để trống, không chặn phần vé/biên tập
    await Promise.all([
      portal<{items: Entry[]}>('/admin/entries').then(result => setEntries(result.items)),
      portal<{ items: Feedback[] }>('/admin/feedback?vote=down&limit=20').then(r => setDownVotes(r.items), () => setDownVotes([])),
      refreshStats(),
    ]);
  };
  useEffect(() => { void refresh().catch((err: Error) => setError(err.message)); }, []);
  useEffect(() => {
    if (busy) return;
    const update = () => {
      if (document.visibilityState !== 'hidden') void refreshStats().catch((err: Error) => setError(err.message));
    };
    const timer = window.setInterval(update, 15000);
    window.addEventListener('focus', update);
    return () => { window.clearInterval(timer); window.removeEventListener('focus', update); };
  }, [dayDate, busy]);
  useEffect(() => {
    const ctrl = new AbortController();
    if (!['history', 'exhibit'].includes(draft.kind)) return;
    setEvidence([]);
    portal<{items: Evidence[]}>(`/admin/evidence?zone_id=${encodeURIComponent(draft.zone_id)}`, 'GET', undefined, ctrl.signal)
      .then(result => setEvidence(result.items), err => { if (!ctrl.signal.aborted) setError(err.message); });
    return () => ctrl.abort();
  }, [draft.kind, draft.zone_id]);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setNotice('');
    setError('');
    try { await action(); } catch (err) { setError((err as Error).message); } finally { setBusy(false); }
  };
  const reset = () => { setEditing(undefined); setDraft(blank); };
  const save = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void run(async () => {
      await portal(editing ? `/admin/entries/${editing}` : '/admin/entries', editing ? 'PUT' : 'POST', draft);
      reset();
      await refresh();
      setNotice('Đã lưu.');
    });
  };
  const check = (consume: boolean) => void run(async () => {
    setTicket(undefined);
    const result = await portal<Ticket>('/tickets/check', 'POST', { code: qrCode.trim(), consume });
    setTicket(result);
    setNotice(consume ? 'Đã ghi nhận lượt vào cửa.' : 'Vé hợp lệ.');
    if (consume) { setOrderRevision(n => n + 1); await refreshStats(); }
  });

  return <section className="portal-admin">
    {error && <p className="portal-error" role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {section === 'all' && stats && <div className="portal-stat">
      <span><strong>{stats.visitors}</strong> tài khoản khách</span>
      <span><strong>{stats.admissions}</strong> lượt vào cửa</span>
      <span><strong>{stats.demo_total_vnd.toLocaleString('vi-VN')} ₫</strong> tổng demo</span>
      <span><strong>{Object.values(stats.tickets).reduce((a,b) => a + b, 0)}</strong> đơn vé</span>
      <span><strong>{Object.values(stats.published).reduce((a,b) => a + b, 0)}</strong> mục đã xuất bản</span>
    </div>}
    {section === 'all' && <AdminTicketOrders revision={orderRevision} />}
    {section !== 'content' && <>
    <h3>Kiểm tra vé QR</h3>
    <p>Dán nội dung mã QR hoặc tải ảnh QR do khách cung cấp. Mã đơn trong danh sách đơn vé không dùng để xác nhận vào cửa.</p>
    <form className="portal-form" onSubmit={e => { e.preventDefault(); check(false); }}>
      <label>Mã vé<input value={qrCode} onChange={e => { setQR(e.target.value); setTicket(undefined); }} maxLength={128} required /></label>
      <label>Ảnh QR từ máy ảnh hoặc tệp<input type="file" accept="image/png,image/jpeg,image/webp" capture="environment" onChange={e => {
        const file = e.currentTarget.files?.[0];
        e.currentTarget.value = '';
        if (file) void run(async () => {
          setTicket(undefined);
          setQR('');
          const result = await portal<{ code: string; ticket: Ticket }>('/tickets/scan', 'POST', file);
          setQR(result.code);
          setTicket(result.ticket);
        });
      }} disabled={busy} /></label>
      <div className="portal-actions"><button disabled={busy}>Kiểm tra</button>
        <button type="button" disabled={busy || ticket?.status !== 'paid'} onClick={() => check(true)}>Ghi nhận vào cửa</button></div>
      {ticket && <p>{ticket.visit_date} · {ticket.quantity} khách ({ticketSummary(ticket, names)}) · {ticket.status === 'used' ? 'Đã vào cửa' : 'Hợp lệ'}</p>}
    </form>
    <h3>Vào cửa theo ngày</h3>
    <section className="portal-day" aria-label="Vào cửa theo ngày">
      <form className="portal-form portal-inline" onSubmit={e => { e.preventDefault(); void run(() => loadDay()); }}>
        <label>Ngày tham quan<input type="date" value={dayDate || day?.visit_date || ''} onChange={e => setDayDate(e.target.value)} /></label>
        <button disabled={busy}>Xem</button>
      </form>
      {day && <>
        <p><strong>{day.admitted}/{day.guests}</strong> khách đã vào cửa · {day.orders} đơn đã thanh toán ngày {day.visit_date}</p>
        <table>
          <thead><tr><th>Loại vé</th><th>Đã đặt</th><th>Đã vào</th></tr></thead>
          <tbody>{(Object.keys(day.by_type) as TicketType[]).map(kind => <tr key={kind}>
            <td>{names[kind]}</td><td>{day.by_type[kind].booked}</td><td>{day.by_type[kind].admitted}</td></tr>)}</tbody>
        </table>
        {day.items.slice(0, 20).map(row => <article className="portal-card" key={row.id}>
          <span>Đơn …{row.id.slice(-6)} · {ticketSummary(row, names)} · {row.status === 'used'
            ? `Đã vào ${new Date((row.used_at ?? 0) * 1000).toLocaleTimeString('vi-VN')}` : 'Chưa vào'}</span>
        </article>)}
      </>}
    </section>
    </>}
    {section !== 'gate' && <>
    <h3>Câu trả lời bị đánh giá không hữu ích gần đây</h3>
    <section className="portal-feedback" aria-label="Câu trả lời bị đánh giá chưa tốt">
      {!downVotes.length && <p>Chưa có câu trả lời nào bị đánh giá không hữu ích.</p>}
      {downVotes.map(row => <article className="portal-card" key={row.id}>
        <strong>{row.question || '(không có câu hỏi)'}</strong>
        <span>{[row.created_at ? new Date(row.created_at * 1000).toLocaleString('vi-VN') : null, row.zone_id ? (ZONE_TEXT[row.zone_id as keyof typeof ZONE_TEXT]?.title.vi ?? row.zone_id) : 'Trang chủ',
          row.language?.toUpperCase(), row.mode].filter(Boolean).join(' · ')}</span>
        <p className="portal-feedback-answer">{(row.answer ?? '').slice(0, 280)}{(row.answer ?? '').length > 280 ? '…' : ''}</p>
      </article>)}
    </section>
    <PlaceQrSheet />
    <h3>{editing ? 'Sửa mục biên tập' : 'Thêm mục biên tập'}</h3>
    <form className="portal-form" onSubmit={save}>
      <div className="portal-inline">
        <label>Loại nội dung<select value={draft.kind} onChange={event => setDraft({ ...draft, kind: event.target.value as EntryKind, text: '', url: null, chunk_id: null })}>
          {Object.entries(kinds).map(([key, title]) => <option key={key} value={key}>{title}</option>)}</select></label>
        <label>Khu vực<select value={draft.zone_id} onChange={event => setDraft({ ...draft, zone_id: event.target.value, chunk_id: null })}>
          {zones.map(zone => <option key={zone.id} value={zone.id}>{ZONE_TEXT[zone.id].title[lang]}</option>)}</select></label>
      </div>
      <label>Tiêu đề<input value={draft.title} onChange={e => setDraft({ ...draft, title: e.target.value })} required maxLength={160} /></label>
      {(draft.kind === 'history' || draft.kind === 'exhibit') && <>
        <label>Đoạn tư liệu đã xác minh<select value={draft.chunk_id ?? ''} onChange={e => setDraft({ ...draft, chunk_id: e.target.value || null })}>
          <option value="">Chọn đoạn tư liệu</option>
          {evidence.map(row => <option key={row.chunk_id} value={row.chunk_id}>{row.title} · {row.source_title}</option>)}</select></label>
        {evidence.find(row => row.chunk_id === draft.chunk_id)?.content && <blockquote>{evidence.find(row => row.chunk_id === draft.chunk_id)?.content}</blockquote>}
      </>}
      {draft.kind === 'source' && <label>URL tham khảo<input type="url" value={draft.url ?? ''} onChange={e => setDraft({ ...draft, url: e.target.value || null })} /></label>}
      {draft.kind === 'zone' && <label>Thông tin tham quan<textarea value={draft.text} onChange={e => setDraft({ ...draft, text: e.target.value })} maxLength={2000} /></label>}
      <label className="portal-checkbox"><input type="checkbox" checked={draft.published} onChange={e => setDraft({ ...draft, published: e.target.checked })} /> Xuất bản</label>
      <div className="portal-actions"><button disabled={busy}>Lưu</button>{editing && <button type="button" onClick={reset}>Hủy sửa</button>}</div>
    </form>
    <h3>Các mục biên tập</h3>
    {entries.map(({ id, ...row }) => <article className="portal-card" key={id}>
      <strong>{row.title}</strong><span>{kinds[row.kind]} · {row.published ? 'Đã xuất bản' : 'Bản nháp'}</span>
      <div className="portal-actions"><button type="button" onClick={() => { setDraft(row); setEditing(id); }}>Sửa</button>
        {deleting === id ? <>
          <button type="button" disabled={busy} onClick={() => void run(async () => {
            await portal(`/admin/entries/${id}`, 'DELETE'); setDeleting(undefined);
            if (editing === id) reset();
            await refresh();
          })}>Xác nhận xóa</button><button type="button" onClick={() => setDeleting(undefined)}>Giữ lại</button>
        </> : <button type="button" onClick={() => setDeleting(id)}>Xóa</button>}
      </div>
    </article>)}
    </>}
  </section>;
}
