import { useLayoutEffect, useRef, type KeyboardEvent, type ReactNode } from 'react';
import { createPortal } from 'react-dom';

export default function VisitDialog({ title, className, onClose, onKeyDown, children }: {
  title: string; className: string; onClose: () => void; onKeyDown?: (event: KeyboardEvent<HTMLDialogElement>) => void; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    const opener = document.activeElement;
    if (dialog.showModal) dialog.showModal();
    else dialog.setAttribute('open', '');
    return () => {
      if (dialog.close) dialog.close();
      else dialog.removeAttribute('open');
      if (opener instanceof HTMLElement && opener.isConnected) opener.focus({ preventScroll: true });
    };
  }, []);
  useLayoutEffect(() => {
    ref.current?.querySelector<HTMLElement>('[data-dialog-focus]')?.focus();
  }, [title]);

  return createPortal(
    <dialog ref={ref} className={className} aria-modal="true" aria-label={title}
      onCancel={e => { e.preventDefault(); onClose(); }}
      onKeyDown={e => {
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); onClose(); }
        else onKeyDown?.(e);
      }}
      onClick={e => {
        if (e.target !== e.currentTarget) return;
        const { left, right, top, bottom } = e.currentTarget.getBoundingClientRect();
        if (e.clientX < left || e.clientX > right || e.clientY < top || e.clientY > bottom) onClose();
      }}>
      {children}
    </dialog>,
    document.body,
  );
}
