import { useEffect, useState, type FormEvent } from 'react';
import { MG, mgGet, type MuseumZone } from './mg';
import { zones } from './data';
import { useLang, ZONE_TEXT, type Lang } from './i18n';
import { LOCALE } from './portalI18n';
import { portal, type DaySummary, type Entry, type EntryKind, type Evidence, type Ticket, type TicketType } from './visitPortalApi';
import { portalLabels, ticketSummary } from './VisitPortal';
import AdminTicketOrders from './AdminTicketOrders';

const PANEL_TEXT = {
  vi: {
    kinds: { history: 'Lịch sử', source: 'Nguồn tham khảo', exhibit: 'Hiện vật', zone: 'Thông tin khu vực' } as Record<EntryKind, string>,
    qrGroupZone: 'Khu vực',
    qrLoadErr: (msg: string) => `Không tải được danh sách hiện vật (${msg}).`,
    qrSheetTitle: 'In mã QR điểm tham quan',
    qrSheetDesc: 'Mỗi mã mở thẳng điểm tham quan hoặc hiện vật và tự mở khung trợ lý với gợi ý của điểm đó.',
    qrPrintBtn: 'In lưới mã QR',
    qrGridAria: 'Mã QR điểm tham quan',
    qrAlt: (name: string) => `Mã QR: ${name}`,
    qrDownload: 'Tải PNG',
    saved: 'Đã lưu.',
    admittedNotice: 'Đã ghi nhận lượt vào cửa.',
    validNotice: 'Vé hợp lệ.',
    statVisitors: 'tài khoản khách',
    statAdmissions: 'lượt vào cửa',
    statDemoTotal: 'tổng demo',
    statOrders: 'đơn vé',
    statPublished: 'mục đã xuất bản',
    qrCheckTitle: 'Kiểm tra vé QR',
    qrCheckDesc: 'Dán nội dung mã QR hoặc tải ảnh QR do khách cung cấp. Mã đơn trong danh sách đơn vé không dùng để xác nhận vào cửa.',
    ticketCodeLabel: 'Mã vé',
    qrImageLabel: 'Ảnh QR từ máy ảnh hoặc tệp',
    checkBtn: 'Kiểm tra',
    admitBtn: 'Ghi nhận vào cửa',
    guestsUnit: 'khách',
    statusUsed: 'Đã vào cửa',
    statusValid: 'Hợp lệ',
    dailyTitle: 'Vào cửa theo ngày',
    visitDateLabel: 'Ngày tham quan',
    viewBtn: 'Xem',
    dailySummaryRest: (orders: number, date: string) =>
      `khách đã vào cửa · ${orders} đơn đã thanh toán ngày ${date}`,
    colType: 'Loại vé',
    colBooked: 'Đã đặt',
    colAdmitted: 'Đã vào',
    orderShort: 'Đơn …',
    enteredAt: (time: string) => `Đã vào ${time}`,
    notEntered: 'Chưa vào',
    feedbackTitle: 'Câu trả lời bị đánh giá không hữu ích gần đây',
    feedbackAria: 'Câu trả lời bị đánh giá chưa tốt',
    noFeedback: 'Chưa có câu trả lời nào bị đánh giá không hữu ích.',
    noQuestion: '(không có câu hỏi)',
    homeLabel: 'Trang chủ',
    editEntryTitle: 'Sửa mục biên tập',
    addEntryTitle: 'Thêm mục biên tập',
    contentTypeLabel: 'Loại nội dung',
    zoneLabel: 'Khu vực',
    titleLabel: 'Tiêu đề',
    evidenceLabel: 'Đoạn tư liệu đã xác minh',
    evidencePlaceholder: 'Chọn đoạn tư liệu',
    sourceUrlLabel: 'URL tham khảo',
    zoneInfoLabel: 'Thông tin tham quan',
    publishLabel: 'Xuất bản',
    saveBtn: 'Lưu',
    cancelEditBtn: 'Hủy sửa',
    entriesTitle: 'Các mục biên tập',
    publishedTag: 'Đã xuất bản',
    draftTag: 'Bản nháp',
    editBtn: 'Sửa',
    confirmDeleteBtn: 'Xác nhận xóa',
    keepBtn: 'Giữ lại',
    deleteBtn: 'Xóa',
  },
  en: {
    kinds: { history: 'History', source: 'Reference source', exhibit: 'Exhibit', zone: 'Zone info' } as Record<EntryKind, string>,
    qrGroupZone: 'Zone',
    qrLoadErr: (msg: string) => `Could not load exhibits list (${msg}).`,
    qrSheetTitle: 'Print location QR codes',
    qrSheetDesc: 'Each QR code opens the exact zone or exhibit and launches the AI assistant with tailored prompts.',
    qrPrintBtn: 'Print QR grid',
    qrGridAria: 'Location QR codes',
    qrAlt: (name: string) => `QR code: ${name}`,
    qrDownload: 'Download PNG',
    saved: 'Saved.',
    admittedNotice: 'Gate check-in recorded.',
    validNotice: 'Ticket is valid.',
    statVisitors: 'visitor accounts',
    statAdmissions: 'gate check-ins',
    statDemoTotal: 'demo total',
    statOrders: 'ticket orders',
    statPublished: 'published entries',
    qrCheckTitle: 'Check QR ticket',
    qrCheckDesc: 'Paste QR content or upload a visitor QR image. Order IDs from the ledger cannot be used for gate check-in.',
    ticketCodeLabel: 'Ticket code',
    qrImageLabel: 'QR image from camera or file',
    checkBtn: 'Check',
    admitBtn: 'Record check-in',
    guestsUnit: 'guests',
    statusUsed: 'Checked in',
    statusValid: 'Valid',
    dailyTitle: 'Daily gate check-ins',
    visitDateLabel: 'Visit date',
    viewBtn: 'View',
    dailySummaryRest: (orders: number, date: string) =>
      `guests checked in · ${orders} paid orders on ${date}`,
    colType: 'Ticket type',
    colBooked: 'Booked',
    colAdmitted: 'Checked in',
    orderShort: 'Order …',
    enteredAt: (time: string) => `Checked in ${time}`,
    notEntered: 'Not checked in',
    feedbackTitle: 'Recent unhelpful chat responses',
    feedbackAria: 'Unhelpful chat responses',
    noFeedback: 'No unhelpful responses reported yet.',
    noQuestion: '(no question)',
    homeLabel: 'Home',
    editEntryTitle: 'Edit editorial entry',
    addEntryTitle: 'Add editorial entry',
    contentTypeLabel: 'Content type',
    zoneLabel: 'Zone',
    titleLabel: 'Title',
    evidenceLabel: 'Verified source passage',
    evidencePlaceholder: 'Select a verified passage',
    sourceUrlLabel: 'Reference URL',
    zoneInfoLabel: 'Visitor information',
    publishLabel: 'Published',
    saveBtn: 'Save',
    cancelEditBtn: 'Cancel edit',
    entriesTitle: 'Editorial entries',
    publishedTag: 'Published',
    draftTag: 'Draft',
    editBtn: 'Edit',
    confirmDeleteBtn: 'Confirm delete',
    keepBtn: 'Keep',
    deleteBtn: 'Delete',
  },
  zh: {
    kinds: { history: '历史', source: '参考来源', exhibit: '展品', zone: '展区信息' } as Record<EntryKind, string>,
    qrGroupZone: '展区',
    qrLoadErr: (msg: string) => `无法加载展品列表（${msg}）。`,
    qrSheetTitle: '打印景点二维码',
    qrSheetDesc: '每个二维码均直达对应展区或展品，并自动打开带推荐问题的智能助手。',
    qrPrintBtn: '打印二维码网格',
    qrGridAria: '景点二维码',
    qrAlt: (name: string) => `二维码：${name}`,
    qrDownload: '下载 PNG',
    saved: '已保存。',
    admittedNotice: '已登记入场。',
    validNotice: '门票有效。',
    statVisitors: '访客账号',
    statAdmissions: '入场人次',
    statDemoTotal: '模拟总额',
    statOrders: '门票订单',
    statPublished: '已发布条目',
    qrCheckTitle: '核验门票二维码',
    qrCheckDesc: '粘贴二维码内容或上传访客二维码图片。订单列表中的订单号不可用于入口核验。',
    ticketCodeLabel: '门票代码',
    qrImageLabel: '相机或文件中的二维码图片',
    checkBtn: '核验',
    admitBtn: '确认入场',
    guestsUnit: '位访客',
    statusUsed: '已入场',
    statusValid: '有效',
    dailyTitle: '每日入场统计',
    visitDateLabel: '参观日期',
    viewBtn: '查看',
    dailySummaryRest: (orders: number, date: string) =>
      `位访客已入场 · ${date} 共 ${orders} 笔已支付订单`,
    colType: '票种',
    colBooked: '已预订',
    colAdmitted: '已入场',
    orderShort: '订单 …',
    enteredAt: (time: string) => `入场时间 ${time}`,
    notEntered: '未入场',
    feedbackTitle: '近期被标记为无帮助的回复',
    feedbackAria: '负面反馈回复',
    noFeedback: '暂无被标记为无帮助的回复。',
    noQuestion: '（无问题）',
    homeLabel: '首页',
    editEntryTitle: '编辑内容条目',
    addEntryTitle: '新增内容条目',
    contentTypeLabel: '内容类型',
    zoneLabel: '展区',
    titleLabel: '标题',
    evidenceLabel: '已核验文献片段',
    evidencePlaceholder: '选择文献片段',
    sourceUrlLabel: '参考链接',
    zoneInfoLabel: '参观信息',
    publishLabel: '发布',
    saveBtn: '保存',
    cancelEditBtn: '取消编辑',
    entriesTitle: '已编辑条目',
    publishedTag: '已发布',
    draftTag: '草稿',
    editBtn: '编辑',
    confirmDeleteBtn: '确认删除',
    keepBtn: '保留',
    deleteBtn: '删除',
  },
} as const;

