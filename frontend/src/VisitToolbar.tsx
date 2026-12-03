import { useEffect, useId, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { Check, Copy, Headphones, Languages, Map as MapIcon, Maximize, Minimize, MoreHorizontal, Pause, Share2, Volume2, VolumeX } from 'lucide-react';
import { setMuted } from './audio';
import { LANGS, useLang, useT, type Lang } from './i18n';
import { useAudio } from './Narration';

type Props = {
  fullscreen: boolean;
  sharing: boolean;
  copied: boolean;
  onFullscreen: () => void;
  onShare: () => void;
  onCopy: () => void;
  onLanguage: (lang: Lang) => void;
  /** `round`: hàng nút tròn có nhãn nhỏ bên dưới (trang khu dạng trợ lý ảo toàn màn hình). */
  variant?: 'bar' | 'round';
  /** Chỉ dùng với `round`: về bản đồ, phát/dừng thuyết minh của khu, và phần tử đặt cuối hàng (nút tài khoản). */
  onMap?: () => void;
  onListen?: () => void;
  listening?: boolean;
  extra?: ReactNode;
  /** Chỉ dùng với `round`: nhãn của nút `onMap` (mặc định "Bản đồ" / "Quay lại bản đồ"). */
  mapLabel?: { short: string; long: string };
};

export default function VisitToolbar({ fullscreen, sharing, copied, onFullscreen, onShare, onCopy, onLanguage, variant = 'bar', onMap, onListen, listening = false, extra, mapLabel }: Props) {
  const lang = useLang();
  const t = useT();
  const { muted } = useAudio();
  // một menu mở tại một thời điểm: ngôn ngữ, hoặc "⋯" (các công cụ phụ, chỉ hiện trên điện thoại)
  const [open, setOpenMenu] = useState<'lang' | 'more' | null>(null);
  const menuId = useId();
  const moreId = useId();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const moreTrigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const moreMenu = useRef<HTMLDivElement>(null);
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
    else menuButtons(moreMenu.current)[0]?.focus();
    const outside = (event: PointerEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setOpenMenu(null);
    };
    window.addEventListener('pointerdown', outside);
    return () => window.removeEventListener('pointerdown', outside);
  }, [open]);

  const close = () => { (open === 'more' ? moreTrigger : trigger).current?.focus(); setOpenMenu(null); };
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

  const round = variant === 'round';
  const listenLabel = t(listening ? 'pause' : 'listenZone');
  const mapLong = mapLabel?.long ?? t('backMap');
  const mapShort = mapLabel?.short ?? t('toolMap');
  const langButton = (content: ReactNode) => (
    <button type="button" className="toolbar-lang" ref={trigger} onClick={() => setOpenMenu(v => (v === 'lang' ? null : 'lang'))} onKeyDown={e => {
      if (e.key === 'ArrowDown' && open !== 'lang') { e.preventDefault(); e.stopPropagation(); setOpenMenu('lang'); }
      if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
    }} aria-haspopup="menu" aria-expanded={open === 'lang'} aria-controls={menuId} aria-label={`${t('language')}: ${locale.label}`} title={t('language')}>
      {content}
    </button>
  );
  const moreButton = (
    <button type="button" className="toolbar-more" ref={moreTrigger} onClick={() => setOpenMenu(v => (v === 'more' ? null : 'more'))} onKeyDown={e => {
      if (e.key === 'ArrowDown' && open !== 'more') { e.preventDefault(); e.stopPropagation(); setOpenMenu('more'); }
      if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
    }} aria-haspopup="menu" aria-expanded={open === 'more'} aria-controls={moreId} aria-label={t('moreTools')} title={t('moreTools')}>
      <MoreHorizontal />
    </button>
  );

  return (
    <div className={`visit-tools${round ? ' round-tools' : ''}`} ref={root}>
      {round ? (
        <div className="round-toolbar" role="group" aria-label={t('tools')}>
          {langButton(<><span className="round-face lang-face" aria-hidden="true">{locale.short}</span><small aria-hidden="true">{t('language')}</small></>)}
          {onMap && <button type="button" data-secondary="" onClick={onMap} aria-label={mapLong} title={mapLong}>
            <span className="round-face"><MapIcon aria-hidden="true" /></span><small aria-hidden="true">{mapShort}</small></button>}
          {onListen && <button type="button" data-secondary="" onClick={onListen} aria-pressed={listening} aria-label={listenLabel} title={listenLabel}>
            <span className="round-face">{listening ? <Pause aria-hidden="true" /> : <Headphones aria-hidden="true" />}</span><small aria-hidden="true">{t('toolListen')}</small></button>}
          <button type="button" data-secondary="" onClick={onFullscreen} aria-pressed={fullscreen} aria-label={screen} title={screen}>
            <span className="round-face">{fullscreen ? <Minimize aria-hidden="true" /> : <Maximize aria-hidden="true" />}</span><small aria-hidden="true">{t('toolZoom')}</small></button>
          <button type="button" data-secondary="" onClick={() => setMuted(!muted)} aria-pressed={!muted} data-state={muted ? 'off' : 'on'} aria-label={sound} title={sound}>
            <span className="round-face">{muted ? <VolumeX aria-hidden="true" /> : <Volume2 aria-hidden="true" />}</span><small aria-hidden="true">{t('toolSound')}</small></button>
          <button type="button" data-secondary="" onClick={onShare} disabled={sharing} aria-busy={sharing} aria-label={t('share')} title={t('share')}>
            <span className="round-face"><Share2 aria-hidden="true" /></span><small aria-hidden="true">{t('share')}</small></button>
          {moreButton}
          {extra}
        </div>
      ) : (
      <div className="visit-toolbar" role="group" aria-label={t('tools')}>
        <button type="button" data-secondary="" onClick={() => setMuted(!muted)} aria-pressed={!muted} data-state={muted ? 'off' : 'on'} aria-label={sound} title={sound}>
          {muted ? <VolumeX /> : <Volume2 />}<span>{sound}</span>
        </button>
        <button type="button" data-secondary="" onClick={onFullscreen} aria-pressed={fullscreen} aria-label={screen} title={screen}>
          {fullscreen ? <Minimize /> : <Maximize />}<span>{screen}</span>
        </button>
        {langButton(<><Languages /><span className="lang-long">{locale.label}</span><span className="lang-short" aria-hidden="true">{locale.short}</span></>)}
        <button type="button" data-secondary="" onClick={onShare} disabled={sharing} aria-busy={sharing} aria-label={t('share')} title={t('share')}><Share2 /><span>{t('share')}</span></button>
        <button type="button" data-secondary="" onClick={onCopy} data-state={copied ? 'success' : undefined} aria-label={copy} title={copy}>
          {copied ? <Check /> : <Copy />}<span aria-live="polite">{copy}</span>
        </button>
        {moreButton}
      </div>
      )}
      {!round && extra}
      <div id={moreId} ref={moreMenu} className="toolbar-more-menu" role="menu" aria-label={t('moreTools')} hidden={open !== 'more'} onKeyDown={menuKeys}>
        {round && onMap && <button type="button" role="menuitem" tabIndex={-1} onClick={() => { close(); onMap(); }}>
          <MapIcon aria-hidden="true" /><span>{mapLong}</span>
        </button>}
        {round && onListen && <button type="button" role="menuitemcheckbox" aria-checked={listening} tabIndex={-1} onClick={() => { close(); onListen(); }}>
          {listening ? <Pause aria-hidden="true" /> : <Headphones aria-hidden="true" />}<span>{listenLabel}</span>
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
