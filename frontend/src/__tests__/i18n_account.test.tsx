import { afterEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import type { ReactNode } from 'react';
import { DICT, LANGS, LangContext, type Lang } from '../i18n';
import { ACCOUNT_COPY, AUTH_COPY, formatDateTime, formatMoney, formatVisitDate, problemText } from '../accountI18n';
import { ADMIN_COPY } from '../adminI18n';
import { portalLabels } from '../VisitPortal';
import { INTRO_COPY } from '../MuseumIntro';
import AuthView from '../AuthView';
import ClientDashboard from '../ClientDashboard';
import PaymentPage from '../PaymentPage';
import ProfilePanel from '../ProfilePanel';
import SiteEntry from '../SiteEntry';
import { PortalError } from '../visitPortalApi';
import type { Access } from '../workspace';

vi.mock('../App', () => ({ default: () => <div>Bảo tàng</div> }));
vi.mock('../navigation', async () => ({ ...await vi.importActual('../navigation'), go: vi.fn() }));
afterEach(() => { vi.restoreAllMocks(); window.history.replaceState({}, '', '/'); sessionStorage.clear(); });

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
const inLang = (lang: Lang, node: ReactNode) => <LangContext.Provider value={lang}>{node}</LangContext.Provider>;
const LANG_IDS = LANGS.map(l => l.id);

describe('bảng dịch đủ vi/en/zh', () => {
  const tables: [string, Record<string, Record<Lang, string>>][] = [
    ['i18n.tsx (bảo tàng)', DICT as unknown as Record<string, Record<Lang, string>>],
    ['accountI18n ACCOUNT_COPY', ACCOUNT_COPY], ['accountI18n AUTH_COPY', AUTH_COPY], ['adminI18n ADMIN_COPY', ADMIN_COPY],
  ];
  // Ngoại lệ có chủ đích: ghi chú "bản dịch do nhóm dự án" không cần hiện khi đang đọc tiếng Việt.
  const allowedEmpty = new Set(['i18n.tsx (bảo tàng):translationNote:vi']);

  it.each(tables)('%s: mọi khoá có chuỗi không rỗng cho vi, en, zh', (name, table) => {
    const missing: string[] = [];
    for (const [key, copy] of Object.entries(table)) {
      for (const lang of LANG_IDS) {
        const value = (copy as Record<string, unknown>)[lang];
        if ((typeof value !== 'string' || !value.trim()) && !allowedEmpty.has(`${name}:${key}:${lang}`)) missing.push(`${key}.${lang}`);
      }
    }
    expect(missing).toEqual([]);
  });

  it.each([['VisitPortal portalLabels', portalLabels], ['MuseumIntro INTRO_COPY', INTRO_COPY]] as const)('%s: ba ngôn ngữ có cùng bộ khoá, không rỗng', (_name, table) => {
    const keys = Object.keys(table.vi).sort();
    for (const lang of LANG_IDS) {
      const copy = table[lang] as Record<string, string>;
      expect(Object.keys(copy).sort()).toEqual(keys);
      expect(Object.entries(copy).filter(([, v]) => !v.trim()).map(([k]) => k)).toEqual([]);
    }
  });
});

describe('định dạng theo locale, giờ Asia/Ho_Chi_Minh', () => {
  it('ngày tham quan, ngày giờ và tiền VND', () => {
    expect(formatVisitDate('2026-11-30', 'vi')).toBe('30 tháng 11, 2026');
    expect(formatVisitDate('2026-11-30', 'en')).toBe('November 30, 2026');
    expect(formatVisitDate('2026-11-30', 'zh')).toBe('2026年11月30日');
    // 1764230000 = 07:53:20 UTC = 14:53:20 giờ Việt Nam, bất kể múi giờ của máy.
    expect(formatDateTime(1764230000, 'en')).toBe('11/27/2025, 2:53:20 PM');
    expect(formatDateTime(1764230000, 'zh')).toBe('2025/11/27 14:53:20');
    expect(formatMoney(30000, 'vi')).toBe('30.000 ₫');
    expect(formatMoney(30000, 'en')).toBe('₫30,000');
    expect(formatMoney(30000, 'zh')).toBe('₫30,000');
  });
});

describe('lỗi máy chủ', () => {
  it('dịch theo code, theo thông điệp đã biết, và giữ nguyên thông điệp lạ', () => {
    const db = { status: 503, code: 'database_unavailable', message: 'Không kết nối được MongoDB. Vui lòng thử lại sau.' };
    expect(problemText(db, 'vi')).toBe(db.message);
    expect(problemText(db, 'en')).toBe('Could not connect to the database. Please try again later.');
    // validation_error có nhiều thông điệp con: thông điệp cụ thể thắng code chung.
    expect(problemText({ status: 422, code: 'validation_error', message: 'Mật khẩu cần từ 10 đến 128 ký tự.' }, 'zh')).toBe('密码需要 10 至 128 个字符。');
    expect(problemText({ status: 422, code: 'validation_error', message: 'Thông điệp mới chưa có bản dịch.' }, 'en')).toBe('The data is not valid.');
    expect(problemText({ status: 409, message: 'Vé đã được sử dụng.' }, 'zh')).toBe('门票已被使用。');
    expect(problemText({ status: 500, message: 'Lỗi chưa biết' }, 'en')).toBe('Lỗi chưa biết');
  });

  it('PortalError giữ code của dạng {"error": {"code", "message"}}', async () => {
    const { portal } = await import('../visitPortalApi');
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ error: { code: 'database_unavailable', message: 'Không kết nối được MongoDB. Vui lòng thử lại sau.' } }, 503));
    const err = await portal('/tickets').catch(e => e);
    expect(err).toBeInstanceOf(PortalError);
    expect((err as PortalError).code).toBe('database_unavailable');
  });
});

