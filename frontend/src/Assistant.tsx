import { createContext, useContext, useLayoutEffect, type ReactNode } from 'react';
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

export type AssistantApi = {
  register: (cfg: ChatCfg) => void;
  open: () => void;
  /** Mở khung chat và gửi câu hỏi; đang chờ câu trước thì đặt câu hỏi vào ô nhập để khách gửi sau. */
  ask: (question: string) => void;
  /** Mở khung chat và bắt đầu nghe; không có khi trình duyệt không nhận dạng giọng nói. */
  listen?: () => void;
};
export const AssistantContext = createContext<AssistantApi | null>(null);
export const useAssistantApi = () => useContext(AssistantContext);
/** Máy tính: khung chat dùng chung, đặt luôn trong panel người hướng dẫn của trang (null = chat bằng hộp thoại). */
export const InlineChatContext = createContext<ReactNode>(null);
export const useInlineChat = () => useContext(InlineChatContext);

/** Trang gọi hook này để báo cho khung trợ lý biết khách đang hỏi về đâu. */
export function useAssistant(cfg: ChatCfg) {
  const api = useContext(AssistantContext);
  const key = JSON.stringify(cfg);
  useLayoutEffect(() => { api?.register(cfg); }, [api, key]); // eslint-disable-line react-hooks/exhaustive-deps
}

/** Nút nổi ở góc phải dưới, mở khung trò chuyện. Trong các khu vực, máy tính đã có ô hỏi ở panel người hướng dẫn
 *  nên nút chỉ hiện trên điện thoại hoặc khi có câu trả lời mới. */
export function AssistantLauncher({ onOpen, unread, onMap, label }: { onOpen: () => void; unread: boolean; onMap: boolean; label?: string }) {
  const t = useT();
  const text = label ?? t('askAssistant');
  return (
    <button type="button" className={`assistant-launcher${onMap ? ' on-map' : ''}${unread ? ' has-unread' : ''}`} onClick={onOpen} aria-haspopup="dialog"
      aria-label={unread ? `${text} – ${t('newAnswer')}` : text}>
      <MessageCircle aria-hidden="true" /><span>{text}</span>
      {unread && <i className="assistant-dot" aria-hidden="true" />}
    </button>
  );
}
