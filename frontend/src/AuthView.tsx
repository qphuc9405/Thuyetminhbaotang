import { useEffect, useState, type FormEvent, type ReactNode } from 'react';
import { ArrowRight, AudioLines, Camera, Check, Clock, Eye, EyeOff, Globe, Info, Landmark, LockKeyhole, Mail, MapPin, ShieldCheck, Ticket } from 'lucide-react';
import { portal, PortalError } from './visitPortalApi';
import { go, safeNext } from './navigation';
import { LANGS, type Lang } from './i18n';
import './auth.css';

type Copy = Record<Lang, string>;
const C = {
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
  perPass: { vi: 'Mỗi lượt 5 phút', en: '5 minutes per pass', zh: '每次 5 分钟' },
  caption: { vi: 'Toàn cảnh đôi bờ Hiền Lương – Bến Hải: cầu, cột cờ, nhà trưng bày, tượng đài', en: 'The Hien Luong – Ben Hai banks: bridge, flag tower, exhibition hall, monument', zh: '贤良—边海两岸全景：桥、旗台、展厅、纪念碑' },
  modes: { vi: 'Chọn đăng nhập hoặc tạo tài khoản', en: 'Sign in or create an account', zh: '登录或注册账号' },
  signIn: { vi: 'Đăng nhập', en: 'Sign in', zh: '登录' },
  create: { vi: 'Tạo tài khoản', en: 'Create account', zh: '注册账号' },
  hLogin: { vi: 'Chào mừng trở lại', en: 'Welcome back', zh: '欢迎回来' },
  hRegister: { vi: 'Bắt đầu hành trình', en: 'Begin your journey', zh: '开始您的旅程' },
  hAdmin: { vi: 'Đăng nhập quản trị', en: 'Administrator sign-in', zh: '管理员登录' },
  subLogin: { vi: 'Đăng nhập để xem vé và tiếp tục chuyến tham quan của bạn.', en: 'Sign in to see your tickets and continue your visit.', zh: '登录以查看门票并继续您的参观。' },
  subRegister: { vi: 'Một tài khoản giữ vé, lượt tham quan và hành trình của bạn.', en: 'One account keeps your tickets, passes and journey.', zh: '一个账号保存您的门票、参观次数和旅程。' },
  subAdmin: { vi: 'Quản lý khách hàng, vé và các phiên tham quan.', en: 'Manage visitors, tickets and visit sessions.', zh: '管理游客、门票和参观时段。' },
  email: { vi: 'Email', en: 'Email', zh: '电子邮箱' },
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
  demo: { vi: 'Thanh toán và thời lượng vé đang ở chế độ mô phỏng', en: 'Payments and pass durations are in demo mode', zh: '支付和门票时长为演示模式' },
  errShort: { vi: 'Mật khẩu cần ít nhất 10 ký tự.', en: 'Password must be at least 10 characters.', zh: '密码至少需要 10 个字符。' },
  errMismatch: { vi: 'Hai mật khẩu không trùng nhau.', en: 'The two passwords do not match.', zh: '两次输入的密码不一致。' },
  err401: { vi: 'Email hoặc mật khẩu không đúng.', en: 'Incorrect email or password.', zh: '邮箱或密码不正确。' },
  err403: { vi: 'Tài khoản đã bị khóa. Vui lòng liên hệ quản trị.', en: 'This account is locked. Please contact an administrator.', zh: '账号已被锁定，请联系管理员。' },
  err409: { vi: 'Email đã đăng ký.', en: 'This email is already registered.', zh: '该邮箱已注册。' },
  err422: { vi: 'Email hoặc mật khẩu không hợp lệ.', en: 'The email or password is not valid.', zh: '邮箱或密码格式无效。' },
  err429: { vi: 'Quá nhiều lượt thử. Vui lòng chờ vài phút.', en: 'Too many attempts. Please wait a few minutes.', zh: '尝试次数过多，请稍等几分钟。' },
} satisfies Record<string, Copy>;
type CopyKey = keyof typeof C;
/** Lỗi lưu dạng khóa (dịch lại khi đổi ngôn ngữ) hoặc thông điệp gốc từ máy chủ. */
type AuthError = { key: CopyKey } | { raw: string; status?: number };
const SERVER_ERRORS: Partial<Record<number, CopyKey>> = { 401: 'err401', 403: 'err403', 409: 'err409', 422: 'err422', 429: 'err429' };