type Draft = Omit<Entry, 'id' | 'evidence'>;
const blank: Draft = { kind: 'history', zone_id: 'bridge', title: '', text: '', url: null, chunk_id: null, published: false };
type Feedback = { id: string; created_at: number | null; language: string | null; zone_id: string | null; question: string | null; answer: string | null; mode: string | null };
type Stats = { visitors: number; admissions: number; demo_total_vnd: number; tickets: Record<string, number>; published: Record<string, number> };

/** Route sâu khớp whitelist của backend (api/place_qr.py). */
const QR_PATH = /^#(bridge|flag|monument|union|donbienphong|museum(\/topic-[1-4](\/[a-z0-9-]+)?)?)$/;
const qrSrc = (path: string) => `${MG}/api/qr/place?path=${encodeURIComponent(path)}&origin=${encodeURIComponent(window.location.origin + '/')}`;

/** In mã QR cho 6 khu vực và mọi hiện vật của Nhà trưng bày (khách quét → mở đúng điểm, tự mở trợ lý). */
function PlaceQrSheet({ lang }: { lang: Lang }) {
  const t = PANEL_TEXT[lang];
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState<{ path: string; name: string; group: string }[]>([]);
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    if (!open || loaded) return;
    setLoaded(true);
    const base = zones.map(z => ({ path: z.href, name: ZONE_TEXT[z.id].title[lang], group: t.qrGroupZone }));
    setRows(base);
    mgGet<MuseumZone>('/api/zones/museum').then(m => setRows([...base, ...m.topics.topics.flatMap(topic =>
      topic.items.map(item => ({ path: `#museum/${topic.id}/${item.id}`, name: item.label[lang] || item.label.vi, group: topic.title[lang] || topic.title.vi })))]
      .filter(r => QR_PATH.test(r.path))), err => { setLoaded(false); setError(t.qrLoadErr((err as Error).message)); });
  }, [open, loaded, lang]);
  const print = () => {
    document.body.classList.add('printing-qr');
    window.addEventListener('afterprint', () => document.body.classList.remove('printing-qr'), { once: true });
    window.print();
  };
  return <details className="qr-sheet" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary><h3>{t.qrSheetTitle}</h3></summary>
    {open && <>
      <p>{t.qrSheetDesc}</p>
      <div className="portal-actions"><button type="button" onClick={print}>{t.qrPrintBtn}</button></div>
      {error && <p className="portal-error" role="alert">{error}</p>}
      <ul className="qr-print-grid" aria-label={t.qrGridAria}>
        {rows.map(row => <li key={row.path}>
          <img src={qrSrc(row.path)} alt={t.qrAlt(row.name)} loading="lazy" width={160} height={160} />
          <strong>{row.name}</strong><small>{row.group}</small>
          <a className="qr-download" href={qrSrc(row.path)} download={`qr-${row.path.slice(1).replace(/\//g, '-')}.png`}>{t.qrDownload}</a>
        </li>)}
      </ul>
    </>}
  </details>;
}

