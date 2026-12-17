import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { AnswerText, parseAnswer, plainAnswer } from '../answerFormat';
import ChatDock, { TypedText, type Talk } from '../ChatDock';
import { stopAll } from '../audio';

afterEach(() => { cleanup(); stopAll(); vi.restoreAllMocks(); });

const answer = [
  'Cầu Hiền Lương bắc qua sông Bến Hải. [S1]',
  '* **Năm 1952:** Cầu được xây lại bằng bê tông. [S1][S2]',
  '* **Năm 1967:** Cầu bị bom Mỹ đánh sập. [S2]',
  'Ngày nay cầu đã được phục dựng. [S3]',
].join('\n\n');

describe('parseAnswer', () => {
  it('gộp các đoạn "* " liền nhau thành một danh sách, đoạn thường giữ nguyên', () => {
    expect(parseAnswer(answer)).toEqual([
      { type: 'p', text: 'Cầu Hiền Lương bắc qua sông Bến Hải. [S1]' },
      { type: 'ul', items: ['**Năm 1952:** Cầu được xây lại bằng bê tông. [S1][S2]', '**Năm 1967:** Cầu bị bom Mỹ đánh sập. [S2]'] },
      { type: 'p', text: 'Ngày nay cầu đã được phục dựng. [S3]' },
    ]);
  });
  it('hiểu cả "- " và mục liền dòng; "*chữ" hay "-5" không phải dấu đầu dòng', () => {
    expect(parseAnswer('- Một\n- Hai\n*nghiêng*\n-5 độ')).toEqual([
      { type: 'ul', items: ['Một', 'Hai\n*nghiêng*\n-5 độ'] },
    ]);
    expect(parseAnswer('*nghiêng*\n-5 độ')).toEqual([{ type: 'p', text: '*nghiêng*\n-5 độ' }]);
    expect(parseAnswer('')).toEqual([]);
  });
});

describe('AnswerText', () => {
  it('dựng <ul>/<li> và <strong>, không còn dấu sao', () => {
    const { container } = render(<AnswerText text={answer} />);
    expect(container.querySelectorAll('ul')).toHaveLength(1);
    expect(container.querySelectorAll('li')).toHaveLength(2);
    expect([...container.querySelectorAll('strong')].map(s => s.textContent)).toEqual(['Năm 1952:', 'Năm 1967:']);
    expect(container.querySelectorAll('p')).toHaveLength(2);
    expect(container.textContent).not.toContain('*');
  });
  it('chữ HTML vẫn là chữ (không chèn thẻ)', () => {
    const { container } = render(<AnswerText text={'* **<b>x</b>** <img src=x onerror=alert(1)>'} />);
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelector('strong')!.textContent).toBe('<b>x</b>');
  });
  it('bản nháp dở dang: "**" chưa khép bị ẩn, dấu đầu dòng một mình không vỡ', () => {
    for (const draft of ['* **Năm 19', '* **Năm 1952:*', '*', '* ', 'Câu đầu.\n\n*', '**']) {
      const { container } = render(<AnswerText text={draft} tail={<span className="chat-caret" />} />);
      expect(container.textContent).not.toContain('**');
      expect(container.querySelector('.chat-caret')).not.toBeNull();
      cleanup();
    }
    const { container } = render(<AnswerText text="* **Năm 19" />);
    expect(container.querySelector('li')!.textContent).toBe('Năm 19');
  });
  it('TypedText đang gõ dở vẫn dựng danh sách và con trỏ nằm trong mục cuối', () => {
    const { container } = render(<TypedText text="* **Năm 1952:** Cầu" animate={false} streaming
      render={(shown, tail) => <AnswerText text={shown} tail={tail} />} />);
    expect(container.querySelector('li strong')!.textContent).toBe('Năm 1952:');
    expect(container.querySelector('li .chat-caret')).not.toBeNull();
  });
});

describe('plainAnswer', () => {
  it('bỏ dấu đầu dòng và "**", giữ nhãn nguồn cho audio.ts tự lọc', () => {
    expect(plainAnswer(answer)).toBe([
      'Cầu Hiền Lương bắc qua sông Bến Hải. [S1]',
      'Năm 1952: Cầu được xây lại bằng bê tông. [S1][S2]',
      'Năm 1967: Cầu bị bom Mỹ đánh sập. [S2]',
      'Ngày nay cầu đã được phục dựng. [S3]',
    ].join('\n\n'));
    expect(plainAnswer('- Một\n  * Hai **đậm')).toBe('Một\nHai đậm');
    expect(plainAnswer('5 * 3 - 2')).toBe('5 * 3 - 2');
  });
});

describe('ChatDock', () => {
  const props = { busy: false, query: '', setQuery: () => {}, onSend: () => {}, onClear: () => {}, scope: 'bridge', placeholder: 'Hỏi' };
  it('hiện danh sách định dạng và gửi chữ đã bỏ dấu markdown tới giọng đọc', async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ error: { code: 'tts_unavailable' } }), { status: 503 }));
    vi.stubGlobal('fetch', fetchMock);
    const talks: Talk[] = [{ role: 'user', text: 'Cầu ra sao?' }, { role: 'assistant', text: answer, language: 'vi', sources: [{ key: 'S1', text: 'Sách' }] }];
    const { container } = render(<ChatDock {...props} talks={talks} />);
    const msg = container.querySelector('.chat-msg.assistant')!;
    expect(msg.querySelectorAll('li')).toHaveLength(2);
    expect(msg.querySelector('.chat-answer')!.textContent).not.toContain('*');
    fireEvent.click(screen.getByRole('button', { name: /nghe/i }));
    await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string);
    expect(body.text).not.toContain('*');
    expect(body.text).toContain('Năm 1952: Cầu được xây lại bằng bê tông.');
    expect(body.text).not.toContain('[S1]');
    expect(body.voice_id).toBeUndefined();
    vi.unstubAllGlobals();
  });

  it('đọc câu trả lời bằng giọng của nhân vật dẫn khu (voice_id male)', async () => {
    stopAll();
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({ error: { code: 'tts_unavailable' } }), { status: 503 }));
    vi.stubGlobal('fetch', fetchMock);
    const talks: Talk[] = [{ role: 'user', text: 'Cầu dài bao nhiêu?' }, { role: 'assistant', text: 'Cầu dài 178 mét. [S1]', language: 'vi', sources: [{ key: 'S1', text: 'Sách' }] }];
    render(<ChatDock {...props} talks={talks} voice="male" />);
    fireEvent.click(screen.getByRole('button', { name: /nghe/i }));
    await vi.waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const body = JSON.parse((fetchMock.mock.calls[0] as unknown as [string, RequestInit])[1].body as string);
    expect(body.voice_id).toBe('male');
    vi.unstubAllGlobals();
  });
});
