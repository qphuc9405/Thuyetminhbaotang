/**
 * Bản dịch vi/en/zh cho các trang tài khoản, vé, thanh toán demo và quản trị
 * (/login, /register, /tickets, /profile, /pay, /admin). Phần bảo tàng dùng `D` trong i18n.tsx.
 *
 * - Ngôn ngữ dùng chung khoá `tm-lang` trong localStorage với bản đồ bảo tàng, nên chọn ở trang
 *   đăng nhập/vé thì vào bảo tàng vẫn giữ nguyên, và ngược lại.
 * - Ngày giờ, tiền định dạng theo locale của ngôn ngữ (vi-VN, en-US, zh-CN), giờ Asia/Ho_Chi_Minh.
 * - Lỗi máy chủ: tiếng Việt giữ nguyên thông điệp gốc; en/zh dịch theo `error.code` hoặc theo
 *   thông điệp đã biết của backend (phần lớn lỗi `{"detail"}` không có code), không khớp thì giữ gốc.
 */
import { useCallback, useEffect, useState } from 'react';
import { Globe } from 'lucide-react';
import { LANGS, useLang, type Lang } from './i18n';
import { PortalError } from './visitPortalApi';

type Copy = Record<Lang, string>;
type Vars = Record<string, string | number>;

export const LANG_STORAGE_KEY = 'tm-lang';
const LANG_EVENT = 'tm-lang-change';
export const LOCALES: Record<Lang, string> = { vi: 'vi-VN', en: 'en-US', zh: 'zh-CN' };
export const SITE_TIME_ZONE = 'Asia/Ho_Chi_Minh';

const isLang = (v: unknown): v is Lang => v === 'vi' || v === 'en' || v === 'zh';

export function readStoredLang(): Lang | null {
  try { const v = localStorage.getItem(LANG_STORAGE_KEY); if (isLang(v)) return v; } catch { /* storage có thể bị chặn */ }
  return null;
}

export function saveStoredLang(lang: Lang) {
  try { localStorage.setItem(LANG_STORAGE_KEY, lang); } catch { /* tùy chọn */ }
  window.dispatchEvent(new CustomEvent(LANG_EVENT, { detail: lang }));
}

/** Ngôn ngữ đã lưu (mặc định tiếng Việt), đồng bộ giữa các trang/tab và gắn vào <html lang>. */
export function useStoredLang(fallback: Lang = 'vi'): [Lang, (lang: Lang) => void] {
  const [lang, setLang] = useState<Lang>(() => readStoredLang() ?? fallback);
  useEffect(() => {
    const fromEvent = (e: Event) => { const v = (e as CustomEvent).detail; if (isLang(v)) setLang(v); };
    const fromStorage = (e: StorageEvent) => { if (e.key === LANG_STORAGE_KEY && isLang(e.newValue)) setLang(e.newValue); };
    window.addEventListener(LANG_EVENT, fromEvent);
    window.addEventListener('storage', fromStorage);
    return () => { window.removeEventListener(LANG_EVENT, fromEvent); window.removeEventListener('storage', fromStorage); };
  }, []);
  useEffect(() => {
    const root = document.documentElement; const before = root.lang;
    root.lang = lang === 'zh' ? 'zh-CN' : lang;
    return () => { root.lang = before; };
  }, [lang]);
  const choose = useCallback((next: Lang) => { setLang(next); saveStoredLang(next); }, []);
  return [lang, choose];
}

/** Bộ chọn ngôn ngữ dùng chung (VI · EN · 中) cho trang đăng nhập và khung tài khoản/vé. */
export function LanguageSwitch({ lang, onChange, className = 'ws-lang', label }: { lang: Lang; onChange: (lang: Lang) => void; className?: string; label?: string }) {
  return <div className={className} role="group" aria-label={label ?? ta(lang, 'language')}>
    <Globe aria-hidden="true" />
    {LANGS.map(l => <button key={l.id} type="button" lang={l.id} aria-pressed={lang === l.id} aria-label={l.label} title={l.label} onClick={() => onChange(l.id)}>{l.short}</button>)}
  </div>;
}

// ---------- Định dạng theo locale ----------
export function formatMoney(value: number, lang: Lang): string {
  // Giữ nguyên dạng tiếng Việt đang dùng ("30.000 ₫"); en/zh dùng chuẩn tiền tệ của locale ("₫30,000").
  if (lang === 'vi') return value.toLocaleString('vi-VN') + ' ₫';
  return new Intl.NumberFormat(LOCALES[lang], { style: 'currency', currency: 'VND', maximumFractionDigits: 0 }).format(value);
}

/** Ngày tham quan dạng `YYYY-MM-DD` (theo giờ Việt Nam) → chuỗi theo locale. */
export function formatVisitDate(iso: string, lang: Lang, month: 'long' | '2-digit' = 'long'): string {
  const date = new Date(`${iso}T12:00:00+07:00`);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString(LOCALES[lang], { timeZone: SITE_TIME_ZONE, day: '2-digit', month, year: 'numeric' });
}

/** Mốc thời gian epoch (giây) → ngày giờ theo locale, múi giờ Asia/Ho_Chi_Minh. */
export function formatDateTime(epochSeconds: number, lang: Lang): string {
  return new Date(epochSeconds * 1000).toLocaleString(LOCALES[lang], { timeZone: SITE_TIME_ZONE });
}
export function formatTime(epochSeconds: number, lang: Lang): string {
  return new Date(epochSeconds * 1000).toLocaleTimeString(LOCALES[lang], { timeZone: SITE_TIME_ZONE });
}