function storedLang(): Lang {
  try { const v = localStorage.getItem('tm-lang'); if (v === 'vi' || v === 'en' || v === 'zh') return v; } catch { /* storage có thể bị chặn */ }
  return 'vi';
}
const STRENGTH_STEPS = [3, 6, 10, 14];

export default function AuthView({ register = false, admin = false }: { register?: boolean; admin?: boolean }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<AuthError | null>(null);
  const [lang, setLang] = useState<Lang>(storedLang);
  const [reveal, setReveal] = useState(false);
  const [length, setLength] = useState(0);
  const t = (key: CopyKey) => C[key][lang];
  const next = safeNext(new URLSearchParams(window.location.search).get('next'));
  const isRegister = register && !admin;
  useEffect(() => { const root = document.documentElement; const before = root.lang; root.lang = lang; return () => { root.lang = before; }; }, [lang]);
  const chooseLang = (value: Lang) => { setLang(value); try { localStorage.setItem('tm-lang', value); } catch { /* tùy chọn */ } };
  const errorText = (e: AuthError) => {
    if ('key' in e) return t(e.key);
    // Tiếng Việt giữ nguyên thông điệp máy chủ; ngôn ngữ khác dịch theo mã trạng thái đã biết.
    const known = e.status === undefined ? undefined : SERVER_ERRORS[e.status];
    return lang !== 'vi' && known ? t(known) : e.raw;
  };
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const form = new FormData(e.currentTarget);
    const password = String(form.get('password') || '');
    if (password.length < 10) { setError({ key: 'errShort' }); return; }
    if (register && password !== form.get('confirm')) { setError({ key: 'errMismatch' }); return; }
    setBusy(true); setError(null);
    try {
      await portal(register ? '/account/register' : '/account/login', 'POST', { email: String(form.get('email') || '').trim(), password });
      go(admin ? '/admin' : next);
    } catch (err) { setError({ raw: (err as Error).message, status: err instanceof PortalError ? err.status : undefined }); setBusy(false); }
  };
  const nextQuery = `?next=${encodeURIComponent(next)}`;
  const strength = STRENGTH_STEPS.filter(step => length >= step).length;
  const EyeIcon = reveal ? EyeOff : Eye;

  return <main className="auth-scene" lang={lang}>
    <div className="auth-photo" role="img" aria-label={t('photo')} />
    <div className="auth-veil" aria-hidden="true" />

    <header className="auth-topbar">
      <a className="auth-brand" href="/tickets"><span className="auth-mark"><Landmark /></span><span><strong>{t('brand')}</strong><small>{t('brandSub')}</small></span></a>
      <div className="auth-actions">
        <div className="auth-chip auth-lang" role="group" aria-label={t('language')}>
          <Globe aria-hidden="true" />
          {LANGS.map(l => <button key={l.id} type="button" lang={l.id} aria-pressed={lang === l.id} aria-label={l.label} title={l.label} onClick={() => chooseLang(l.id)}>{l.short}</button>)}
        </div>
        <a className="auth-chip auth-admin-link" href={admin ? '/login' : '/admin'} aria-label={admin ? t('visitorPortal') : t('adminPortal')}>
          <ShieldCheck aria-hidden="true" /><span className="auth-chip-text">{admin ? t('visitorPortal') : t('adminPortal')}</span>
        </a>
      </div>
    </header>

    <section className="auth-story">
      <span className="auth-eyebrow">{t('eyebrow')}</span>
      <h1>{t('title1')}<br className="auth-br" /> {t('title2')}<br className="auth-br" /> <em>{t('title3')}</em></h1>
      <p className="auth-lead">{t('lead')}</p>
      <div className="auth-facts">
        <Fact icon={<MapPin />} title={t('zones')} text={t('zonesSub')} />
        <Fact icon={<AudioLines />} title={t('narration')} text="Tiếng Việt · English · 中文" />
        <Fact icon={<Ticket />} title={t('ticket')} text={t('perPass')} />
      </div>
      <p className="auth-caption"><Camera aria-hidden="true" />{t('caption')}</p>
    </section>

    <section className="auth-form-side">
      <div className="auth-column">
        <div className="auth-card">
          {!admin && <nav className={`auth-tabs${isRegister ? ' is-register' : ''}`} aria-label={t('modes')}>
            <span className="auth-tab-pill" aria-hidden="true" />
            <a href={`/login${nextQuery}`} aria-current={isRegister ? undefined : 'page'}>{t('signIn')}</a>
            <a href={`/register${nextQuery}`} aria-current={isRegister ? 'page' : undefined}>{t('create')}</a>
          </nav>}
          <h2>{admin ? t('hAdmin') : isRegister ? t('hRegister') : t('hLogin')}</h2>
          <p className="auth-sub">{admin ? t('subAdmin') : isRegister ? t('subRegister') : t('subLogin')}</p>
          {error && <p className="ws-error" role="alert">{errorText(error)}</p>}
          <form onSubmit={submit} className="auth-form">
            <div className="auth-field">
              <div className="auth-label"><label htmlFor="auth-email">{t('email')}</label></div>
              <div className="auth-input"><Mail aria-hidden="true" /><input id="auth-email" name="email" type="email" autoComplete="email" required maxLength={254} placeholder="ban@example.com" /></div>
            </div>
            <div className="auth-field">
              <div className="auth-label"><label htmlFor="auth-password">{t('password')}</label>{register && <small id="auth-password-hint">{t('minLength')}</small>}</div>
              <div className="auth-input"><LockKeyhole aria-hidden="true" />
                <input id="auth-password" name="password" type={reveal ? 'text' : 'password'} autoComplete={register ? 'new-password' : 'current-password'} required minLength={10} maxLength={128}
                  aria-describedby={register ? 'auth-password-hint' : 'auth-password-note'} onChange={e => setLength(e.target.value.length)} />
                <button type="button" className="auth-eye" aria-label={reveal ? t('hide') : t('show')} aria-pressed={reveal} onClick={() => setReveal(v => !v)}><EyeIcon aria-hidden="true" /></button>
              </div>
              {register && <div className="auth-strength" role="meter" aria-label={t('strength')} aria-valuemin={0} aria-valuemax={4} aria-valuenow={strength}>
                {STRENGTH_STEPS.map((step, i) => <i key={step} className={i < strength ? 'ok' : undefined} />)}
              </div>}
            </div>
            {register && <div className="auth-field">
              <div className="auth-label"><label htmlFor="auth-confirm">{t('confirm')}</label></div>
              <div className="auth-input"><Check aria-hidden="true" /><input id="auth-confirm" name="confirm" type={reveal ? 'text' : 'password'} autoComplete="new-password" required minLength={10} maxLength={128} /></div>
            </div>}
            {!register && <p className="auth-hint" id="auth-password-note"><Info aria-hidden="true" />{t('noShare')}</p>}
            <button className="auth-submit" disabled={busy}>{busy ? t('busy') : isRegister ? t('create') : t('signIn')}<ArrowRight size={18} aria-hidden="true" /></button>
          </form>
          {!admin && <p className="auth-switch">{isRegister ? t('haveAccount') : t('newHere')} <a href={`${isRegister ? '/login' : '/register'}${nextQuery}`}>{isRegister ? t('signIn') : t('create')}</a></p>}
          <div className="auth-divider" />
          <p className="auth-demo"><ShieldCheck aria-hidden="true" />{t('demo')}</p>
        </div>
        <div className="auth-mini-facts">
          <span><MapPin aria-hidden="true" />{t('zones')}</span>
          <span><AudioLines aria-hidden="true" />{t('narrationMini')}</span>
          <span><Clock aria-hidden="true" />{t('perPass')}</span>
        </div>
      </div>
    </section>
  </main>;
}

function Fact({ icon, title, text }: { icon: ReactNode; title: string; text: string }) {
  return <div className="auth-fact"><span className="auth-fact-icon" aria-hidden="true">{icon}</span><div><strong>{title}</strong><span>{text}</span></div></div>;
}
