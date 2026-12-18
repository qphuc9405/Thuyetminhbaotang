import { useId, type ReactNode } from 'react';

export type TabItem<T extends string> = { id: T; label: ReactNode; icon?: ReactNode };

/** id dùng để nối tab với vùng nội dung (aria-controls / aria-labelledby). */
export function useTabs() {
  const base = useId();
  return { tabId: (id: string) => `${base}-${id}`, panelId: `${base}-panel` };
}

/** Thanh tab dùng chung cho mọi trang: một khung nền, tab đang chọn màu đồng; mũi tên, Home, End để chuyển. */
export default function Tabs<T extends string>({ items, value, onChange, label, ids, className = '' }: {
  items: TabItem<T>[]; value: T; onChange: (id: T) => void; label: string; ids: ReturnType<typeof useTabs>; className?: string;
}) {
  return (
    <div className={`tabs ${className}`} role="tablist" aria-label={label} onKeyDown={e => {
      const offset = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!offset && e.key !== 'Home' && e.key !== 'End') return;
      e.preventDefault();
      const current = items.findIndex(item => item.id === value);
      const index = e.key === 'Home' ? 0 : e.key === 'End' ? items.length - 1 : (current + offset + items.length) % items.length;
      onChange(items[index].id);
      e.currentTarget.querySelectorAll<HTMLButtonElement>('[role="tab"]')[index]?.focus();
    }}>
      {items.map(item => (
        <button type="button" role="tab" key={item.id} id={ids.tabId(item.id)} aria-controls={ids.panelId}
          aria-selected={item.id === value} tabIndex={item.id === value ? 0 : -1} onClick={() => onChange(item.id)}>
          {item.icon}<span>{item.label}</span>
        </button>
      ))}
    </div>
  );
}
