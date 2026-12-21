import { afterEach, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, within, waitFor } from '@testing-library/react';
import ClientDashboard from '../ClientDashboard';
import AdminWorkspace from '../AdminWorkspace';
import ProfilePanel from '../ProfilePanel';
import AuthView from '../AuthView';
import { LangContext } from '../i18n';
import type { Access } from '../workspace';

vi.mock('../QrCamera', () => ({ default: ({ onCode }: { onCode: (code: string) => Promise<void> }) => <section role="dialog" aria-label="Camera thử"><button onClick={() => void onCode('museum-payment:test-token')}>QR đã đọc</button></section> }));
afterEach(() => vi.restoreAllMocks());
const access: Access = { account: { id: 'u', email: 'visitor@example.test', role: 'visitor' }, allowed: false, reason: 'ticket_required', purchased_units: 4, available_today: 2, consumed_units: 2, pending_units: 0 };
const offer = { today: '2026-11-30', last_date: '2027-02-28', duration_seconds: 300, types: [{ id: 'adult', price_vnd: 30000 }, { id: 'student', price_vnd: 15000 }, { id: 'senior', price_vnd: 15000 }, { id: 'child', price_vnd: 0 }] };
const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200 });

it('creates a multi-unit order and clearly separates the demo payment QR', async () => {
  let rows: unknown[] = [];
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input);
    if (path.endsWith('/tickets/offer')) return json(offer);
    if (path.endsWith('/tickets') && init?.method === 'POST') {
      expect(JSON.parse(String(init.body)).items.adult).toBe(2);
      rows = [{ id: 'order-two', visit_date: offer.today, status: 'pending', quantity: 2, total_vnd: 60000,
        duration_seconds: 300, web_remaining: 0, web_consumed: 0, payment_path: '/pay#token=private-demo-token' }];
      return json(rows[0]);
    }
    return json({ items: rows });
  });
  render(<ClientDashboard access={access} />);
  fireEvent.change(await screen.findByLabelText('Số vé Người lớn'), { target: { value: '2' } });
  fireEvent.click(screen.getByRole('button', { name: /Tạo đơn & hiện QR/ }));
  const modal = within(await screen.findByRole('dialog', { name: 'Thanh toán QR mô phỏng' }));
  expect(modal.getByRole('img', { name: 'QR thanh toán mô phỏng' }).getAttribute('src')).toContain('/payment-qr?origin=');
  expect(modal.getByRole('link', { name: /Mở thanh toán mô phỏng/ }).getAttribute('href')).toBe('/pay#token=private-demo-token');
  expect(fetch.mock.calls.some(([p]) => String(p).includes('/visit/start'))).toBe(false);
});

it('uses a decoded camera value to update payment and close the scanner', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async input => {
    const path = String(input); return json(path.endsWith('/tickets/offer') ? offer : path.endsWith('/payment/scan') ? { status: 'paid' } : { items: [] });
  });
  render(<ClientDashboard access={access} />);
  fireEvent.click(screen.getByRole('button', { name: 'Quét QR thanh toán' }));
  fireEvent.click(screen.getByRole('button', { name: 'QR đã đọc' }));
  expect(await screen.findByText(/Thanh toán demo thành công/)).toBeTruthy();
  expect(screen.queryByRole('dialog', { name: 'Camera thử' })).toBeNull();
  const call = fetch.mock.calls.find(([p]) => String(p).endsWith('/payment/scan'))!;
  expect(JSON.parse(String(call[1]?.body))).toEqual({ code: 'museum-payment:test-token' });
});

