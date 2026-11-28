import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Check, Copy, Languages, Maximize, Minimize, MoreHorizontal, Share2, Volume2, VolumeX } from 'lucide-react';
import { setMuted } from './audio';
import { LANGS, useLang, useT, type Lang } from './i18n';
import { useAudio } from './Narration';
import { FONT_STEPS, getFontScale, stepFontScale } from './fontScale';

type Props = {
  fullscreen: boolean;
  sharing: boolean;
  copied: boolean;
  onFullscreen: () => void;
  onShare: () => void;
  onCopy: () => void;
  onLanguage: (lang: Lang) => void;
};

export default function VisitToolbar({ fullscreen, sharing, copied, onFullscreen, onShare, onCopy, onLanguage }: Props) {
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
  const [fontScale, setFontScale] = useState(getFontScale);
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

  return (
    <div className="visit-tools" ref={root}>
      <div className="visit-toolbar" role="group" aria-label={t('tools')}>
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
          <Languages /><span className="lang-long">{locale.label}</span><span className="lang-short" aria-hidden="true">{locale.short}</span>
        </button>
        <button type="button" data-secondary="" onClick={onShare} disabled={sharing} aria-busy={sharing} aria-label={t('share')} title={t('share')}><Share2 /><span>{t('share')}</span></button>
        <button type="button" data-secondary="" onClick={onCopy} data-state={copied ? 'success' : undefined} aria-label={copy} title={copy}>
          {copied ? <Check /> : <Copy />}<span aria-live="polite">{copy}</span>
        </button>
        <button type="button" className="toolbar-more" ref={moreTrigger} onClick={() => setOpenMenu(v => (v === 'more' ? null : 'more'))} onKeyDown={e => {
          if (e.key === 'ArrowDown' && open !== 'more') { e.preventDefault(); e.stopPropagation(); setOpenMenu('more'); }
          if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
        }} aria-haspopup="menu" aria-expanded={open === 'more'} aria-controls={moreId} aria-label={t('moreTools')} title={t('moreTools')}>
          <MoreHorizontal />
        </button>
      </div>
      <div id={moreId} ref={moreMenu} className="toolbar-more-menu" role="menu" aria-label={t('moreTools')} hidden={open !== 'more'} onKeyDown={menuKeys}>
        <button type="button" role="menuitem" className="font-step" tabIndex={-1} disabled={fontScale <= FONT_STEPS[0]}
          aria-label={`${t('fontSmaller')} (${t('fontSize', { x: Math.round(fontScale * 100) })})`} onClick={() => setFontScale(stepFontScale(-1))}>
          <span className="font-glyph" aria-hidden="true">A−</span><span>{t('fontSmaller')}</span>
        </button>
        <button type="button" role="menuitem" className="font-step" tabIndex={-1} disabled={fontScale >= FONT_STEPS[FONT_STEPS.length - 1]}
          aria-label={`${t('fontLarger')} (${t('fontSize', { x: Math.round(fontScale * 100) })})`} onClick={() => setFontScale(stepFontScale(1))}>
          <span className="font-glyph" aria-hidden="true">A+</span><span>{t('fontLarger')}</span>
        </button>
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
