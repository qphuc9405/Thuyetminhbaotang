import { afterEach, describe, expect, it, vi } from 'vitest';
import { mgChat, mgChatDelete, mgChatDeleteAll, mgChatList } from '../mg';

const ok = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });

describe('lịch sử trò chuyện', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('hỏi tiếp một cuộc cũ: gửi kèm conversation_id; cuộc mới thì không gửi', async () => {
    const fetchMock = vi.fn(async () => ok({ answer: 'x', mode: 'llm', insufficient_evidence: false, sources: [], images: [], conversation_id: 'a'.repeat(24) }));
    vi.stubGlobal('fetch', fetchMock);
    await mgChat('Câu hỏi', 'vi', 'tm-abc', undefined, undefined, 'a'.repeat(24));
    await mgChat('Câu hỏi', 'vi', 'tm-abc');
    const bodies = fetchMock.mock.calls.map(c => JSON.parse(String((c as unknown as [string, RequestInit])[1].body)));
    expect(bodies[0].conversation_id).toBe('a'.repeat(24));
    expect('conversation_id' in bodies[1]).toBe(false);
  });

  it('đọc danh sách bằng GET; xoá bằng POST có tiêu đề xác nhận của ứng dụng', async () => {
    const fetchMock = vi.fn(async (url: string) => ok(url.endsWith('/chats') ? { items: [{ id: 'c1', title: 'Cầu', turns: 2 }] } : { deleted: 1 }));
    vi.stubGlobal('fetch', fetchMock);
    expect((await mgChatList())[0].title).toBe('Cầu');
    await mgChatDelete('c1');
    await mgChatDeleteAll();
    const calls = fetchMock.mock.calls as unknown as [string, RequestInit][];
    expect(calls.map(([u, i]) => [u, i.method])).toEqual([
      ['/mg/api/account/chats', 'GET'], ['/mg/api/account/chats/c1/delete', 'POST'], ['/mg/api/account/chats/delete-all', 'POST']]);
    expect((calls[1][1].headers as Record<string, string>)['X-Museum-Action']).toBe('1');
  });
});
