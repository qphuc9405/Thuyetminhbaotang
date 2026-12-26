import { afterEach, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import ClientDashboard from '../ClientDashboard';
import PaymentResult from '../PaymentResult';
import SiteEntry from '../SiteEntry';
import type { Access } from '../workspace';

afterEach(() => { vi.restoreAllMocks(); window.history.replaceState(null, '', '/'); });
const access: Access = { account: { id: 'u', email: 'visitor@example.test', role: 'visitor' }, allowed: false, reason: 'ticket_required' };
const offer = { today: '2026-11-30', last_date: '2027-02-28', duration_seconds: 300, payment: 'vnpay', types: [{ id: 'adult', price_vnd: 30000 }, { id: 'child', price_vnd: 0 }] };
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const order = (total: number, status = 'pending') => ({ id: 'order-vnpay', visit_date: offer.today, status, quantity: 1, total_vnd: total,
  duration_seconds: 300, web_remaining: status === 'paid' ? 1 : 0, web_consumed: 0 });
const url = 'https://sandbox.vnpayment.vn/paymentv2/vpcpay.html?vnp_Amount=3000000';

function server(total: number) {
  const state = { row: order(total) };
  const fetch = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input);
    if (path.endsWith('/tickets/offer')) return json(offer);
    if (path.endsWith('/vnpay')) return json({ url, qr: 'data:image/png;base64,AAAA', expires_in: 900 });
    if (path.endsWith('/pay-demo')) { state.row = order(total, 'paid'); return json(state.row); }
    if (path.endsWith('/tickets') && init?.method === 'POST') return json(state.row);
    return json({ items: [state.row] });
  });
  return { state, fetch };
}

it('shows the VNPAY QR and closes the dialog once VNPAY confirms', async () => {
  const { state } = server(30000);
  render(<ClientDashboard access={access} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Hiện QR thanh toán' }));
  const modal = within(await screen.findByRole('dialog', { name: 'Thanh toán QR VNPAY' }));
  expect((await modal.findByRole('img', { name: 'QR thanh toán VNPAY' })).getAttribute('src')).toMatch(/^data:image\/png/);
  expect(modal.getByRole('link', { name: /Thanh toán qua VNPAY/ }).getAttribute('href')).toBe(url);
  expect(screen.queryByRole('button', { name: 'Quét QR thanh toán' })).toBeNull();
  state.row = order(30000, 'paid');
  window.dispatchEvent(new Event('museum-data-changed'));
  expect(await screen.findByText('Thanh toán thành công. Vé đã sẵn sàng.')).toBeTruthy();
  expect(screen.queryByRole('dialog', { name: 'Thanh toán QR VNPAY' })).toBeNull();
});

it('confirms a free order without calling VNPAY', async () => {
  const { fetch } = server(0);
  render(<ClientDashboard access={access} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Hiện QR thanh toán' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Nhận vé' }));
  await waitFor(() => expect(fetch.mock.calls.some(([p]) => String(p).endsWith('/pay-demo'))).toBe(true));
  expect(fetch.mock.calls.some(([p]) => String(p).endsWith('/vnpay'))).toBe(false);
});

it.each([
  ['paid', true, 'Thanh toán thành công'], ['pending', true, 'Đang chờ VNPAY xác nhận'],
  ['pending', false, 'Thanh toán chưa thành công'], ['cancelled', true, 'Đơn đã bị hủy'],
])('reads the return result: %s / %s', async (status, success, title) => {
  window.history.replaceState(null, '', '/payment-result?vnp_TxnRef=abc');
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ order: '12345678', status, success, quantity: 1, total_vnd: 30000 }));
  render(<PaymentResult />);
  expect(await screen.findByRole('heading', { name: title })).toBeTruthy();
  expect(String(fetch.mock.calls[0][0])).toContain('/tickets/vnpay/return?vnp_TxnRef=abc');
});

it('opens the return page without a login', async () => {
  window.history.replaceState(null, '', '/payment-result?vnp_TxnRef=abc');
  vi.spyOn(globalThis, 'fetch').mockImplementation(async input => String(input).includes('/vnpay/return')
    ? json({ order: '12345678', status: 'paid', success: true, quantity: 1, total_vnd: 30000 })
    : json({ allowed: false, account: null, reason: 'login_required' }));
  render(<SiteEntry />);
  expect(await screen.findByRole('heading', { name: 'Thanh toán thành công' })).toBeTruthy();
  expect(window.location.pathname).toBe('/payment-result');
});