export default function AdminPanel({ section = 'all' }: { section?: 'all' | 'gate' | 'content' }) {
  const lang = useLang();
  const t = PANEL_TEXT[lang];
  const kinds = t.kinds;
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
  const names = portalLabels[lang];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [orderRevision, setOrderRevision] = useState(0);

  const loadDay = async (date = dayDate) => setDay(await portal<DaySummary>(`/tickets/day${date ? `?visit_date=${date}` : ''}`));
  const refreshStats = async () => {
    await Promise.all([portal<Stats>('/admin/stats').then(setStats), loadDay()]);
  };
  const refresh = async () => {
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
      setNotice(t.saved);
    });
  };
  const check = (consume: boolean) => void run(async () => {
    setTicket(undefined);
    const result = await portal<Ticket>('/tickets/check', 'POST', { code: qrCode.trim(), consume });
    setTicket(result);
    setNotice(consume ? t.admittedNotice : t.validNotice);
    if (consume) { setOrderRevision(n => n + 1); await refreshStats(); }
  });

  return <section className="portal-admin">
    {error && <p className="portal-error" role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {section === 'all' && stats && <div className="portal-stat">
      <span><strong>{stats.visitors}</strong> {t.statVisitors}</span>
      <span><strong>{stats.admissions}</strong> {t.statAdmissions}</span>
      <span><strong>{stats.demo_total_vnd.toLocaleString(LOCALE[lang])} ₫</strong> {t.statDemoTotal}</span>
      <span><strong>{Object.values(stats.tickets).reduce((a,b) => a + b, 0)}</strong> {t.statOrders}</span>
      <span><strong>{Object.values(stats.published).reduce((a,b) => a + b, 0)}</strong> {t.statPublished}</span>
    </div>}
    {section === 'all' && <AdminTicketOrders revision={orderRevision} />}
    {section !== 'content' && <>
    <h3>{t.qrCheckTitle}</h3>
    <p>{t.qrCheckDesc}</p>
    <form className="portal-form" onSubmit={e => { e.preventDefault(); check(false); }}>
      <label>{t.ticketCodeLabel}<input value={qrCode} onChange={e => { setQR(e.target.value); setTicket(undefined); }} maxLength={128} required /></label>
      <label>{t.qrImageLabel}<input type="file" accept="image/png,image/jpeg,image/webp" capture="environment" onChange={e => {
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
      <div className="portal-actions"><button disabled={busy}>{t.checkBtn}</button>
        <button type="button" disabled={busy || ticket?.status !== 'paid'} onClick={() => check(true)}>{t.admitBtn}</button></div>
      {ticket && <p>{ticket.visit_date} · {ticket.quantity} {t.guestsUnit} ({ticketSummary(ticket, names)}) · {ticket.status === 'used' ? t.statusUsed : t.statusValid}</p>}
    </form>
    <h3>{t.dailyTitle}</h3>
    <section className="portal-day" aria-label={t.dailyTitle}>
      <form className="portal-form portal-inline" onSubmit={e => { e.preventDefault(); void run(() => loadDay()); }}>
        <label>{t.visitDateLabel}<input type="date" value={dayDate || day?.visit_date || ''} onChange={e => setDayDate(e.target.value)} /></label>
        <button disabled={busy}>{t.viewBtn}</button>
      </form>
      {day && <>
        <p><strong>{day.admitted}/{day.guests}</strong> {t.dailySummaryRest(day.orders, day.visit_date)}</p>
        <table>
          <thead><tr><th>{t.colType}</th><th>{t.colBooked}</th><th>{t.colAdmitted}</th></tr></thead>
          <tbody>{(Object.keys(day.by_type) as TicketType[]).map(kind => <tr key={kind}>
            <td>{names[kind]}</td><td>{day.by_type[kind].booked}</td><td>{day.by_type[kind].admitted}</td></tr>)}</tbody>
        </table>
        {day.items.slice(0, 20).map(row => <article className="portal-card" key={row.id}>
          <span>{t.orderShort}{row.id.slice(-6)} · {ticketSummary(row, names)} · {row.status === 'used'
            ? t.enteredAt(new Date((row.used_at ?? 0) * 1000).toLocaleTimeString(LOCALE[lang])) : t.notEntered}</span>
        </article>)}
      </>}
    </section>
    </>}
    {section !== 'gate' && <>
    <h3>{t.feedbackTitle}</h3>
    <section className="portal-feedback" aria-label={t.feedbackAria}>
      {!downVotes.length && <p>{t.noFeedback}</p>}
      {downVotes.map(row => <article className="portal-card" key={row.id}>
        <strong>{row.question || t.noQuestion}</strong>
        <span>{[row.created_at ? new Date(row.created_at * 1000).toLocaleString(LOCALE[lang]) : null, row.zone_id ? (ZONE_TEXT[row.zone_id as keyof typeof ZONE_TEXT]?.title[lang] ?? row.zone_id) : t.homeLabel,
          row.language?.toUpperCase(), row.mode].filter(Boolean).join(' · ')}</span>
        <p className="portal-feedback-answer">{(row.answer ?? '').slice(0, 280)}{(row.answer ?? '').length > 280 ? '…' : ''}</p>
      </article>)}
    </section>
    <PlaceQrSheet lang={lang} />
    <h3>{editing ? t.editEntryTitle : t.addEntryTitle}</h3>
    <form className="portal-form" onSubmit={save}>
      <div className="portal-inline">
        <label>{t.contentTypeLabel}<select value={draft.kind} onChange={event => setDraft({ ...draft, kind: event.target.value as EntryKind, text: '', url: null, chunk_id: null })}>
          {Object.entries(kinds).map(([key, title]) => <option key={key} value={key}>{title}</option>)}</select></label>
        <label>{t.zoneLabel}<select value={draft.zone_id} onChange={event => setDraft({ ...draft, zone_id: event.target.value, chunk_id: null })}>
          {zones.map(zone => <option key={zone.id} value={zone.id}>{ZONE_TEXT[zone.id].title[lang]}</option>)}</select></label>
      </div>
      <label>{t.titleLabel}<input value={draft.title} onChange={e => setDraft({ ...draft, title: e.target.value })} required maxLength={160} /></label>
      {(draft.kind === 'history' || draft.kind === 'exhibit') && <>
        <label>{t.evidenceLabel}<select value={draft.chunk_id ?? ''} onChange={e => setDraft({ ...draft, chunk_id: e.target.value || null })}>
          <option value="">{t.evidencePlaceholder}</option>
          {evidence.map(row => <option key={row.chunk_id} value={row.chunk_id}>{row.title} · {row.source_title}</option>)}</select></label>
        {evidence.find(row => row.chunk_id === draft.chunk_id)?.content && <blockquote>{evidence.find(row => row.chunk_id === draft.chunk_id)?.content}</blockquote>}
      </>}
      {draft.kind === 'source' && <label>{t.sourceUrlLabel}<input type="url" value={draft.url ?? ''} onChange={e => setDraft({ ...draft, url: e.target.value || null })} /></label>}
      {draft.kind === 'zone' && <label>{t.zoneInfoLabel}<textarea value={draft.text} onChange={e => setDraft({ ...draft, text: e.target.value })} maxLength={2000} /></label>}
      <label className="portal-checkbox"><input type="checkbox" checked={draft.published} onChange={e => setDraft({ ...draft, published: e.target.checked })} /> {t.publishLabel}</label>
      <div className="portal-actions"><button disabled={busy}>{t.saveBtn}</button>{editing && <button type="button" onClick={reset}>{t.cancelEditBtn}</button>}</div>
    </form>
    <h3>{t.entriesTitle}</h3>
    {entries.map(({ id, ...row }) => <article className="portal-card" key={id}>
      <strong>{row.title}</strong><span>{kinds[row.kind]} · {row.published ? t.publishedTag : t.draftTag}</span>
      <div className="portal-actions"><button type="button" onClick={() => { setDraft(row); setEditing(id); }}>{t.editBtn}</button>
        {deleting === id ? <>
          <button type="button" disabled={busy} onClick={() => void run(async () => {
            await portal(`/admin/entries/${id}`, 'DELETE'); setDeleting(undefined);
            if (editing === id) reset();
            await refresh();
          })}>{t.confirmDeleteBtn}</button><button type="button" onClick={() => setDeleting(undefined)}>{t.keepBtn}</button>
        </> : <button type="button" onClick={() => setDeleting(id)}>{t.deleteBtn}</button>}
      </div>
    </article>)}
    </>}
  </section>;
}
