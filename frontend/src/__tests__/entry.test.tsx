import { afterEach, expect, it, vi } from 'vitest';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import SiteEntry from '../SiteEntry';
import AuthView from '../AuthView';
import VisitMeter from '../VisitMeter';
import { go, safeNext } from '../navigation';
import type { Access } from '../workspace';

vi.mock('../App', () => ({ default: ({ account }: { account?: (variant: 'floating' | 'toolbar') => unknown }) => <div data-testid="museum-content">Nội dung tham quan{account?.('floating') as never}</div> }));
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
  await act(async () => { await vi.advanceTimersByTimeAsync(1100); });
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
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Mật khẩu cần ít nhất 10 ký tự.');
  expect(fetch).not.toHaveBeenCalled();
});

it('renders a five-minute countdown and percentage using the server deadline', async () => {
  vi.useFakeTimers(); vi.setSystemTime(1000 * 1000);
  render(<VisitMeter access={active} />);
  expect(screen.getByLabelText('Thời gian còn lại').textContent).toBe('5:00');
  await act(async () => { await vi.advanceTimersByTimeAsync(60000); });
  expect(screen.getByLabelText('Thời gian còn lại').textContent).toBe('4:00');
  expect((screen.getByRole('progressbar') as HTMLProgressElement).value).toBe(80);
});

it('keeps admin sign-in separate and disallows public admin registration', async () => {
  window.history.replaceState({}, '', '/admin'); responses(() => ({ account: null, allowed: false }));
  render(<SiteEntry />); expect(await screen.findByRole('heading', { name: 'Đăng nhập quản trị' })).toBeTruthy();
  expect(screen.queryByRole('link', { name: 'Tạo tài khoản' })).toBeNull();
  expect(screen.queryByRole('navigation', { name: /tạo tài khoản/i })).toBeNull();
});

it('hides the sign-in/register tabs on the admin sign-in screen', () => {
  render(<AuthView admin />);
  expect(screen.getByRole('heading', { name: 'Đăng nhập quản trị' })).toBeTruthy();
  expect(screen.queryByRole('link', { name: 'Tạo tài khoản' })).toBeNull();
  expect(screen.queryAllByRole('link', { name: /register|đăng ký|tạo tài khoản/i })).toHaveLength(0);
});

it('keeps the next path in both mode tabs on the visitor sign-in screen', () => {
  window.history.replaceState({}, '', '/login?next=%2F');
  render(<AuthView />);
  const tabs = screen.getByRole('navigation', { name: 'Chọn đăng nhập hoặc tạo tài khoản' });
  const links = Array.from(tabs.querySelectorAll('a'));
  expect(links.map(a => a.getAttribute('href'))).toEqual(['/login?next=%2F', '/register?next=%2F']);
  expect(links[0].getAttribute('aria-current')).toBe('page');
});

it('switches the sign-in screen language and remembers the choice', async () => {
  localStorage.removeItem('tm-lang');
  const fetch = responses(() => ({}));
  render(<AuthView register />);
  expect(screen.getByRole('heading', { name: 'Bắt đầu hành trình' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'English' }));
  expect(screen.getByRole('heading', { name: 'Begin your journey' })).toBeTruthy();
  expect(localStorage.getItem('tm-lang')).toBe('en');
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: '123' } });
  fireEvent.submit(screen.getByLabelText('Email').closest('form')!);
  expect((await screen.findByRole('alert')).textContent).toBe('Password must be at least 10 characters.');
  fireEvent.click(screen.getByRole('button', { name: '中文' }));
  expect(screen.getByRole('heading', { name: '开始您的旅程' })).toBeTruthy();
  expect(screen.getByRole('alert').textContent).toBe('密码至少需要 10 个字符。');
  expect(fetch).not.toHaveBeenCalled();
  localStorage.removeItem('tm-lang');
});

it('translates known server sign-in errors outside Vietnamese', async () => {
  localStorage.setItem('tm-lang', 'en');
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ detail: 'Email hoặc mật khẩu không đúng.' }), { status: 401 }));
  render(<AuthView />);
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: account.email } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'sai-mat-khau-01' } });
  fireEvent.submit(screen.getByLabelText('Email').closest('form')!);
  expect((await screen.findByRole('alert')).textContent).toBe('Incorrect email or password.');
  fireEvent.click(screen.getByRole('button', { name: 'Tiếng Việt' }));
  expect(screen.getByRole('alert').textContent).toBe('Email hoặc mật khẩu không đúng.');
  localStorage.removeItem('tm-lang');
});

it('toggles password visibility without changing the field label', () => {
  render(<AuthView />);
  const input = screen.getByLabelText('Mật khẩu') as HTMLInputElement;
  expect(input.type).toBe('password');
  fireEvent.click(screen.getByRole('button', { name: 'Hiện mật khẩu' }));
  expect(input.type).toBe('text');
  expect(screen.getByRole('button', { name: 'Ẩn mật khẩu' })).toBeTruthy();
});

it('requires a private first-admin setup link', async () => {
  window.history.replaceState({}, '', '/admin/setup'); responses(() => ({ account: null, allowed: false }));
  render(<SiteEntry />); expect(await screen.findByText(/không cho phép đăng ký admin công khai/)).toBeTruthy();
});
