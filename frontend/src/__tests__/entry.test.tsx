import { afterEach, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import SiteEntry from '../SiteEntry';
import AuthView from '../AuthView';
import VisitMeter from '../VisitMeter';
import { go, safeNext } from '../navigation';
import type { Access } from '../workspace';

vi.mock('../App', () => ({ default: () => <div data-testid="museum-content">Nội dung tham quan</div> }));
vi.mock('../MuseumIntro', () => ({ default: ({ onEnter }: { onEnter: () => void }) => <button onClick={onEnter}>Bắt đầu hành trình</button> }));
vi.mock('../AdminWorkspace', () => ({ default: () => <div>Bảng quản trị đơn vé</div> }));
vi.mock('../ClientDashboard', () => ({ default: () => <div>Cổng vé khách hàng</div> }));
vi.mock('../navigation', async () => ({ ...await vi.importActual('../navigation'), go: vi.fn() }));
afterEach(() => { vi.restoreAllMocks(); vi.clearAllMocks(); vi.useRealTimers(); window.history.replaceState({}, '', '/'); sessionStorage.clear(); });
const account = { id: 'v1', email: 'qa@example.test', role: 'visitor' as const };
const available: Access = { account, allowed: false, can_enter: true, available_today: 2, reason: 'ticket_required', server_now: 1000 };
const active: Access = { ...available, allowed: true, available_today: 1, reason: 'active_visit', active: { id: 'visit1', ticket_id: 't1', started_at: 1000, expires_at: 1300, duration_seconds: 300 } };
function responses(get: (path: string) => unknown) { return vi.spyOn(globalThis, 'fetch').mockImplementation(async path => new Response(JSON.stringify(String(path).endsWith('/account/journeys') ? { id: 'entry-test', visited: [] } : get(String(path))), { status: 200 })); }

it('redirects anonymous museum visitors to login with a return path', async () => {
  responses(() => ({ allowed: false, account: null, reason: 'login_required' }));
  render(<SiteEntry />);
  await waitFor(() => expect(go).toHaveBeenCalledWith('/login?next=%2F', true));
  expect(screen.queryByTestId('museum-content')).toBeNull();
});

it('redirects a signed-in visitor without a pass to the client portal', async () => {
  responses(() => ({ ...available, can_enter: false }));
  render(<SiteEntry />);
  await waitFor(() => expect(go).toHaveBeenCalledWith('/tickets?reason=no-pass', true));
  expect(screen.queryByTestId('museum-content')).toBeNull();
});

it('starts one pass on museum entry and does not start passes on the ticket page', async () => {
  const fetch = responses(path => path.includes('/visit/') ? active : available);
  const view = render(<SiteEntry />);
  fireEvent.click(await screen.findByRole('button', { name: 'Bắt đầu hành trình' }));
  expect(await screen.findByTestId('museum-content')).toBeTruthy();
  expect(fetch.mock.calls.filter(([p]) => String(p).endsWith('/visit/start'))).toHaveLength(1);
  view.unmount(); fetch.mockClear(); window.history.replaceState({}, '', '/tickets');
  render(<SiteEntry />); expect(await screen.findByText('Cổng vé khách hàng')).toBeTruthy();
  expect(fetch.mock.calls.some(([p]) => String(p).endsWith('/visit/start'))).toBe(false);
});

it('reuses an already active pass and shows the personal account launcher', async () => {
  const fetch = responses(() => active);
  render(<SiteEntry />); fireEvent.click(await screen.findByRole('button', { name: 'Bắt đầu hành trình' })); expect(await screen.findByTestId('museum-content')).toBeTruthy();
  expect(fetch.mock.calls.some(([p]) => String(p).endsWith('/visit/start'))).toBe(false);
  fireEvent.click(screen.getByRole('button', { name: /qa@example.test/ }));
  expect(screen.getByRole('link', { name: /Thông tin cá nhân/ }).getAttribute('href')).toBe('/profile');
  expect(screen.getByRole('progressbar', { name: 'Phần trăm thời gian còn lại' })).toBeTruthy();
});

it('kicks an exhausted visitor back to tickets on the next heartbeat', async () => {
  vi.useFakeTimers();
  responses(path => path.endsWith('/heartbeat') ? { ...available, can_enter: false, reason: 'visit_expired' } : active);
  render(<SiteEntry />);
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await vi.advanceTimersByTimeAsync(15100); });
  expect(go).toHaveBeenCalledWith('/tickets?reason=expired', true);
});