// ---------- Bản dịch ----------
export const ACCOUNT_COPY = {
  language: { vi: 'Ngôn ngữ', en: 'Language', zh: '语言' },
  // Khung trang tài khoản/vé (SiteEntry)
  entryPreparing: { vi: 'Đang chuẩn bị hành trình của bạn…', en: 'Preparing your journey…', zh: '正在准备您的旅程…' },
  tryAgain: { vi: 'Thử lại', en: 'Try again', zh: '重试' },
  renewing: { vi: 'Đang xác nhận lượt tiếp theo…', en: 'Confirming your next visit…', zh: '正在确认下一次参观…' },
  brandName: { vi: 'Vĩ tuyến 17', en: '17th Parallel', zh: '十七度线' },
  brandTag: { vi: 'DI SẢN SỐ', en: 'DIGITAL HERITAGE', zh: '数字遗产' },
  navLabel: { vi: 'Điều hướng khách hàng', en: 'Visitor navigation', zh: '游客导航' },
  navTickets: { vi: 'Vé của tôi', en: 'My tickets', zh: '我的门票' },
  navMuseum: { vi: 'Vào bảo tàng ↗', en: 'Enter the museum ↗', zh: '进入博物馆 ↗' },
  navAdmin: { vi: 'Quản trị', en: 'Admin', zh: '管理' },
  logout: { vi: 'Đăng xuất', en: 'Sign out', zh: '退出登录' },
  connectFail: { vi: 'Chưa kết nối được hệ thống', en: 'Could not connect to the system', zh: '暂时无法连接系统' },
  setupTitle: { vi: 'Thiết lập quản trị đầu tiên', en: 'First administrator setup', zh: '首个管理员设置' },
  checkingSession: { vi: 'Đang kiểm tra phiên đăng nhập…', en: 'Checking your sign-in…', zh: '正在检查登录状态…' },
  noAdminRight: { vi: 'Tài khoản không có quyền quản trị', en: 'This account has no administrator rights', zh: '该账号没有管理权限' },
  switchAccount: { vi: 'Đổi tài khoản đăng nhập', en: 'Sign in with another account', zh: '切换登录账号' },
  openingJourney: { vi: 'Đang mở hành trình…', en: 'Opening your journey…', zh: '正在打开旅程…' },
  footerMotto: { vi: 'Hiền Lương – Bến Hải · Kết nối ký ức, tiếp nối hành trình.', en: 'Hien Luong – Ben Hai · Connecting memories, continuing the journey.', zh: '贤良—边海 · 连接记忆，延续旅程。' },
  footerDemo: { vi: 'Thanh toán mô phỏng · Không thu tiền thật', en: 'Demo payment · No real money is charged', zh: '模拟支付 · 不收取真实费用' },
  // Bảng vé của khách (ClientDashboard)
  dashEyebrow: { vi: 'VÉ & HÀNH TRÌNH CỦA BẠN', en: 'YOUR TICKETS & JOURNEY', zh: '您的门票与旅程' },
  dashTitle1: { vi: 'Chạm vào lịch sử.', en: 'Touch history.', zh: '触摸历史。' },
  dashTitle2: { vi: 'Bắt đầu từ một tấm vé.', en: 'It starts with a ticket.', zh: '从一张门票开始。' },
  dashLead: { vi: 'Mỗi đơn vị vé mở một lượt tham quan {m} phút. Thời gian chỉ bắt đầu khi bạn vào bảo tàng.', en: 'Each ticket unit opens one {m}-minute visit. The clock starts only when you enter the museum.', zh: '每张门票可开启一次 {m} 分钟的参观。计时仅在您进入博物馆后开始。' },
  continueVisit: { vi: 'Tiếp tục tham quan', en: 'Continue your visit', zh: '继续参观' },
  enterMuseum: { vi: 'Vào bảo tàng', en: 'Enter the museum', zh: '进入博物馆' },
  scanPayQr: { vi: 'Quét QR thanh toán', en: 'Scan payment QR', zh: '扫描付款二维码' },
  heroBrand: { vi: 'VĨ TUYẾN 17', en: '17TH PARALLEL', zh: '十七度线' },
  readyToday: { vi: 'LƯỢT SẴN SÀNG HÔM NAY', en: 'VISITS READY TODAY', zh: '今日可用参观次数' },
  reasonExpired: { vi: 'Lượt tham quan đã kết thúc. Bạn có thể dùng lượt còn lại hoặc mua thêm vé.', en: 'Your visit has ended. You can use a remaining visit or buy more tickets.', zh: '本次参观已结束。您可以使用剩余次数或购买更多门票。' },
  reasonNoPass: { vi: 'Bạn cần vé đã thanh toán cho hôm nay để bắt đầu tham quan.', en: 'You need a paid ticket for today to start a visit.', zh: '您需要今天已付款的门票才能开始参观。' },
  mPurchased: { vi: 'Vé đã mua', en: 'Tickets bought', zh: '已购门票' },
  mAvailable: { vi: 'Lượt còn hôm nay', en: 'Visits left today', zh: '今日剩余次数' },
  mConsumed: { vi: 'Lượt đã bắt đầu', en: 'Visits started', zh: '已开始的参观' },
  mPending: { vi: 'Vé chờ thanh toán', en: 'Tickets awaiting payment', zh: '待付款门票' },
  backToJourney: { vi: 'Trở lại hành trình', en: 'Back to your journey', zh: '返回旅程' },
  bookTitle: { vi: 'Đặt vé tham quan', en: 'Book a visit', zh: '预订参观门票' },
  bookSub: { vi: 'Chọn ngày và số lượt bạn muốn trải nghiệm.', en: 'Choose a date and how many visits you would like.', zh: '选择日期和您想要的参观次数。' },
  visitDate: { vi: 'Ngày tham quan', en: 'Visit date', zh: '参观日期' },
  perVisit: { vi: '{x} / lượt', en: '{x} / visit', zh: '{x} / 次' },
  countOf: { vi: 'Số vé {x}', en: 'Number of tickets: {x}', zh: '{x}门票数量' },
  bookTotal: { vi: '{n} lượt · tối đa 10 / đơn', en: '{n} visits · up to 10 per order', zh: '{n} 次 · 每单最多 10 次' },
  creating: { vi: 'Đang tạo đơn…', en: 'Creating order…', zh: '正在创建订单…' },
  createOrder: { vi: 'Tạo đơn & hiện QR', en: 'Create order & show QR', zh: '创建订单并显示二维码' },
  demoPrice: { vi: 'Giá và thanh toán mô phỏng · Không chuyển tiền thật.', en: 'Demo prices and payment · No real money is transferred.', zh: '模拟价格与支付 · 不会转移真实资金。' },
  myTicketsSub: { vi: 'Trạng thái tự cập nhật sau khi thanh toán.', en: 'The status updates automatically after payment.', zh: '付款后状态会自动更新。' },
  orderCount: { vi: '{n} đơn', en: '{n} orders', zh: '{n} 个订单' },
  filterLabel: { vi: 'Lọc vé', en: 'Filter tickets', zh: '筛选门票' },
  fAll: { vi: 'Tất cả', en: 'All', zh: '全部' },
  fAvailable: { vi: 'Còn lượt hôm nay', en: 'Visits left today', zh: '今日有剩余次数' },
  fPending: { vi: 'Chờ trả', en: 'Unpaid', zh: '待付款' },
  fCancelled: { vi: 'Đã hủy', en: 'Cancelled', zh: '已取消' },
  emptyTitle: { vi: 'Chưa có vé phù hợp', en: 'No matching tickets', zh: '没有符合条件的门票' },
  emptyText: { vi: 'Tạo đơn mới để bắt đầu hành trình của bạn.', en: 'Create a new order to begin your journey.', zh: '创建新订单，开始您的旅程。' },
  stVisiting: { vi: 'Đang tham quan', en: 'Visiting now', zh: '正在参观' },
  stPastDate: { vi: 'Đã qua ngày sử dụng', en: 'Past the visit date', zh: '已过使用日期' },
  stUsedUp: { vi: 'Đã dùng hết lượt web', en: 'All web visits used', zh: '网页参观次数已用完' },
  statePending: { vi: 'Chờ thanh toán', en: 'Awaiting payment', zh: '待付款' },
  statePaid: { vi: 'Đã thanh toán demo', en: 'Demo payment completed', zh: '已模拟付款' },
  stateUsed: { vi: 'Đã soát tại cửa', en: 'Checked at the gate', zh: '已在入口检票' },
  stateCancelled: { vi: 'Đã hủy', en: 'Cancelled', zh: '已取消' },
  ticketLine: { vi: '{q} lượt × {m} phút · Đã bắt đầu {c} · Còn {r}', en: '{q} visits × {m} min · Started {c} · Left {r}', zh: '{q} 次 × {m} 分钟 · 已开始 {c} · 剩余 {r}' },
  orderIdLine: { vi: 'Mã đơn · {x}', en: 'Order ID · {x}', zh: '订单编号 · {x}' },
  showPayQr: { vi: 'Hiện QR thanh toán', en: 'Show payment QR', zh: '显示付款二维码' },
  cancelOrder: { vi: 'Hủy đơn', en: 'Cancel order', zh: '取消订单' },
  orderCancelled: { vi: 'Đã hủy đơn vé.', en: 'The order has been cancelled.', zh: '订单已取消。' },
  gateQr: { vi: 'QR soát vé tại cửa', en: 'Gate check-in QR', zh: '入口检票二维码' },
  gateQrNote: { vi: 'QR này dùng để nhân viên ghi nhận vào cửa, khác với QR thanh toán.', en: 'Staff scan this QR to record your entry; it is different from the payment QR.', zh: '此二维码供工作人员记录入场，与付款二维码不同。' },
  orderCreated: { vi: 'Đơn đã tạo. Quét QR để thanh toán mô phỏng.', en: 'Order created. Scan the QR to make the demo payment.', zh: '订单已创建。请扫描二维码完成模拟付款。' },
  paySuccess: { vi: 'Thanh toán demo thành công. Vé đã cập nhật cho bạn và quản trị viên.', en: 'Demo payment successful. The ticket has been updated for you and the administrators.', zh: '模拟付款成功。门票状态已为您和管理员更新。' },
  payDialogTitle: { vi: 'Thanh toán QR mô phỏng', en: 'Demo QR payment', zh: '模拟二维码付款' },
  closePayment: { vi: 'Đóng thanh toán', en: 'Close payment', zh: '关闭付款' },
  payEyebrow: { vi: 'THANH TOÁN MÔ PHỎNG', en: 'DEMO PAYMENT', zh: '模拟付款' },
  payHeading: { vi: 'Quét mã. Nhận vé.', en: 'Scan the code. Get your ticket.', zh: '扫码，取票。' },
  payOrder: { vi: 'Đơn …{id} · {q} lượt tham quan', en: 'Order …{id} · {q} visits', zh: '订单 …{id} · {q} 次参观' },
  payQrAlt: { vi: 'QR thanh toán mô phỏng', en: 'Demo payment QR', zh: '模拟付款二维码' },
  payHelp: { vi: 'Dùng camera quét QR để xác nhận thanh toán giả. Nếu mở trên cùng điện thoại, dùng nút bên dưới.', en: 'Scan the QR with a camera to confirm the simulated payment. If you are on the same phone, use the button below.', zh: '用相机扫描二维码确认模拟付款。如果在同一部手机上打开，请使用下方按钮。' },
  openPayment: { vi: 'Mở thanh toán mô phỏng', en: 'Open demo payment', zh: '打开模拟付款' },
  openCamera: { vi: 'Mở camera quét mã', en: 'Open the camera to scan', zh: '打开相机扫码' },
  notBank: { vi: 'Không phải giao dịch ngân hàng. Không có tiền thật được chuyển.', en: 'This is not a bank transaction. No real money is transferred.', zh: '这不是银行交易，不会转移真实资金。' },
  tAdult: { vi: 'Người lớn', en: 'Adult', zh: '成人' },
  tStudent: { vi: 'Học sinh · sinh viên', en: 'Student', zh: '学生' },
  tSenior: { vi: 'Người cao tuổi', en: 'Senior', zh: '老年人' },
  tChild: { vi: 'Trẻ dưới 6 tuổi', en: 'Child under 6', zh: '6 岁以下儿童' },
  // Hồ sơ (ProfilePanel)
  profileEyebrow: { vi: 'TÀI KHOẢN CÁ NHÂN', en: 'PERSONAL ACCOUNT', zh: '个人账户' },
  profileTitle: { vi: 'Thông tin của bạn', en: 'Your information', zh: '您的信息' },
  profileSaved: { vi: 'Đã lưu thông tin cá nhân.', en: 'Your personal information has been saved.', zh: '个人信息已保存。' },
  displayName: { vi: 'Tên hiển thị', en: 'Display name', zh: '显示名称' },
  displayNamePh: { vi: 'Bạn muốn chúng tôi gọi bạn là gì?', en: 'What should we call you?', zh: '我们该如何称呼您？' },
  email: { vi: 'Email', en: 'Email', zh: '电子邮箱' },
  saveProfile: { vi: 'Lưu thông tin', en: 'Save', zh: '保存信息' },
  autoRenew: { vi: 'Tự dùng lượt tiếp theo khi hết giờ', en: 'Automatically use the next visit when time is up', zh: '时间结束时自动使用下一次参观' },
  profileSummary: { vi: 'Đã mua {a} lượt · Còn {b} lượt chưa bắt đầu hôm nay.', en: 'Bought {a} visits · {b} not yet started today.', zh: '已购 {a} 次 · 今天还有 {b} 次未开始。' },
  manageTickets: { vi: 'Quản lý vé của tôi →', en: 'Manage my tickets →', zh: '管理我的门票 →' },
  // Trang thanh toán demo (/pay)
  payNoToken: { vi: 'Không tìm thấy mã thanh toán. Hãy mở lại QR của đơn vé.', en: 'Payment code not found. Please reopen the QR of your order.', zh: '未找到付款码。请重新打开订单的二维码。' },
  payOkEyebrow: { vi: 'THANH TOÁN MÔ PHỎNG THÀNH CÔNG', en: 'DEMO PAYMENT SUCCESSFUL', zh: '模拟付款成功' },
  payOkTitle: { vi: 'Vé đã sẵn sàng.', en: 'Your ticket is ready.', zh: '门票已就绪。' },
  payOkText: { vi: 'Trạng thái đã cập nhật cho tài khoản của bạn và quản trị viên. Lượt 5 phút bắt đầu khi bạn vào bảo tàng.', en: 'The status has been updated for your account and the administrators. Your 5-minute visit starts when you enter the museum.', zh: '状态已为您的账户和管理员更新。5 分钟的参观在您进入博物馆时开始。' },
  startVisit: { vi: 'Bắt đầu tham quan →', en: 'Start your visit →', zh: '开始参观 →' },
  payFailTitle: { vi: 'Chưa thể thanh toán', en: 'Payment could not be completed', zh: '暂时无法付款' },
  payChecking: { vi: 'Đang xác nhận QR…', en: 'Confirming the QR…', zh: '正在确认二维码…' },
  backToTickets: { vi: 'Về quản lý vé', en: 'Back to my tickets', zh: '返回门票管理' },
  fakePayment: { vi: 'Đây là thanh toán giả. Không có tiền thật được chuyển.', en: 'This is a simulated payment. No real money is transferred.', zh: '这是模拟付款，不会转移真实资金。' },
  // Nút tài khoản nổi trong bảo tàng (MuseumAccount)
  accRunning: { vi: 'Lượt tham quan đang chạy', en: 'Visit in progress', zh: '参观进行中' },
  accPersonal: { vi: 'Tài khoản cá nhân', en: 'Personal account', zh: '个人账户' },
  accClose: { vi: 'Đóng tài khoản', en: 'Close the account menu', zh: '关闭账户菜单' },
  accYours: { vi: 'Tài khoản của bạn', en: 'Your account', zh: '您的账户' },
  // Camera quét QR thanh toán (QrCamera)
  camHttps: { vi: 'Camera cần HTTPS hoặc localhost. Bạn có thể mở link thanh toán mô phỏng thay thế.', en: 'The camera needs HTTPS or localhost. You can open the demo payment link instead.', zh: '相机需要 HTTPS 或 localhost。您可以改为打开模拟付款链接。' },
  camDenied: { vi: 'Bạn chưa cho phép sử dụng camera. Hãy cấp quyền hoặc dùng link thanh toán.', en: 'Camera access was not allowed. Please grant permission or use the payment link.', zh: '您尚未允许使用相机。请授予权限或使用付款链接。' },
  camTitle: { vi: 'Quét QR thanh toán mô phỏng', en: 'Scan the demo payment QR', zh: '扫描模拟付款二维码' },
  camClose: { vi: 'Đóng camera', en: 'Close camera', zh: '关闭相机' },
  camHelp: { vi: 'Đưa mã QR của đơn vé vào khung. Hệ thống tự xác nhận thanh toán giả khi đọc được mã hợp lệ.', en: 'Place the order QR inside the frame. The simulated payment is confirmed automatically once a valid code is read.', zh: '将订单二维码放入框内。读取到有效二维码后，系统会自动确认模拟付款。' },
  camReading: { vi: 'Đã đọc mã · Đang cập nhật đơn vé…', en: 'Code read · Updating your order…', zh: '已读取二维码 · 正在更新订单…' },
  camNote: { vi: 'Không chuyển tiền thật. Camera được tắt khi đóng cửa sổ.', en: 'No real money is transferred. The camera turns off when you close this window.', zh: '不会转移真实资金。关闭窗口时相机将关闭。' },
  // Thiết lập quản trị đầu tiên (AdminSetup)
  setupShort: { vi: 'Mật khẩu cần ít nhất 10 ký tự.', en: 'Password must be at least 10 characters.', zh: '密码至少需要 10 个字符。' },
  setupMismatch: { vi: 'Hai mật khẩu không trùng nhau.', en: 'The two passwords do not match.', zh: '两次输入的密码不一致。' },
  setupNoToken: { vi: 'Hãy mở link thiết lập riêng được tạo trên máy chủ. Trang này không cho phép đăng ký admin công khai.', en: 'Please open the private setup link generated on the server. This page does not allow public admin registration.', zh: '请打开服务器上生成的专用设置链接。此页面不允许公开注册管理员。' },
  setupIntro: { vi: 'Tạo tài khoản quản trị đầu tiên bằng link riêng, dùng một lần. Bạn tự đặt mật khẩu; hệ thống không có mật khẩu admin mặc định.', en: 'Create the first administrator account with a private, single-use link. You choose the password; there is no default admin password.', zh: '使用一次性专用链接创建首个管理员账号。密码由您自行设置，系统没有默认管理员密码。' },
  setupEmail: { vi: 'Email quản trị', en: 'Administrator email', zh: '管理员邮箱' },
  setupPassword: { vi: 'Mật khẩu quản trị', en: 'Administrator password', zh: '管理员密码' },
  setupHint: { vi: 'Mật khẩu từ 10 đến 128 ký tự.', en: 'Password: 10 to 128 characters.', zh: '密码长度为 10 至 128 个字符。' },
  setupConfirm: { vi: 'Nhập lại mật khẩu', en: 'Confirm password', zh: '再次输入密码' },
  setupBusy: { vi: 'Đang tạo…', en: 'Creating…', zh: '正在创建…' },
  setupSubmit: { vi: 'Tạo tài khoản quản trị', en: 'Create administrator account', zh: '创建管理员账号' },
  // Lỗi máy chủ đã biết (dịch theo code hoặc theo thông điệp gốc tiếng Việt)
  errInvalidData: { vi: 'Dữ liệu không hợp lệ.', en: 'The data is not valid.', zh: '数据无效。' },
  errPasswordRange: { vi: 'Mật khẩu cần từ 10 đến 128 ký tự.', en: 'Password must contain 10 to 128 characters.', zh: '密码需要 10 至 128 个字符。' },
  errEmail: { vi: 'Email không hợp lệ. Vui lòng kiểm tra lại.', en: 'The email address is not valid. Please check it again.', zh: '邮箱地址无效，请重新检查。' },
  errDatabase: { vi: 'Không kết nối được MongoDB. Vui lòng thử lại sau.', en: 'Could not connect to the database. Please try again later.', zh: '无法连接数据库，请稍后再试。' },
  errTooMany: { vi: 'Quá nhiều lượt thử. Vui lòng chờ vài phút.', en: 'Too many attempts. Please wait a few minutes.', zh: '尝试次数过多，请稍等几分钟。' },
  errEmailTaken: { vi: 'Email đã đăng ký.', en: 'This email is already registered.', zh: '该邮箱已注册。' },
  errCsrf: { vi: 'Thiếu xác nhận yêu cầu từ ứng dụng.', en: 'The request was not confirmed by the app.', zh: '请求缺少应用确认。' },
  errLogin: { vi: 'Vui lòng đăng nhập.', en: 'Please sign in.', zh: '请先登录。' },
  errAdminOnly: { vi: 'Chức năng dành cho quản trị viên.', en: 'This feature is for administrators only.', zh: '此功能仅限管理员使用。' },
  errCredentials: { vi: 'Email hoặc mật khẩu không đúng.', en: 'Incorrect email or password.', zh: '邮箱或密码不正确。' },
  errLocked: { vi: 'Tài khoản đã bị khóa. Vui lòng liên hệ quản trị.', en: 'This account is locked. Please contact an administrator.', zh: '账号已被锁定，请联系管理员。' },
  errSetupUnavailable: { vi: 'Thiết lập admin đầu tiên không khả dụng.', en: 'First administrator setup is not available.', zh: '首个管理员设置不可用。' },
  errSetupLink: { vi: 'Link thiết lập không hợp lệ, đã dùng hoặc đã hết hạn.', en: 'The setup link is invalid, already used or expired.', zh: '设置链接无效、已使用或已过期。' },
  errTicketNotFound: { vi: 'Không tìm thấy vé.', en: 'Ticket not found.', zh: '未找到门票。' },
  errVisitDateRange: { vi: 'Chọn ngày tham quan trong 90 ngày tới.', en: 'Choose a visit date within the next 90 days.', zh: '请选择未来 90 天内的参观日期。' },
  errTicketChanged: { vi: 'Trạng thái vé đã thay đổi.', en: 'The ticket status has changed.', zh: '门票状态已变更。' },
  errDatePassed: { vi: 'Ngày tham quan đã qua.', en: 'The visit date has passed.', zh: '参观日期已过。' },
  errQrOnlyPaid: { vi: 'Mã QR chỉ có trên vé đã thanh toán và chưa sử dụng.', en: 'A QR code is only available for paid, unused tickets.', zh: '只有已付款且未使用的门票才有二维码。' },
  errQrImage: { vi: 'Không tạo được ảnh QR.', en: 'Could not create the QR image.', zh: '无法生成二维码图片。' },
  errTicketQrInvalid: { vi: 'Mã QR vé không hợp lệ.', en: 'The ticket QR code is not valid.', zh: '门票二维码无效。' },
  errTicketInvalid: { vi: 'Vé không còn hiệu lực.', en: 'The ticket is no longer valid.', zh: '门票已失效。' },
  errTicketUsedOrInvalid: { vi: 'Vé đã sử dụng hoặc không còn hiệu lực.', en: 'The ticket has been used or is no longer valid.', zh: '门票已使用或已失效。' },
  errTicketWrongDay: { vi: 'Vé chỉ có hiệu lực vào ngày đã đặt.', en: 'The ticket is only valid on the booked date.', zh: '门票仅在预订日期有效。' },
  errTicketUsed: { vi: 'Vé đã được sử dụng.', en: 'The ticket has already been used.', zh: '门票已被使用。' },
  errQrUnreadable: { vi: 'Không đọc được ảnh QR.', en: 'Could not read the QR image.', zh: '无法读取二维码图片。' },
  errQrMissing: { vi: 'Ảnh không chứa mã QR vé.', en: 'The image does not contain a ticket QR code.', zh: '图片中没有门票二维码。' },
  errQrTooLarge: { vi: 'Ảnh QR vượt quá 2 MB.', en: 'The QR image is larger than 2 MB.', zh: '二维码图片超过 2 MB。' },
  errNotPaymentQr: { vi: 'Đây không phải QR thanh toán mô phỏng.', en: 'This is not a demo payment QR.', zh: '这不是模拟付款二维码。' },
  errPaymentCode: { vi: 'Mã thanh toán không hợp lệ.', en: 'The payment code is not valid.', zh: '付款码无效。' },
  errPaymentNotFound: { vi: 'Không tìm thấy đơn thanh toán của tài khoản này.', en: 'No payment order was found for this account.', zh: '未找到此账户的付款订单。' },
  errOrderDatePassed: { vi: 'Đơn đã qua ngày tham quan.', en: 'The visit date of this order has passed.', zh: '该订单的参观日期已过。' },
  errOrderNotPending: { vi: 'Đơn không còn chờ thanh toán.', en: 'This order is no longer awaiting payment.', zh: '该订单已不再处于待付款状态。' },
  errPaymentOrigin: { vi: 'Địa chỉ web thanh toán không hợp lệ.', en: 'The payment web address is not valid.', zh: '付款网址无效。' },
  errNeedActiveVisit: { vi: 'Cần lượt tham quan đang có hiệu lực.', en: 'An active visit is required.', zh: '需要正在进行的有效参观。' },
  errJourneyNotFound: { vi: 'Không tìm thấy hành trình của tài khoản này.', en: 'No journey was found for this account.', zh: '未找到此账户的旅程。' },
  errVisitEnded: { vi: 'Lượt tham quan đã kết thúc.', en: 'The visit has ended.', zh: '参观已结束。' },
  errNeedMongo: { vi: 'Chức năng lượt tham quan cần MongoDB.', en: 'Timed visits require the MongoDB database.', zh: '参观计时功能需要 MongoDB 数据库。' },
  errAccountNotFound: { vi: 'Không tìm thấy tài khoản.', en: 'Account not found.', zh: '未找到账户。' },
  errNoLockAdmin: { vi: 'Không khóa tài khoản quản trị trong bản mô phỏng để tránh mất quyền quản lý.', en: 'Administrator accounts cannot be locked in the demo, to avoid losing management access.', zh: '为避免失去管理权限，演示版中不能锁定管理员账号。' },
  errCancelPendingOnly: { vi: 'Chỉ hủy được đơn đang chờ thanh toán; trạng thái đơn đã thay đổi.', en: 'Only orders awaiting payment can be cancelled; the order status has changed.', zh: '只能取消待付款的订单；订单状态已变更。' },
  errPrices: { vi: 'Cần giá nguyên không âm cho đúng 4 loại vé.', en: 'Enter a non-negative whole price for each of the 4 ticket types.', zh: '需要为 4 种门票分别填写非负整数价格。' },
} satisfies Record<string, Copy>;

