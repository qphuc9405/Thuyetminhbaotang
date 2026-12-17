import { useEffect, useState } from 'react';
import type { Account } from './visitPortalApi';
import type { Lang } from './i18n';
import { formatMoney } from './accountI18n';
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
/** Tiền VND theo locale của ngôn ngữ (mặc định tiếng Việt: "30.000 ₫"). Nhãn trạng thái vé nằm trong accountI18n.tsx. */
export const money = (v: number, lang: Lang = 'vi') => formatMoney(v, lang);