it('rejects open redirects while preserving an internal QR return route', () => {
  expect(safeNext('//evil.test')).toBe('/tickets'); expect(safeNext('/\\evil.test')).toBe('/tickets');
  expect(safeNext('https://evil.test')).toBe('/tickets'); expect(safeNext('/?from=qr#museum/topic-1')).toBe('/?from=qr#museum/topic-1');
});

it('closes the museum at the last-pass deadline even if the heartbeat stalls', async () => {
  vi.useFakeTimers(); vi.setSystemTime(1000 * 1000);
  const ending = { ...active, available_today: 0, auto_renew: true, active: { ...active.active!, expires_at: 1001 } };
  vi.spyOn(globalThis, 'fetch').mockImplementation(path => String(path).endsWith('/heartbeat')
    ? new Promise<Response>(() => undefined) : Promise.resolve(new Response(JSON.stringify(String(path).endsWith('/account/journeys') ? { id: 'entry-last', visited: [] } : ending), { status: 200 })));
  render(<SiteEntry />);
  await act(async () => { await Promise.resolve(); });
  await act(async () => { await vi.advanceTimersByTimeAsync(1100); });
  expect(go).toHaveBeenCalledWith('/tickets?reason=expired', true);
  expect(screen.getByRole('status').textContent).toBe('Đang xác nhận lượt tiếp theo…');
});

it('explains short passwords without sending a registration request', async () => {
  const fetch = responses(() => ({}));
  render(<AuthView register />);
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: account.email } });
  fireEvent.change(screen.getByLabelText('Mật khẩu'), { target: { value: '123' } });
  fireEvent.submit(screen.getByLabelText('Email').closest('form')!);
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Vui lòng nhập họ và tên.');
  fireEvent.change(screen.getByLabelText('Họ và tên'), { target: { value: 'Nguyễn Văn A' } });
  fireEvent.submit(screen.getByLabelText('Email').closest('form')!);
  expect(await screen.findByText('Mật khẩu cần ít nhất 10 ký tự.')).toBeTruthy();
  expect(fetch).not.toHaveBeenCalled();
});

it('sends the full name when registering', async () => {
  const fetch = responses(() => account);
  render(<AuthView register />);
  fireEvent.change(screen.getByLabelText('Họ và tên'), { target: { value: '  Nguyễn   Văn A ' } });
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: account.email } });
  fireEvent.change(screen.getByLabelText('Mật khẩu'), { target: { value: 'visitor-demo-123' } });
  fireEvent.change(screen.getByLabelText('Nhập lại mật khẩu'), { target: { value: 'visitor-demo-123' } });
  fireEvent.submit(screen.getByLabelText('Email').closest('form')!);
  await waitFor(() => expect(go).toHaveBeenCalled());
  const [, init] = fetch.mock.calls.find(([p]) => String(p).endsWith('/account/register'))!;
  expect(JSON.parse(String(init?.body))).toEqual({ display_name: 'Nguyễn Văn A', email: account.email, password: 'visitor-demo-123' });
});

it('renders a five-minute countdown and percentage using the server deadline', async () => {
  vi.useFakeTimers(); vi.setSystemTime(1000 * 1000);
  render(<VisitMeter access={{ ...active, consumed_units: 2 }} />);
  expect(screen.getByLabelText('Thời gian còn lại').textContent).toBe('5:00');
  expect(screen.getByText(/Đã dùng 2 · Còn 1 lượt hôm nay/)).toBeTruthy();
  await act(async () => { await vi.advanceTimersByTimeAsync(60000); });
  expect(screen.getByLabelText('Thời gian còn lại').textContent).toBe('4:00');
  expect((screen.getByRole('progressbar') as HTMLProgressElement).value).toBe(80);
});

it('keeps admin sign-in separate and disallows public admin registration', async () => {
  window.history.replaceState({}, '', '/admin'); responses(() => ({ account: null, allowed: false }));
  render(<SiteEntry />); expect(await screen.findByRole('heading', { name: 'Đăng nhập quản trị' })).toBeTruthy();
  expect(screen.queryByRole('link', { name: 'Đăng ký ngay' })).toBeNull();
});

it('requires a private first-admin setup link', async () => {
  window.history.replaceState({}, '', '/admin/setup'); responses(() => ({ account: null, allowed: false }));
  render(<SiteEntry />); expect(await screen.findByText(/không cho phép đăng ký admin công khai/)).toBeTruthy();
});