export type AccountKey = keyof typeof ACCOUNT_COPY;

export function ta(lang: Lang, key: AccountKey, vars?: Vars): string {
  let s: string = ACCOUNT_COPY[key][lang] || ACCOUNT_COPY[key].vi;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.split(`{${k}}`).join(String(v));
  return s;
}

/** Hook dịch theo ngôn ngữ của `LangContext` (trang tài khoản/vé được bọc Provider trong SiteEntry). */
export function useAT() {
  const lang = useLang();
  return (key: AccountKey, vars?: Vars) => ta(lang, key, vars);
}

// ---------- Trang đăng nhập / đăng ký (AuthView) ----------
export const AUTH_COPY = {
  brand: { vi: 'Vĩ tuyến 17', en: '17th Parallel', zh: '十七度线' },
  brandSub: { vi: 'Di sản số', en: 'Digital heritage', zh: '数字遗产' },
  language: { vi: 'Ngôn ngữ', en: 'Language', zh: '语言' },
  adminPortal: { vi: 'Cổng quản trị', en: 'Admin portal', zh: '管理入口' },
  visitorPortal: { vi: 'Dành cho khách tham quan', en: 'For visitors', zh: '游客入口' },
  photo: { vi: 'Toàn cảnh khu di tích đôi bờ Hiền Lương – Bến Hải', en: 'Panorama of the Hien Luong – Ben Hai relic site', zh: '贤良—边海两岸遗址全景' },
  eyebrow: { vi: 'Hiền Lương – Bến Hải', en: 'Hien Luong – Ben Hai', zh: '贤良 — 边海' },
  title1: { vi: 'Một hành trình.', en: 'One journey.', zh: '一段旅程。' },
  title2: { vi: 'Những câu chuyện', en: 'Stories that', zh: '那些故事' },
  title3: { vi: 'còn mãi.', en: 'endure.', zh: '永存。' },
  lead: { vi: 'Khám phá năm khu di tích đôi bờ vĩ tuyến 17, lắng nghe thuyết minh và hỏi đáp cùng hướng dẫn viên ảo.', en: 'Explore the five sites on both banks of the 17th parallel, listen to the narration and ask the virtual guide.', zh: '探索十七度线两岸的五处遗址，收听解说，并向虚拟讲解员提问。' },
  zones: { vi: '5 khu di tích', en: '5 heritage sites', zh: '5 处遗址' },
  zonesSub: { vi: 'Cầu, cột cờ, tượng đài…', en: 'Bridge, flag tower, monument…', zh: '桥、旗台、纪念碑……' },
  narration: { vi: 'Thuyết minh', en: 'Narration', zh: '解说' },
  narrationMini: { vi: 'Thuyết minh vi · en · zh', en: 'Narration vi · en · zh', zh: '解说 vi · en · zh' },
  ticket: { vi: 'Vé điện tử', en: 'E-tickets', zh: '电子门票' },
  perPass: { vi: 'Mỗi lượt 5 phút', en: '5 minutes per visit', zh: '每次参观 5 分钟' },
  caption: { vi: 'Toàn cảnh đôi bờ Hiền Lương – Bến Hải: cầu, cột cờ, nhà trưng bày, tượng đài', en: 'The Hien Luong – Ben Hai banks: bridge, flag tower, exhibition hall, monument', zh: '贤良—边海两岸全景：桥、旗台、展厅、纪念碑' },
  modes: { vi: 'Chọn đăng nhập hoặc tạo tài khoản', en: 'Sign in or create an account', zh: '登录或注册账号' },
  signIn: { vi: 'Đăng nhập', en: 'Sign in', zh: '登录' },
  create: { vi: 'Tạo tài khoản', en: 'Create account', zh: '注册账号' },
  hLogin: { vi: 'Chào mừng trở lại', en: 'Welcome back', zh: '欢迎回来' },
  hRegister: { vi: 'Bắt đầu hành trình', en: 'Begin your journey', zh: '开始您的旅程' },
  hAdmin: { vi: 'Đăng nhập quản trị', en: 'Administrator sign-in', zh: '管理员登录' },
  subLogin: { vi: 'Đăng nhập để xem vé và tiếp tục chuyến tham quan của bạn.', en: 'Sign in to see your tickets and continue your visit.', zh: '登录以查看门票并继续您的参观。' },
  subRegister: { vi: 'Một tài khoản giữ vé, lượt tham quan và hành trình của bạn.', en: 'One account keeps your tickets, visits and journey.', zh: '一个账号保存您的门票、参观次数和旅程。' },
  subAdmin: { vi: 'Quản lý khách hàng, vé và các phiên tham quan.', en: 'Manage visitors, tickets and visit sessions.', zh: '管理游客、门票和参观时段。' },
  email: { vi: 'Email', en: 'Email', zh: '电子邮箱' },
  emailPh: { vi: 'ban@example.com', en: 'you@example.com', zh: 'you@example.com' },
  password: { vi: 'Mật khẩu', en: 'Password', zh: '密码' },
  confirm: { vi: 'Nhập lại mật khẩu', en: 'Confirm password', zh: '再次输入密码' },
  minLength: { vi: 'Ít nhất 10 ký tự', en: 'At least 10 characters', zh: '至少 10 个字符' },
  show: { vi: 'Hiện mật khẩu', en: 'Show password', zh: '显示密码' },
  hide: { vi: 'Ẩn mật khẩu', en: 'Hide password', zh: '隐藏密码' },
  strength: { vi: 'Độ dài mật khẩu', en: 'Password length', zh: '密码长度' },
  noShare: { vi: 'Không chia sẻ mật khẩu với người khác.', en: 'Never share your password with anyone.', zh: '请勿与他人分享密码。' },
  busy: { vi: 'Đang xử lý…', en: 'Processing…', zh: '正在处理…' },
  newHere: { vi: 'Lần đầu đến đây?', en: 'First time here?', zh: '第一次来？' },
  haveAccount: { vi: 'Đã có tài khoản?', en: 'Already have an account?', zh: '已有账号？' },
  demo: { vi: 'Thanh toán và thời lượng vé đang ở chế độ mô phỏng', en: 'Payments and visit durations are in demo mode', zh: '支付和参观时长为演示模式' },
  errShort: { vi: 'Mật khẩu cần ít nhất 10 ký tự.', en: 'Password must be at least 10 characters.', zh: '密码至少需要 10 个字符。' },
  errMismatch: { vi: 'Hai mật khẩu không trùng nhau.', en: 'The two passwords do not match.', zh: '两次输入的密码不一致。' },
  err401: { vi: 'Email hoặc mật khẩu không đúng.', en: 'Incorrect email or password.', zh: '邮箱或密码不正确。' },
  err403: { vi: 'Tài khoản đã bị khóa. Vui lòng liên hệ quản trị.', en: 'This account is locked. Please contact an administrator.', zh: '账号已被锁定，请联系管理员。' },
  err409: { vi: 'Email đã đăng ký.', en: 'This email is already registered.', zh: '该邮箱已注册。' },
  err422: { vi: 'Email hoặc mật khẩu không hợp lệ.', en: 'The email or password is not valid.', zh: '邮箱或密码格式无效。' },
  err429: { vi: 'Quá nhiều lượt thử. Vui lòng chờ vài phút.', en: 'Too many attempts. Please wait a few minutes.', zh: '尝试次数过多，请稍等几分钟。' },
} satisfies Record<string, Copy>;
export type AuthKey = keyof typeof AUTH_COPY;

