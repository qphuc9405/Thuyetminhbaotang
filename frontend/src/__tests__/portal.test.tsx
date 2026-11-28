import { fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import VisitPortal from '../VisitPortal';
import AdminPanel from '../AdminPanel';

afterEach(() => vi.restoreAllMocks());

it('registers a visitor, creates a booking, and shows a QR only after demo payment', async () => {
  const account = { id: 'visitor', email: 'visitor@example.test', role: 'visitor' };
  const booking = { id: 'ticket123', visit_date: '2026-11-27', quantity: 3, total_vnd: 45000, status: 'pending', items: { adult: 1, student: 1, child: 1 } };
  const types = [{ id: 'adult', price_vnd: 30000 }, { id: 'student', price_vnd: 15000 }, { id: 'senior', price_vnd: 15000 }, { id: 'child', price_vnd: 0 }];
  const mock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input);
    const result = (body: unknown, status = 200) => new Response(JSON.stringify(body), {
      status, headers: { 'Content-Type': 'application/json' },
    });
    if (path.endsWith('/account/me')) return result({}, 401);
    if (path.endsWith('/tickets/offer')) return result({ today: booking.visit_date, price_vnd: 30000, max_guests: 10, types });
    if (path.endsWith('/account/register')) {
      expect((init?.headers as Record<string,string>)['X-Museum-Action']).toBe('1');
      return result(account, 201);
    }
    if (path.endsWith('/tickets') && init?.method === 'GET') return result({ items: [] });
    if (path.endsWith('/tickets') && init?.method === 'POST') {
      expect(JSON.parse(String(init.body)).items).toEqual({ adult: 1, student: 1, child: 1 });
      return result(booking, 201);
    }
    if (path.endsWith('/pay-demo')) return result({ ...booking, status: 'paid' });
    return result({}, 404);
  });
  render(<VisitPortal onClose={() => undefined} />);
  const dialog = within(await screen.findByRole('dialog'));
  fireEvent.click(await dialog.findByRole('button', { name: 'Đăng ký' }));
  fireEvent.change(dialog.getByLabelText('Email'), { target: { value: account.email } });
  fireEvent.change(dialog.getByLabelText('Mật khẩu'), { target: { value: 'visitor-demo-password' } });
  fireEvent.submit(dialog.getByLabelText('Email').closest('form')!);
  expect(await dialog.findByText(account.email)).toBeTruthy();
  expect(dialog.queryByRole('button', { name: 'Quản trị' })).toBeNull();
  const student = await dialog.findByLabelText(/Học sinh, sinh viên/);
  fireEvent.change(student, { target: { value: '1' } });
  fireEvent.change(dialog.getByLabelText(/Trẻ em dưới 6 tuổi/), { target: { value: '1' } });
  const submit = dialog.getByRole('button', { name: /Đặt vé · 3 khách/ });
  expect(submit.textContent).toMatch(/45\.000/);
  fireEvent.change(dialog.getByLabelText(/Người lớn/), { target: { value: '9' } });
  expect(dialog.getByRole('alert').textContent).toContain('Tối đa 10 khách');
  fireEvent.change(dialog.getByLabelText(/Người lớn/), { target: { value: '1' } });
  fireEvent.submit(student.closest('form')!);
  expect(await dialog.findByText('Chờ thanh toán')).toBeTruthy();
  expect(dialog.getByText('1 Người lớn, 1 Học sinh, sinh viên, 1 Trẻ em dưới 6 tuổi')).toBeTruthy();
  expect(dialog.queryByRole('img', { name: 'Mã QR vé' })).toBeNull();
  fireEvent.click(dialog.getByRole('button', { name: 'Thanh toán demo' }));
  expect((await dialog.findByRole('img', { name: 'Mã QR vé' })).getAttribute('src')).toBe('/mg/api/tickets/ticket123/qr');
  expect(mock.mock.calls.some(([path]) => String(path).endsWith('/pay-demo'))).toBeTruthy();
});

it('lets an admin check a code, admit once, and see the day summary by ticket type', async () => {
  const ticket = { id: 'abcdef123456', visit_date: '2026-11-27', quantity: 2, total_vnd: 30000, status: 'paid', items: { adult: 1, child: 1 } };
  const day = (admitted: number) => ({ visit_date: '2026-11-27', orders: 1, guests: 2, admitted,
    by_type: { adult: { booked: 1, admitted: admitted ? 1 : 0 }, student: { booked: 0, admitted: 0 }, senior: { booked: 0, admitted: 0 }, child: { booked: 1, admitted: admitted ? 1 : 0 } },
    items: [{ ...ticket, status: admitted ? 'used' : 'paid', used_at: admitted ? 1764230000 : null }] });
  let used = false;
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const path = String(input);
    const result = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
    if (path.endsWith('/admin/entries')) return result({ items: [] });
    if (path.includes('/admin/evidence')) return result({ items: [] });
    if (path.endsWith('/admin/stats')) return result({ visitors: 1, admissions: used ? 2 : 0, demo_total_vnd: 30000, tickets: { paid: 1 }, published: {} });
    if (path.includes('/tickets/day')) return result(day(used ? 2 : 0));
    if (path.endsWith('/tickets/check')) {
      const body = JSON.parse(String(init?.body));
      if (body.consume && used) return result({ detail: 'Vé đã được sử dụng.' }, 409);
      if (body.consume) used = true;
      return result({ ...ticket, status: body.consume ? 'used' : 'paid' });
    }
    return result({}, 404);
  });
  render(<AdminPanel />);
  expect(await screen.findByText('0/2')).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Mã vé'), { target: { value: 'museum-ticket:' + 'x'.repeat(32) } });
  fireEvent.click(screen.getByRole('button', { name: 'Kiểm tra' }));
  expect(await screen.findByText(/1 Người lớn, 1 Trẻ em dưới 6 tuổi\) · Hợp lệ/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Ghi nhận vào cửa' }));
  expect(await screen.findByText('Đã ghi nhận lượt vào cửa.')).toBeTruthy();
  expect(await screen.findByText('2/2')).toBeTruthy();
  expect((screen.getByRole('button', { name: 'Ghi nhận vào cửa' }) as HTMLButtonElement).disabled).toBe(true);
});
