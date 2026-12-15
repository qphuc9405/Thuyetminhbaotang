// Định dạng tối giản cho câu trả lời của trợ lý: chỉ hiểu hai cú pháp markdown
//   1) đoạn/dòng mở đầu bằng "* " hoặc "- " → một mục danh sách (các mục liền nhau gộp chung một <ul>);
//   2) "**chữ đậm**" → <strong>.
// Mọi thứ khác giữ nguyên chữ. Dựng bằng phần tử React, KHÔNG dùng dangerouslySetInnerHTML.
// plainAnswer() dùng cùng các mẫu này để bỏ dấu markdown trước khi đọc thành tiếng.
import type { ReactNode } from 'react';

/** Dấu đầu dòng: "* " / "- " (hoặc dấu đứng một mình cuối dòng, khi bản nháp mới gõ tới đó). */
export const BULLET_RE = /^[ \t]*[*-](?:[ \t]+|$)/;
/** Cặp chữ đậm khép kín, không rỗng. */
const BOLD_RE = /\*\*(?=\S)([\s\S]*?\S)\*\*/g;
/** "**" còn sót (chưa khép khi đang stream, hoặc thừa). */
const STRAY_BOLD_RE = /\*\*/g;

export type AnswerBlock = { type: 'p'; text: string } | { type: 'ul'; items: string[] };

/** Tách câu trả lời thành đoạn văn và danh sách. Dòng trống kết thúc đoạn/mục;
 *  dòng không có dấu đầu dòng ngay sau một mục thì nối vào mục đó. */
export function parseAnswer(text: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  /** Khối đang gom: đoạn văn hay mục danh sách, cùng các dòng của nó. */
  const cur: { kind: 'p' | 'li' | null; lines: string[] } = { kind: null, lines: [] };
  const flush = () => {
    const body = cur.lines.join('\n');
    if (cur.kind === 'p') blocks.push({ type: 'p', text: body });
    else if (cur.kind === 'li') {
      const last = blocks[blocks.length - 1];
      if (last?.type === 'ul') last.items.push(body); else blocks.push({ type: 'ul', items: [body] });
    }
    cur.kind = null; cur.lines = [];
  };
  for (const line of text.split('\n')) {
    if (!line.trim()) { flush(); continue; }
    const bullet = line.match(BULLET_RE);
    if (bullet) { flush(); cur.kind = 'li'; cur.lines.push(line.slice(bullet[0].length)); continue; }
    if (!cur.kind) cur.kind = 'p';
    cur.lines.push(line);
  }
  flush();
  return blocks;
}

/** "**x**" → <strong>x</strong>; "**" lẻ thì ẩn đi. */
export function renderInline(text: string): ReactNode[] {
  const out: ReactNode[] = [];
  let at = 0;
  for (const m of text.matchAll(BOLD_RE)) {
    const start = m.index ?? 0;
    if (start > at) out.push(text.slice(at, start).replace(STRAY_BOLD_RE, ''));
    out.push(<strong key={start}>{m[1]}</strong>);
    at = start + m[0].length;
  }
  if (at < text.length) out.push(text.slice(at).replace(STRAY_BOLD_RE, ''));
  return out.filter(part => part !== '');
}

/** Hiện câu trả lời đã định dạng; `tail` (vd. con trỏ đang gõ) gắn vào cuối khối cuối cùng. */
export function AnswerText({ text, tail }: { text: string; tail?: ReactNode }) {
  const blocks = parseAnswer(text);
  if (!blocks.length) return tail ? <p>{tail}</p> : null;
  const lastBlock = blocks.length - 1;
  return <>{blocks.map((block, i) => {
    const end = i === lastBlock ? tail : null;
    if (block.type === 'p') return <p key={i}>{renderInline(block.text)}{end}</p>;
    const lastItem = block.items.length - 1;
    return <ul key={i}>{block.items.map((body, j) => (
      <li key={j}>{renderInline(body)}{j === lastItem ? end : null}</li>
    ))}</ul>;
  })}</>;
}

/** Bỏ dấu markdown (đầu dòng "* "/"- " và "**") để giọng đọc không đọc dấu sao. */
export function plainAnswer(text: string): string {
  return text.split('\n').map(line => line.replace(BULLET_RE, '')).join('\n').replace(STRAY_BOLD_RE, '');
}
