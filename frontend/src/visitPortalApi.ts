import { MG } from './mg';

export type Account = { id: string; email: string; role: 'visitor' | 'admin' };
export type TicketType = 'adult' | 'student' | 'senior' | 'child';
export type Ticket = { id: string; visit_date: string; quantity: number; total_vnd: number; status: 'pending' | 'paid' | 'used' | 'cancelled';
  items?: Partial<Record<TicketType, number>>; used_at?: number | null; web_consumed?: number; web_remaining?: number };
export type AdminOrder = Ticket & { email: string; created_at: number };
export type OrderPage = { items: AdminOrder[]; total: number; page: number; page_size: number };
export type DaySummary = { visit_date: string; orders: number; guests: number; admitted: number;
  by_type: Record<TicketType, { booked: number; admitted: number }>; items: Ticket[] };
export type Evidence = { chunk_id: string; title: string; content: string; source_title: string; printed_page: number | null; pdf_page: number | null; section: string | null; provision: string | null };
export type EntryKind = 'history' | 'source' | 'exhibit' | 'zone';
export type Entry = { id: string; kind: EntryKind; zone_id: string; title: string; text: string; chunk_id: string | null; url: string | null; published: boolean; evidence?: Evidence };

export class PortalError extends Error {
  /** `code` lấy từ `{"error": {"code"}}` khi backend trả kèm; lỗi `{"detail"}` không có code. */
  constructor(public status: number, message: string, public code?: string) { super(message); }
}

export async function portal<T>(path: string, method = 'GET', body?: unknown, signal?: AbortSignal): Promise<T> {
  const headers: Record<string, string> = {};
  if (method !== 'GET') headers['X-Museum-Action'] = '1';
  if (body !== undefined && !(body instanceof Blob)) headers['Content-Type'] = 'application/json';
  const response = await fetch(`${MG}/api${path}`, { method, headers, credentials: 'same-origin', signal,
    body: body instanceof Blob ? body : body === undefined ? undefined : JSON.stringify(body) });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const message = payload?.detail ?? payload?.error?.message;
    const code = payload?.error?.code;
    throw new PortalError(response.status, typeof message === 'string' ? message : String(response.status), typeof code === 'string' ? code : undefined);
  }
  if (method !== 'GET' && (/^\/account\//.test(path) || /\/(pay-demo|cancel)$/.test(path))) {
    if (!path.includes('/visit/')) window.dispatchEvent(new Event('museum-account-changed'));
  }
  if (method !== 'GET' && !path.includes('/visit/')) {
    window.dispatchEvent(new Event('museum-data-changed'));
  }
  return response.status === 204 ? undefined as T : await response.json() as T;
}
