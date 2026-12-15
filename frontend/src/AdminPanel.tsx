import { useEffect, useState, type FormEvent } from 'react';
import { MG, mgGet, type MuseumZone } from './mg';
import { zones } from './data';
import { pick, useLang, ZONE_TEXT } from './i18n';
import { portal, type DaySummary, type Entry, type EntryKind, type Evidence, type Ticket, type TicketType } from './visitPortalApi';
import { portalLabels, ticketSummary } from './VisitPortal';
import AdminTicketOrders from './AdminTicketOrders';
import { tAdmin, type AdminKey } from './adminI18n';
import { formatDateTime, formatMoney, formatTime, formatVisitDate, problemOf, problemText, type Problem } from './accountI18n';
import type { L3 } from './mg';

const kinds: Record<EntryKind, AdminKey> = { history: 'kHistory', source: 'kSource', exhibit: 'kExhibit', zone: 'kZone' };
type Draft = Omit<Entry, 'id' | 'evidence'>;
const blank: Draft = { kind: 'history', zone_id: 'bridge', title: '', text: '', url: null, chunk_id: null, published: false };
type Feedback = { id: string; created_at: number | null; language: string | null; zone_id: string | null; question: string | null; answer: string | null; mode: string | null };
type Stats = { visitors: number; admissions: number; demo_total_vnd: number; tickets: Record<string, number>; published: Record<string, number> };

/** Route sâu khớp whitelist của backend (api/place_qr.py). */
const QR_PATH = /^#(bridge|flag|monument|union|museum(\/topic-[1-4](\/[a-z0-9-]+)?)?)$/;
const qrSrc = (path: string) => `${MG}/api/qr/place?path=${encodeURIComponent(path)}&origin=${encodeURIComponent(window.location.origin + window.location.pathname)}`;

