import { useContext, useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Check, ChevronDown, Copy, Languages, Maximize, Minimize, MoreHorizontal, Share2, Speech, UserRound, Volume2, VolumeX } from 'lucide-react';
import { setMuted } from './audio';
import { LANGS, useLang, useT, type Lang } from './i18n';
import { useAudio } from './Narration';
import { AccountContext, AccountPanel, accountName } from './MuseumAccount';

type Props = {
  fullscreen: boolean;
  sharing: boolean;
  copied: boolean;
  onFullscreen: () => void;
  onShare: () => void;
  onCopy: () => void;
  onLanguage: (lang: Lang) => void;
  /** Tự đọc câu trả lời của trợ lý (không truyền thì không hiện nút). */
  autoRead?: boolean;
  onAutoRead?: () => void;
  /** Trong các khu vực: avatar mở bảng tài khoản và đồng hồ lượt (bản đồ có thẻ tài khoản riêng). */
  showAccount?: boolean;
  /** Bản đồ tổng quan: avatar kèm tên tài khoản và trạng thái lượt. */
  accountDetail?: boolean;
};

export default function VisitToolbar({ fullscreen, sharing, copied, onFullscreen, onShare, onCopy, onLanguage, autoRead = false, onAutoRead, showAccount = false, accountDetail = false }: Props) {
  const lang = useLang();
  const t = useT();
  const { muted } = useAudio();
  // một menu mở tại một thời điểm: ngôn ngữ, hoặc "⋯" (các công cụ phụ, chỉ hiện trên điện thoại)
  const [open, setOpenMenu] = useState<'lang' | 'more' | 'account' | null>(null);
  const info = useContext(AccountContext);
  const account = showAccount && info?.access.account ? info : null;
  const menuId = useId();
  const moreId = useId();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const moreTrigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const moreMenu = useRef<HTMLDivElement>(null);
  const accountTrigger = useRef<HTMLButtonElement>(null);
  const accountBox = useRef<HTMLDivElement>(null);
  const locale = LANGS.find(l => l.id === lang)!;
  const sound = t(muted ? 'soundOff' : 'soundOn');
  const screen = t(fullscreen ? 'exitFullscreen' : 'fullscreen');
  const copy = t(copied ? 'copied' : 'copy');
  // các nút đang hiện (desktop ẩn mục trùng với thanh công cụ); jsdom không có layout thì lấy tất cả
  const menuButtons = (box: HTMLDivElement | null) => {
    const all = [...(box?.querySelectorAll<HTMLButtonElement>('button:not(:disabled)') ?? [])];
    const shown = all.filter(b => b.getClientRects().length > 0);
    return shown.length ? shown : all;
  };

  useEffect(() => {
    if (!open) return;
    if (open === 'lang') menu.current?.querySelector<HTMLButtonElement>('[aria-checked="true"]')?.focus();
    else if (open === 'more') menuButtons(moreMenu.current)[0]?.focus();
    else accountBox.current?.querySelector<HTMLElement>('button')?.focus();
    const outside = (event: PointerEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setOpenMenu(null);
    };
    window.addEventListener('pointerdown', outside);
    return () => window.removeEventListener('pointerdown', outside);
  }, [open]);

  const close = () => {
    const opener = open === 'account' ? (accountTrigger.current?.getClientRects().length ? accountTrigger : moreTrigger) : open === 'more' ? moreTrigger : trigger;
    opener.current?.focus();
    setOpenMenu(null);
  };
  const menuKeys = (event: KeyboardEvent) => {
    if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End', 'Escape', 'Tab'].includes(event.key)) return;
    if (event.key === 'Tab') { close(); return; }
    event.preventDefault();
    event.stopPropagation();
    if (event.key === 'Escape') { close(); return; }
    const options = menuButtons((open === 'more' ? moreMenu : menu).current);
    const index = options.indexOf(document.activeElement as HTMLButtonElement);
    const step = event.key === 'ArrowDown' || event.key === 'ArrowRight' ? 1 : -1;
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? options.length - 1 : (index + step + options.length) % options.length;
    options[next]?.focus();
  };

  return (
    <div className="visit-tools" ref={root}>
      <div className="visit-toolbar" role="group" aria-label={t('tools')}>
        {onAutoRead && <button type="button" data-secondary="" className="toolbar-autoread" onClick={onAutoRead} aria-pressed={autoRead} data-state={autoRead ? 'on' : 'off'} aria-label={t('autoRead')} title={t('autoRead')}>
          <Speech /><span>{t('autoRead')}</span>
        </button>}
        <button type="button" data-secondary="" onClick={() => setMuted(!muted)} aria-pressed={!muted} data-state={muted ? 'off' : 'on'} aria-label={sound} title={sound}>
          {muted ? <VolumeX /> : <Volume2 />}<span>{sound}</span>
        </button>
        <button type="button" data-secondary="" onClick={onFullscreen} aria-pressed={fullscreen} aria-label={screen} title={screen}>
          {fullscreen ? <Minimize /> : <Maximize />}<span>{screen}</span>
        </button>
        <button type="button" className="toolbar-lang" ref={trigger} onClick={() => setOpenMenu(v => (v === 'lang' ? null : 'lang'))} onKeyDown={e => {
          if (e.key === 'ArrowDown' && open !== 'lang') { e.preventDefault(); e.stopPropagation(); setOpenMenu('lang'); }
          if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
        }} aria-haspopup="menu" aria-expanded={open === 'lang'} aria-controls={menuId} aria-label={`${t('language')}: ${locale.label}`} title={t('language')}>
          <Languages /><span className="lang-long">{locale.label}</span><span className="lang-short" aria-hidden="true">{locale.short}</span><ChevronDown className="lang-caret" aria-hidden="true" />
        </button>
        <button type="button" data-secondary="" onClick={onShare} disabled={sharing} aria-busy={sharing} aria-label={t('share')} title={t('share')}><Share2 /><span>{t('share')}</span></button>
        <button type="button" data-secondary="" className="toolbar-copy" onClick={onCopy} data-state={copied ? 'success' : undefined} aria-label={copy} title={copy}>
          {copied ? <Check /> : <Copy />}<span aria-live="polite">{copy}</span>
        </button>
        <button type="button" className="toolbar-more" ref={moreTrigger} onClick={() => setOpenMenu(v => (v === 'more' ? null : 'more'))} onKeyDown={e => {
          if (e.key === 'ArrowDown' && open !== 'more') { e.preventDefault(); e.stopPropagation(); setOpenMenu('more'); }
          if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
        }} aria-haspopup="menu" aria-expanded={open === 'more'} aria-controls={moreId} aria-label={t('moreTools')} title={t('moreTools')}>
          <MoreHorizontal />
        </button>
        {account && (
          <button type="button" className={`avatar${accountDetail ? ' has-detail' : ''}`} data-secondary="" ref={accountTrigger} onClick={() => setOpenMenu(v => (v === 'account' ? null : 'account'))}
            aria-haspopup="dialog" aria-expanded={open === 'account'} aria-label={`${t('account')}: ${accountName(account.access)} (${t(account.access.account?.role === 'admin' ? 'roleAdmin' : 'roleVisitor')})`} title={t('account')}>
            <span aria-hidden="true">{[...accountName(account.access)][0]?.toLocaleUpperCase()}</span>{account.access.active && <i aria-hidden="true" />}
            {accountDetail && <span className="avatar-detail" aria-hidden="true"><b>{accountName(account.access)}</b><small data-role={account.access.account?.role}>{t(account.access.account?.role === 'admin' ? 'roleAdmin' : 'roleVisitor')}</small></span>}
          </button>
        )}
      </div>
      {account && open === 'account' && (
        <div ref={accountBox} className="toolbar-account" onKeyDown={e => { if (e.key === 'Escape') { e.stopPropagation(); close(); } }}>
          <AccountPanel {...account} onClose={close} />
        </div>
      )}
      <div id={moreId} ref={moreMenu} className="toolbar-more-menu" role="menu" aria-label={t('moreTools')} hidden={open !== 'more'} onKeyDown={menuKeys}>
        {onAutoRead && <button type="button" role="menuitemcheckbox" data-dup="" aria-checked={autoRead} tabIndex={-1} onClick={() => { close(); onAutoRead(); }}>
          <Speech aria-hidden="true" /><span>{t('autoRead')}</span>
        </button>}
        <button type="button" role="menuitemcheckbox" data-dup="" aria-checked={!muted} tabIndex={-1} onClick={() => { close(); setMuted(!muted); }}>
          {muted ? <VolumeX aria-hidden="true" /> : <Volume2 aria-hidden="true" />}<span>{sound}</span>
        </button>
        <button type="button" role="menuitemcheckbox" data-dup="" aria-checked={fullscreen} tabIndex={-1} onClick={() => { close(); onFullscreen(); }}>
          {fullscreen ? <Minimize aria-hidden="true" /> : <Maximize aria-hidden="true" />}<span>{screen}</span>
        </button>
        <button type="button" role="menuitem" data-dup="" tabIndex={-1} disabled={sharing} onClick={() => { close(); onShare(); }}>
          <Share2 aria-hidden="true" /><span>{t('share')}</span>
        </button>
        <button type="button" role="menuitem" data-dup="" tabIndex={-1} onClick={() => { close(); onCopy(); }}>
          <Copy aria-hidden="true" /><span>{t('copy')}</span>
        </button>
        {account && <button type="button" role="menuitem" data-dup="" tabIndex={-1} onClick={() => setOpenMenu('account')}>
          <UserRound aria-hidden="true" /><span>{t('account')}</span>
        </button>}
      </div>
      <div id={menuId} ref={menu} className="toolbar-language-menu" role="menu" aria-label={t('language')} hidden={open !== 'lang'} onKeyDown={menuKeys}>
        {LANGS.map(l => (
          <button type="button" key={l.id} role="menuitemradio" aria-checked={l.id === lang} tabIndex={-1}
            onClick={() => { close(); onLanguage(l.id); }}>
            <span>{l.label}</span>{l.id === lang && <Check size={16} aria-hidden="true" />}
          </button>
        ))}
      </div>
    </div>
  );
}
