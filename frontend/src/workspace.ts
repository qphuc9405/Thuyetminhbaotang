import { useEffect, useState } from 'react';
import type { Account } from './visitPortalApi';
export type ActiveVisit = { id: string; ticket_id: string; started_at: number; expires_at: number; duration_seconds: number };
export type Access = { allowed: boolean; can_enter?: boolean; account: (Account & { display_name?: string }) | null;
  reason: string; server_now?: number; active?: ActiveVisit | null; auto_renew?: boolean;
  available_today?: number; purchased_units?: number; consumed_units?: number; pending_units?: number };
export function useRevision() {
  const [revision, set] = useState(0);
  useEffect(() => {
    const update = () => set(n => n + 1);
    const tick = () => { if (document.visibilityState !== 'hidden') update(); };
    const timer = window.setInterval(tick, 5000);
    window.addEventListener('museum-data-changed', update);
    window.addEventListener('focus', update);
    return () => { window.clearInterval(timer); window.removeEventListener('museum-data-changed', update); window.removeEventListener('focus', update); };
  }, []);
  return revision;
}
export const money = (v: number) => v.toLocaleString('vi-VN') + ' ₫';
export const ticketStates = { pending: 'Chờ thanh toán', paid: 'Đã thanh toán demo', used: 'Đã soát tại cửa', cancelled: 'Đã hủy' };