// ---------- Lỗi máy chủ ----------
/** Lỗi `{"error": {"code"}}` có code (validation_error được tách theo thông điệp). */
const ERROR_CODES: Record<string, AccountKey> = {
  validation_error: 'errInvalidData',
  database_unavailable: 'errDatabase',
  qr_failed: 'errQrImage',
};

/** Thông điệp tiếng Việt của backend (phần lớn là `{"detail"}` không kèm code) → khoá dịch. */
const KNOWN_MESSAGES: Record<string, AccountKey> = {};
for (const key of Object.keys(ACCOUNT_COPY) as AccountKey[]) {
  if (key.startsWith('err')) KNOWN_MESSAGES[ACCOUNT_COPY[key].vi] = key;
}
KNOWN_MESSAGES['Không tạo được QR.'] = 'errQrImage';
KNOWN_MESSAGES['Email không hợp lệ.'] = 'errEmail';

export type ServerProblem = { status?: number; code?: string; message: string };
/** Lỗi hiển thị: khoá dịch phía frontend hoặc lỗi gốc từ máy chủ (dịch lại khi đổi ngôn ngữ). */
export type Problem = { key: AccountKey; vars?: Vars } | ServerProblem;

export function problemOf(err: unknown): ServerProblem {
  if (err instanceof PortalError) return { status: err.status, code: err.code, message: err.message };
  return { message: err instanceof Error ? err.message : String(err) };
}

/** Dịch lỗi máy chủ đã biết sang `lang`; trả undefined nếu không nhận ra (để nơi gọi tự quyết định). */
export function knownServerError(problem: ServerProblem, lang: Lang): string | undefined {
  const byMessage = KNOWN_MESSAGES[problem.message];
  const byCode = problem.code ? ERROR_CODES[problem.code] : undefined;
  // validation_error có nhiều thông điệp con (mật khẩu, email…) nên ưu tiên khớp thông điệp.
  const key = byMessage ?? byCode;
  return key ? ta(lang, key) : undefined;
}

export function problemText(problem: Problem, lang: Lang): string {
  if ('key' in problem) return ta(lang, problem.key, problem.vars);
  // Tiếng Việt giữ nguyên câu chữ máy chủ trả về.
  if (lang === 'vi') return problem.message;
  return knownServerError(problem, lang) ?? problem.message;
}