/** In mã QR cho 5 khu vực và mọi hiện vật của Nhà trưng bày (khách quét → mở đúng điểm, tự mở trợ lý). */
type QrRow = { path: string; name: L3; topic?: { no: number; short: L3 } };
function PlaceQrSheet() {
  const lang = useLang();
  const t = (key: AdminKey, vars?: Record<string, string | number>) => tAdmin(lang, key, vars);
  const label = (text: L3) => pick(text, lang) || text.vi;
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState<QrRow[]>([]);
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);
  // Tải một lần khi mở lần đầu. Không đưa `rows` vào deps: setRows(base) sẽ làm effect chạy lại và huỷ request hiện vật.
  useEffect(() => {
    if (!open || loaded) return;
    setLoaded(true);
    const base: QrRow[] = zones.map(z => ({ path: z.href, name: ZONE_TEXT[z.id].title }));
    setRows(base);
    mgGet<MuseumZone>('/api/zones/museum').then(m => setRows([...base, ...m.topics.topics.flatMap(topic =>
      topic.items.map(item => ({ path: `#museum/${topic.id}/${item.id}`, name: item.label, topic: { no: topic.no, short: topic.short } })))]
      .filter(r => QR_PATH.test(r.path))), err => { setLoaded(false); setError((err as Error).message); });
  }, [open, loaded]);
  const print = () => {
    document.body.classList.add('printing-qr');
    window.addEventListener('afterprint', () => document.body.classList.remove('printing-qr'), { once: true });
    window.print();
  };
  return <details className="qr-sheet" onToggle={e => setOpen(e.currentTarget.open)}>
    <summary><h3>{t('qrSheet')}</h3></summary>
    {open && <>
      <p>{t('qrSheetNote')}</p>
      <div className="portal-actions"><button type="button" onClick={print}>{t('qrPrint')}</button></div>
      {error && <p className="portal-error" role="alert">{t('qrLoadFail', { x: error })}</p>}
      <ul className="qr-print-grid" aria-label={t('qrGrid')}>
        {rows.map(row => <li key={row.path}>
          <img src={qrSrc(row.path)} alt={t('qrAlt', { x: label(row.name) })} loading="lazy" width={160} height={160} />
          <strong>{label(row.name)}</strong><small>{row.topic ? t('qrGroupTopic', { n: row.topic.no, x: label(row.topic.short) }) : t('qrGroupZone')}</small>
          <a className="qr-download" href={qrSrc(row.path)} download={`qr-${row.path.slice(1).replace(/\//g, '-')}.png`}>{t('qrPng')}</a>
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
  const names = portalLabels[lang];
  const t = (key: AdminKey, vars?: Record<string, string | number>) => tAdmin(lang, key, vars);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Problem>();
  const [notice, setNotice] = useState<AdminKey>();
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
  useEffect(() => { void refresh().catch((err: Error) => setError(problemOf(err))); }, []);
  useEffect(() => {
    if (busy) return;
    const update = () => {
      if (document.visibilityState !== 'hidden') void refreshStats().catch((err: Error) => setError(problemOf(err)));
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
      .then(result => setEvidence(result.items), err => { if (!ctrl.signal.aborted) setError(problemOf(err)); });
    return () => ctrl.abort();
  }, [draft.kind, draft.zone_id]);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setNotice(undefined);
    setError(undefined);
    try { await action(); } catch (err) { setError(problemOf(err)); } finally { setBusy(false); }
  };
  const reset = () => { setEditing(undefined); setDraft(blank); };
  const save = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void run(async () => {
      await portal(editing ? `/admin/entries/${editing}` : '/admin/entries', editing ? 'PUT' : 'POST', draft);
      reset();
      await refresh();
      setNotice('saved');
    });
  };
  const check = (consume: boolean) => void run(async () => {
    setTicket(undefined);
    const result = await portal<Ticket>('/tickets/check', 'POST', { code: qrCode.trim(), consume });
    setTicket(result);
    setNotice(consume ? 'admittedNotice' : 'validNotice');
    if (consume) { setOrderRevision(n => n + 1); await refreshStats(); }
  });

  return <section className="portal-admin">
    {error && <p className="portal-error" role="alert">{problemText(error, lang)}</p>}
    {notice && <p role="status">{t(notice)}</p>}
    {section === 'all' && stats && <div className="portal-stat">
      <span><strong>{stats.visitors}</strong> {t('sVisitors')}</span>
      <span><strong>{stats.admissions}</strong> {t('sAdmissions')}</span>
      <span><strong>{formatMoney(stats.demo_total_vnd, lang)}</strong> {t('sDemoTotal')}</span>
      <span><strong>{Object.values(stats.tickets).reduce((a,b) => a + b, 0)}</strong> {t('sOrders')}</span>
      <span><strong>{Object.values(stats.published).reduce((a,b) => a + b, 0)}</strong> {t('sPublished')}</span>
    </div>}
    {section === 'all' && <AdminTicketOrders revision={orderRevision} />}
    {section !== 'content' && <>
    <h3>{t('checkTitle')}</h3>
    <p>{t('checkNote')}</p>
    <form className="portal-form" onSubmit={e => { e.preventDefault(); check(false); }}>
      <label>{t('ticketCode')}<input value={qrCode} onChange={e => { setQR(e.target.value); setTicket(undefined); }} maxLength={128} required /></label>
      <label>{t('qrImage')}<input type="file" accept="image/png,image/jpeg,image/webp" capture="environment" onChange={e => {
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
      <div className="portal-actions"><button disabled={busy}>{t('check')}</button>
        <button type="button" disabled={busy || ticket?.status !== 'paid'} onClick={() => check(true)}>{t('admit')}</button></div>
      {ticket && <p>{t('checkResult', { d: formatVisitDate(ticket.visit_date, lang, '2-digit'), q: ticket.quantity, s: ticketSummary(ticket, names), state: t(ticket.status === 'used' ? 'stAdmitted' : 'stValid') })}</p>}
    </form>
    <h3>{t('dayTitle')}</h3>
    <section className="portal-day" aria-label={t('dayTitle')}>
      <form className="portal-form portal-inline" onSubmit={e => { e.preventDefault(); void run(() => loadDay()); }}>
        <label>{t('visitDate')}<input type="date" value={dayDate || day?.visit_date || ''} onChange={e => setDayDate(e.target.value)} /></label>
        <button disabled={busy}>{t('view')}</button>
      </form>
      {day && <>
        <p><strong>{day.admitted}/{day.guests}</strong>{t('daySummary', { o: day.orders, d: formatVisitDate(day.visit_date, lang, '2-digit') })}</p>
        <table>
          <thead><tr><th>{t('thType')}</th><th>{t('thBooked')}</th><th>{t('thAdmitted')}</th></tr></thead>
          <tbody>{(Object.keys(day.by_type) as TicketType[]).map(kind => <tr key={kind}>
            <td>{names[kind]}</td><td>{day.by_type[kind].booked}</td><td>{day.by_type[kind].admitted}</td></tr>)}</tbody>
        </table>
        {day.items.slice(0, 20).map(row => <article className="portal-card" key={row.id}>
          <span>{t('dayOrder', { id: row.id.slice(-6), s: ticketSummary(row, names), state: row.status === 'used'
            ? t('admittedAt', { x: formatTime(row.used_at ?? 0, lang) }) : t('notAdmitted') })}</span>
        </article>)}
      </>}
    </section>
    </>}
    {section !== 'gate' && <>
    <h3>{t('fbTitle')}</h3>
    <section className="portal-feedback" aria-label={t('fbAria')}>
      {!downVotes.length && <p>{t('fbEmpty')}</p>}
      {downVotes.map(row => <article className="portal-card" key={row.id}>
        <strong>{row.question || t('fbNoQuestion')}</strong>
        <span>{[row.created_at ? formatDateTime(row.created_at, lang) : null, row.zone_id ? (ZONE_TEXT[row.zone_id as keyof typeof ZONE_TEXT]?.title[lang] ?? row.zone_id) : t('fbHome'),
          row.language?.toUpperCase(), row.mode].filter(Boolean).join(' · ')}</span>
        <p className="portal-feedback-answer">{(row.answer ?? '').slice(0, 280)}{(row.answer ?? '').length > 280 ? '…' : ''}</p>
      </article>)}
    </section>
    <PlaceQrSheet />
    <h3>{t(editing ? 'edEdit' : 'edAdd')}</h3>
    <form className="portal-form" onSubmit={save}>
      <div className="portal-inline">
        <label>{t('edKind')}<select value={draft.kind} onChange={event => setDraft({ ...draft, kind: event.target.value as EntryKind, text: '', url: null, chunk_id: null })}>
          {Object.entries(kinds).map(([key, title]) => <option key={key} value={key}>{t(title)}</option>)}</select></label>
        <label>{t('edZone')}<select value={draft.zone_id} onChange={event => setDraft({ ...draft, zone_id: event.target.value, chunk_id: null })}>
          {zones.map(zone => <option key={zone.id} value={zone.id}>{ZONE_TEXT[zone.id].title[lang]}</option>)}</select></label>
      </div>
      <label>{t('edTitle')}<input value={draft.title} onChange={e => setDraft({ ...draft, title: e.target.value })} required maxLength={160} /></label>
      {(draft.kind === 'history' || draft.kind === 'exhibit') && <>
        <label>{t('edEvidence')}<select value={draft.chunk_id ?? ''} onChange={e => setDraft({ ...draft, chunk_id: e.target.value || null })}>
          <option value="">{t('edChoose')}</option>
          {evidence.map(row => <option key={row.chunk_id} value={row.chunk_id}>{row.title} · {row.source_title}</option>)}</select></label>
        {evidence.find(row => row.chunk_id === draft.chunk_id)?.content && <blockquote>{evidence.find(row => row.chunk_id === draft.chunk_id)?.content}</blockquote>}
      </>}
      {draft.kind === 'source' && <label>{t('edUrl')}<input type="url" value={draft.url ?? ''} onChange={e => setDraft({ ...draft, url: e.target.value || null })} /></label>}
      {draft.kind === 'zone' && <label>{t('edInfo')}<textarea value={draft.text} onChange={e => setDraft({ ...draft, text: e.target.value })} maxLength={2000} /></label>}
      <label className="portal-checkbox"><input type="checkbox" checked={draft.published} onChange={e => setDraft({ ...draft, published: e.target.checked })} /> {t('edPublish')}</label>
      <div className="portal-actions"><button disabled={busy}>{t('save')}</button>{editing && <button type="button" onClick={reset}>{t('cancelEdit')}</button>}</div>
    </form>
    <h3>{t('edList')}</h3>
    {entries.map(({ id, ...row }) => <article className="portal-card" key={id}>
      <strong>{row.title}</strong><span>{t(kinds[row.kind])} · {t(row.published ? 'published' : 'draft')}</span>
      <div className="portal-actions"><button type="button" onClick={() => { setDraft(row); setEditing(id); }}>{t('edit')}</button>
        {deleting === id ? <>
          <button type="button" disabled={busy} onClick={() => void run(async () => {
            await portal(`/admin/entries/${id}`, 'DELETE'); setDeleting(undefined);
            if (editing === id) reset();
            await refresh();
          })}>{t('confirmDelete')}</button><button type="button" onClick={() => setDeleting(undefined)}>{t('keep')}</button>
        </> : <button type="button" onClick={() => setDeleting(id)}>{t('remove')}</button>}
      </div>
    </article>)}
    </>}
  </section>;
}
