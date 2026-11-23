import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Check, Copy, Languages, Maximize, Minimize, Share2, Volume2, VolumeX } from 'lucide-react';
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
};

export default function VisitToolbar({ fullscreen, sharing, copied, onFullscreen, onShare, onCopy, onLanguage }: Props) {
  const lang = useLang();
  const t = useT();
  const { muted } = useAudio();
  const [open, setOpen] = useState(false);
  const menuId = useId();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const locale = LANGS.find(l => l.id === lang)!;
  const sound = t(muted ? 'soundOff' : 'soundOn');
  const screen = t(fullscreen ? 'exitFullscreen' : 'fullscreen');
  const copy = t(copied ? 'copied' : 'copy');

  useEffect(() => {
    if (!open) return;
    menu.current?.querySelector<HTMLButtonElement>('[aria-checked="true"]')?.focus();
    const outside = (event: PointerEvent) => {
      if (event.target instanceof Node && !root.current?.contains(event.target)) setOpen(false);
    };
    window.addEventListener('pointerdown', outside);
    return () => window.removeEventListener('pointerdown', outside);
  }, [open]);

  const close = () => { setOpen(false); trigger.current?.focus(); };
  const menuKeys = (event: KeyboardEvent) => {
    if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End', 'Escape', 'Tab'].includes(event.key)) return;
    if (event.key === 'Tab') { close(); return; }
    event.preventDefault();
    event.stopPropagation();
    if (event.key === 'Escape') { close(); return; }
    const options = [...(menu.current?.querySelectorAll<HTMLButtonElement>('button') ?? [])];
    const index = options.indexOf(document.activeElement as HTMLButtonElement);
    const step = event.key === 'ArrowDown' || event.key === 'ArrowRight' ? 1 : -1;
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? options.length - 1 : (index + step + options.length) % options.length;
    options[next]?.focus();
  };

  return (
    <div className="visit-tools" ref={root}>
      <div className="visit-toolbar" role="group" aria-label={t('tools')}>
        <button type="button" onClick={() => setMuted(!muted)} aria-pressed={!muted} data-state={muted ? 'off' : 'on'} aria-label={sound} title={sound}>
          {muted ? <VolumeX /> : <Volume2 />}<span>{sound}</span>
        </button>
        <button type="button" onClick={onFullscreen} aria-pressed={fullscreen} aria-label={screen} title={screen}>
          {fullscreen ? <Minimize /> : <Maximize />}<span>{screen}</span>
        </button>
        <button type="button" ref={trigger} onClick={() => setOpen(v => !v)} onKeyDown={e => {
          if (e.key === 'ArrowDown' && !open) { e.preventDefault(); e.stopPropagation(); setOpen(true); }
          if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
        }} aria-haspopup="menu" aria-expanded={open} aria-controls={menuId} aria-label={`${t('language')}: ${locale.label}`} title={t('language')}>
          <Languages /><span>{locale.label}</span>
        </button>
        <button type="button" onClick={onShare} disabled={sharing} aria-busy={sharing} aria-label={t('share')} title={t('share')}><Share2 /><span>{t('share')}</span></button>
        <button type="button" onClick={onCopy} data-state={copied ? 'success' : undefined} aria-label={copy} title={copy}>
          {copied ? <Check /> : <Copy />}<span aria-live="polite">{copy}</span>
        </button>
      </div>
      <div id={menuId} ref={menu} className="toolbar-language-menu" role="menu" aria-label={t('language')} hidden={!open} onKeyDown={menuKeys}>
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
