import { useState, type FormEvent, type ReactNode } from 'react';
import { ArrowRight, ChevronDown, ChevronRight, ChevronUp, ImageOff, Mic, Search } from 'lucide-react';
import type { ZoneId } from './data';
import type { Narrator } from './guides';
import { NarratorGuide } from './Guide';
import { useAssistantApi, useInlineChat } from './Assistant';
import { guideChips, type GuideChip } from './suggestedQuestions';
import { useLang, useT } from './i18n';

const roomNumber: Record<ZoneId, string> = {
  museum: '01', flag: '02', bridge: '03', donbienphong: '04', union: '05', monument: '06',
};

/** Hàng tiêu đề của thẻ nội dung: tên khu, chip nhãn phẳng và số thứ tự. */
export function ZoneHeading({ title, zoneId, count, chip }: { title: string; zoneId: ZoneId; count?: string; chip?: string | null }) {
  const t = useT();
  return (
    <div className="zone-heading">
      <h1>{title}</h1>
      {chip !== null && <span className="label-chip">{chip ?? t('galleryChip')}</span>}
      <span className="zone-count" aria-hidden="true">{count ?? `${roomNumber[zoneId]} / 06`}</span>
    </div>
  );
}

/** Khung ảnh xám lạnh, chú thích nằm trong khung. Không có ảnh thì báo đang bổ sung. */
export function ArtFrame({ children, caption }: { children?: ReactNode; caption?: ReactNode }) {
  const t = useT();
  return (
    <figure className="art-frame">
      {children ?? <div className="art-pending"><ImageOff size={22} aria-hidden="true" /><span>{t('photoPending')}</span></div>}
      {caption && <figcaption>{caption}</figcaption>}
    </figure>
  );
}

/** Thân bài: mặc định 2 đoạn, bấm "Đọc tiếp" để mở hết. Đặt `key` theo bài để mỗi bài mở lại từ đầu. */
export function Paras({ paras }: { paras: string[] }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  return (
    <>
      <div className="prose">{(open ? paras : paras.slice(0, 2)).map((p, i) => <p key={i}>{p}</p>)}</div>
      {paras.length > 2 && (
        <button type="button" className="pill-button" onClick={() => setOpen(v => !v)} aria-expanded={open}>
          {open ? <ChevronUp size={14} aria-hidden="true" /> : <ChevronDown size={14} aria-hidden="true" />}{t(open ? 'readLess' : 'readMore')}
        </button>
      )}
    </>
  );
}

/** Nội dung một dòng danh sách trong panel: số thứ tự, năm (nếu có), tiêu đề. */
export function RowText({ no, year, title, note }: { no?: number; year?: string; title: string; note?: ReactNode }) {
  return (
    <>
      {no !== undefined && <span className="panel-row-no" aria-hidden="true">{String(no).padStart(2, '0')}</span>}
      <span className="panel-row-text">{year && <small>{year}</small>}<strong>{title}</strong>{note}</span>
    </>
  );
}

export function PanelRow({ no, year, title, note, current, onClick }: {
  no?: number; year?: string; title: string; note?: ReactNode; current?: boolean; onClick: () => void;
}) {
  return (
    <button type="button" className="panel-row" aria-current={!!current} onClick={onClick}>
      <RowText no={no} year={year} title={title} note={note} /><ChevronRight size={16} aria-hidden="true" />
    </button>
  );
}

/** Panel người hướng dẫn: nhân vật, chip gợi ý và ô hỏi; `message` là lời nhắn phía trên nhân vật.
 *  Máy tính: khung chat dùng chung nằm luôn trong panel (đang trò chuyện thì nhân vật nhường chỗ cho lịch sử chat);
 *  màn hẹp: ô hỏi gửi câu hỏi sang hộp thoại chat. */
export function GuidePanel({ narrator, zoneId, message, chips }: { narrator: Narrator; zoneId: ZoneId; message?: ReactNode; chips?: GuideChip[] }) {
  const t = useT();
  const lang = useLang();
  const assistant = useAssistantApi();
  const inlineChat = useInlineChat();
  const [question, setQuestion] = useState('');
  const ask = t(narrator.ask);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const clean = question.trim();
    if (!clean) return;
    setQuestion('');
    assistant?.ask(clean);
  };
  return (
    <section className={`panel guide-panel${inlineChat ? ' has-chat' : ''}`} aria-label={ask}>
      {message && <p className="guide-message">{message}</p>}
      <div className="guide-stage">
        <NarratorGuide narrator={narrator} />
        <svg className="guide-star" viewBox="0 0 50 50" aria-hidden="true"><path d="M25 0c2 15 8 23 25 25-17 2-23 10-25 25-2-15-8-23-25-25C17 23 23 15 25 0Z" /></svg>
      </div>
      <div className="guide-chips" role="group" aria-label={t('suggestions')}>
        {(chips ?? guideChips[zoneId][lang]).map(chip => (
          <button type="button" key={chip.label} className="panel-chip" title={chip.question} onClick={() => assistant?.ask(chip.question)}>{chip.label}</button>
        ))}
      </div>
      {inlineChat ?? <form className="ask-bar" onSubmit={submit}>
        <Search size={16} aria-hidden="true" />
        <input value={question} onChange={e => setQuestion(e.target.value)} placeholder={`${ask}…`} aria-label={ask} maxLength={800} />
        {assistant?.listen && <button type="button" className="mic" onClick={assistant.listen} aria-label={t('voiceInput')} title={t('voiceInput')}><Mic size={16} aria-hidden="true" /></button>}
        <button type="submit" className="send" disabled={!question.trim()} aria-label={t('send')} title={t('send')}><ArrowRight size={15} aria-hidden="true" /></button>
      </form>}
    </section>
  );
}
