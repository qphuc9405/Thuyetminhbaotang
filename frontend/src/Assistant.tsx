import { createContext, useContext, useLayoutEffect } from 'react';
import { MessageCircle } from 'lucide-react';
import { useT } from './i18n';
import type { VisitContext } from './mg';

/** Ngữ cảnh chat mà trang đang xem đăng ký với khung trợ lý dùng chung. */
export type ChatCfg = {
  placeholder: string;
  context?: VisitContext;
  /** Tên hiện vật / câu chuyện đang xem (hiện ở chip ngữ cảnh). */
  label?: string;
  suggestions?: string[];
};

export const chatScope = (context?: VisitContext) => [context?.zone_id, context?.topic_id, context?.item_id].filter(Boolean).join('/');

export type AssistantApi = { register: (cfg: ChatCfg) => void; open: () => void };
export const AssistantContext = createContext<AssistantApi | null>(null);
export const useAssistantApi = () => useContext(AssistantContext);

/** Trang gọi hook này để báo cho khung trợ lý biết khách đang hỏi về đâu. */
export function useAssistant(cfg: ChatCfg) {
  const api = useContext(AssistantContext);
  const key = JSON.stringify(cfg);
  useLayoutEffect(() => { api?.register(cfg); }, [api, key]); // eslint-disable-line react-hooks/exhaustive-deps
}

/** Nút tròn nổi ở góc phải dưới, mở khung trò chuyện. */
export function AssistantLauncher({ onOpen, unread, onMap }: { onOpen: () => void; unread: boolean; onMap: boolean }) {
  const t = useT();
  return (
    <button type="button" className={`assistant-launcher${onMap ? ' on-map' : ''}`} onClick={onOpen} aria-haspopup="dialog"
      aria-label={unread ? `${t('askAssistant')} – ${t('newAnswer')}` : t('askAssistant')}>
      <MessageCircle aria-hidden="true" /><span>{t('askAssistant')}</span>
      {unread && <i className="assistant-dot" aria-hidden="true" />}
    </button>
  );
}