describe('trang đăng nhập', () => {
  it('hiển thị tiếng Anh theo lựa chọn đã lưu', () => {
    localStorage.setItem('tm-lang', 'en');
    render(<AuthView />);
    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeTruthy();
    expect(screen.getByLabelText('Password')).toBeTruthy();
    expect(screen.getByRole('button', { name: /^Sign in/ })).toBeTruthy();
    expect(screen.getByRole('group', { name: 'Language' })).toBeTruthy();
    expect(document.documentElement.lang).toBe('en');
  });

  it('hiển thị tiếng Trung và dịch lỗi 409 khi đăng ký', async () => {
    localStorage.setItem('tm-lang', 'zh');
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ detail: 'Email đã đăng ký.' }, 409));
    render(<AuthView register />);
    expect(screen.getByRole('heading', { name: '开始您的旅程' })).toBeTruthy();
    fireEvent.change(screen.getByLabelText('电子邮箱'), { target: { value: 'qa@example.test' } });
    fireEvent.change(screen.getByLabelText('密码'), { target: { value: 'mat-khau-dai-01' } });
    fireEvent.change(screen.getByLabelText('再次输入密码'), { target: { value: 'mat-khau-dai-01' } });
    fireEvent.submit(screen.getByLabelText('电子邮箱').closest('form')!);
    expect((await screen.findByRole('alert')).textContent).toBe('该邮箱已注册。');
    expect(document.documentElement.lang).toBe('zh-CN');
  });
});

const access: Access = { account: { id: 'u', email: 'visitor@example.test', role: 'visitor' }, allowed: false, reason: 'ticket_required', purchased_units: 4, available_today: 2, consumed_units: 2, pending_units: 1, auto_renew: true };
const offer = { today: '2026-11-30', last_date: '2027-02-28', duration_seconds: 300, types: [{ id: 'adult', price_vnd: 30000 }, { id: 'student', price_vnd: 15000 }, { id: 'senior', price_vnd: 15000 }, { id: 'child', price_vnd: 0 }] };
const pending = { id: 'order-pending-01', visit_date: '2026-11-30', status: 'pending', quantity: 2, total_vnd: 60000, duration_seconds: 300, web_remaining: 0, web_consumed: 0, payment_path: '/pay#token=t' };
const mockDashboard = () => vi.spyOn(globalThis, 'fetch').mockImplementation(async input => json(String(input).endsWith('/tickets/offer') ? offer : { items: [pending] }));