it('converts the admin duration editor from minutes to server seconds', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input);
    if (path.endsWith('/admin/stats')) return json({ visitors: 0, admissions: 0, demo_total_vnd: 0, tickets: {} });
    if (path.endsWith('/admin/settings')) return json(init?.method === 'PATCH' ? JSON.parse(String(init.body)) : { duration_seconds: 300, prices: { adult: 30000, student: 15000, senior: 15000, child: 0 } });
    return json({ items: [] });
  });
  render(<AdminWorkspace />);
  fireEvent.click(screen.getByRole('button', { name: 'Cấu hình mô phỏng' }));
  fireEvent.change(await screen.findByLabelText('Thời lượng mỗi lượt (phút)'), { target: { value: '5' } });
  fireEvent.click(screen.getByRole('button', { name: 'Lưu cấu hình' }));
  await waitFor(() => expect(fetch.mock.calls.some(([p, init]) => String(p).endsWith('/admin/settings') && init?.method === 'PATCH')).toBe(true));
  const call = fetch.mock.calls.find(([p, init]) => String(p).endsWith('/admin/settings') && init?.method === 'PATCH')!;
  expect(JSON.parse(String(call[1]?.body)).duration_seconds).toBe(300);
});

it('validates and submits password change in ProfilePanel', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input);
    if (path.endsWith('/account/profile')) return json({ display_name: 'Nguyễn Văn Khách' });
    if (path.endsWith('/account/password') && init?.method === 'POST') return json({ id: 'u', email: 'visitor@example.test', role: 'visitor' });
    return json({});
  });
  render(<ProfilePanel access={access} />);
  const cur = await screen.findByLabelText('Mật khẩu hiện tại');
  const next = screen.getByLabelText('Mật khẩu mới');
  const confirm = screen.getByLabelText('Nhập lại mật khẩu mới');
  fireEvent.change(cur, { target: { value: 'old-password-123' } });
  fireEvent.change(next, { target: { value: 'new-password-456' } });
  fireEvent.change(confirm, { target: { value: 'mismatch-pass-789' } });
  fireEvent.click(screen.getByRole('button', { name: 'Đổi mật khẩu' }));
  expect(await screen.findByText(/Hai mật khẩu mới không trùng nhau/)).toBeTruthy();
  expect(fetch.mock.calls.some(([p]) => String(p).endsWith('/account/password'))).toBe(false);

  fireEvent.change(confirm, { target: { value: 'new-password-456' } });
  fireEvent.click(screen.getByRole('button', { name: 'Đổi mật khẩu' }));
  expect(await screen.findByText(/Đã đổi mật khẩu thành công/)).toBeTruthy();
  const call = fetch.mock.calls.find(([p]) => String(p).endsWith('/account/password'))!;
  expect(JSON.parse(String(call[1]?.body))).toEqual({ current_password: 'old-password-123', new_password: 'new-password-456' });
  expect((cur as HTMLInputElement).value).toBe('');
  expect((next as HTMLInputElement).value).toBe('');
  expect((confirm as HTMLInputElement).value).toBe('');
});

it('renders AuthView, ClientDashboard, and AdminWorkspace in English and Chinese', async () => {
  const onLangChange = vi.fn();
  const { rerender } = render(<LangContext.Provider value="en"><AuthView onLangChange={onLangChange} /></LangContext.Provider>);
  expect(screen.getByRole('heading', { name: 'Sign in' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: '中' }));
  expect(onLangChange).toHaveBeenCalledWith('zh');

  rerender(<LangContext.Provider value="zh"><AuthView onLangChange={onLangChange} /></LangContext.Provider>);
  expect(screen.getByRole('heading', { name: '登录' })).toBeTruthy();

  vi.spyOn(globalThis, 'fetch').mockImplementation(async input => {
    const path = String(input);
    if (path.endsWith('/tickets/offer')) return json(offer);
    if (path.endsWith('/admin/stats')) return json({ visitors: 3, admissions: 1, demo_total_vnd: 60000, tickets: { paid: 2 } });
    return json({ items: [] });
  });
  rerender(<LangContext.Provider value="en"><ClientDashboard access={access} /></LangContext.Provider>);
  expect(await screen.findByRole('heading', { name: 'Book museum tickets' })).toBeTruthy();

  rerender(<LangContext.Provider value="zh"><AdminWorkspace /></LangContext.Provider>);
  expect(screen.getByRole('heading', { name: '管理后台' })).toBeTruthy();
  expect(screen.getByRole('button', { name: '模拟参数配置' })).toBeTruthy();
});