describe('bảng vé của khách', () => {
  it('hiển thị tiếng Anh: nhãn, trạng thái, ngày và tiền theo en-US', async () => {
    mockDashboard();
    render(inLang('en', <ClientDashboard access={access} />));
    expect(await screen.findByRole('heading', { name: 'Book a visit' })).toBeTruthy();
    expect(screen.getByLabelText('Number of tickets: Adult')).toBeTruthy();
    expect(screen.getByText('₫30,000 / visit')).toBeTruthy();
    const ticket = (await screen.findByRole('heading', { name: 'November 30, 2026' })).closest('article')!;
    expect(within(ticket).getByText('Awaiting payment')).toBeTruthy();
    expect(within(ticket).getByText('₫60,000')).toBeTruthy();
    expect(within(ticket).getByText('2 visits × 5 min · Started 0 · Left 0')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Scan payment QR' })).toBeTruthy();
    fireEvent.click(within(ticket).getByRole('button', { name: 'Show payment QR' }));
    const modal = within(await screen.findByRole('dialog', { name: 'Demo QR payment' }));
    expect(modal.getByRole('img', { name: 'Demo payment QR' })).toBeTruthy();
    expect(modal.getByRole('link', { name: /Open demo payment/ })).toBeTruthy();
  });

  it('hiển thị tiếng Trung: nhãn, trạng thái, ngày theo zh-CN', async () => {
    mockDashboard();
    render(inLang('zh', <ClientDashboard access={access} />));
    expect(await screen.findByRole('heading', { name: '预订参观门票' })).toBeTruthy();
    expect(screen.getByLabelText('学生门票数量')).toBeTruthy();
    const ticket = (await screen.findByRole('heading', { name: '2026年11月30日' })).closest('article')!;
    expect(within(ticket).getByText('待付款')).toBeTruthy();
    expect(screen.getByRole('button', { name: '扫描付款二维码' })).toBeTruthy();
    expect(screen.getByText('已购门票')).toBeTruthy();
  });

  it('dịch lỗi máy chủ khi tạo đơn ngoài khoảng 90 ngày', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const path = String(input);
      if (path.endsWith('/tickets/offer')) return json(offer);
      if (init?.method === 'POST') return json({ detail: 'Chọn ngày tham quan trong 90 ngày tới.' }, 422);
      return json({ items: [] });
    });
    render(inLang('en', <ClientDashboard access={access} />));
    fireEvent.click(await screen.findByRole('button', { name: /Create order & show QR/ }));
    expect((await screen.findByRole('alert')).textContent).toBe('Choose a visit date within the next 90 days.');
  });
});

describe('trang thanh toán demo', () => {
  it('tiếng Anh: thanh toán thành công', async () => {
    window.history.replaceState({}, '', '/pay#token=demo-token');
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ status: 'paid' }));
    render(inLang('en', <PaymentPage />));
    expect(await screen.findByRole('heading', { name: 'Your ticket is ready.' })).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Start your visit →' }).getAttribute('href')).toBe('/');
    expect(screen.getByText('This is a simulated payment. No real money is transferred.')).toBeTruthy();
  });

  it('tiếng Trung: dịch lỗi đơn không còn chờ thanh toán', async () => {
    window.history.replaceState({}, '', '/pay#token=demo-token');
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ detail: 'Đơn không còn chờ thanh toán.' }, 409));
    render(inLang('zh', <PaymentPage />));
    expect(await screen.findByRole('heading', { name: '暂时无法付款' })).toBeTruthy();
    expect(screen.getByRole('alert').textContent).toBe('该订单已不再处于待付款状态。');
  });

  it('tiếng Anh: thiếu mã thanh toán', () => {
    window.history.replaceState({}, '', '/pay');
    render(inLang('en', <PaymentPage />));
    expect(screen.getByRole('alert').textContent).toBe('Payment code not found. Please reopen the QR of your order.');
  });
});

it('trang hồ sơ hiển thị tiếng Anh', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(json({ display_name: 'Lan' }));
  render(inLang('en', <ProfilePanel access={access} />));
  expect(screen.getByRole('heading', { name: 'Your information' })).toBeTruthy();
  expect(await screen.findByDisplayValue('Lan')).toBeTruthy();
  expect(screen.getByLabelText('Display name')).toBeTruthy();
  expect(screen.getByText('Bought 4 visits · 2 not yet started today.')).toBeTruthy();
});

it('khung /tickets có bộ chọn ngôn ngữ, đổi ngay và lưu tm-lang dùng chung với bảo tàng', async () => {
  localStorage.removeItem('tm-lang');
  window.history.replaceState({}, '', '/tickets');
  vi.spyOn(globalThis, 'fetch').mockImplementation(async input => {
    const path = String(input);
    if (path.endsWith('/account/access')) return json({ ...access, server_now: 1000 });
    if (path.endsWith('/tickets/offer')) return json(offer);
    return json({ items: [] });
  });
  render(<SiteEntry />);
  const nav = await screen.findByRole('navigation', { name: 'Điều hướng khách hàng' });
  expect(within(nav).getByRole('link', { name: /Vé của tôi/ })).toBeTruthy();
  expect(await screen.findByRole('heading', { name: 'Đặt vé tham quan' })).toBeTruthy();
  fireEvent.click(within(screen.getByRole('group', { name: 'Ngôn ngữ' })).getByRole('button', { name: 'English' }));
  expect(localStorage.getItem('tm-lang')).toBe('en');
  expect(within(screen.getByRole('navigation', { name: 'Visitor navigation' })).getByRole('link', { name: /My tickets/ })).toBeTruthy();
  expect(screen.getByRole('heading', { name: 'Book a visit' })).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Sign out' })).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: '中文' }));
  await waitFor(() => expect(screen.getByRole('heading', { name: '预订参观门票' })).toBeTruthy());
  expect(localStorage.getItem('tm-lang')).toBe('zh');
});
