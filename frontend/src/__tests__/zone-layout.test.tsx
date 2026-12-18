import { expect, it, vi } from 'vitest';
import { fireEvent, render, screen, within } from '@testing-library/react';
import { audios } from './setup';
import NarrationBar from '../Narration';
import { GuidePanel } from '../ZoneLayout';
import { AssistantContext, type AssistantApi } from '../Assistant';
import { AccountContext } from '../MuseumAccount';
import VisitToolbar from '../VisitToolbar';
import Tabs, { useTabs } from '../Tabs';
import { narrators } from '../guides';
import { getAudio, playFile, seek, speak, stopAll } from '../audio';
import type { Access } from '../workspace';

const access: Access = { allowed: true, reason: 'active_visit', account: { id: 'v1', email: 'khach@example.test', display_name: 'Lan Anh', role: 'visitor' },
  server_now: 0, active: null, available_today: 2 } as unknown as Access;

it('seek() tua tệp đang phát, kẹp trong 0..1 và không đụng tới lời thuyết minh khác', () => {
  playFile('bai-a', '/a.mp3');
  const el = audios[audios.length - 1];
  el.duration = 60;
  expect(seek('bai-a', 0.5)).toBe(true);
  expect(el.currentTime).toBe(30);
  expect(getAudio().pos).toBe(0.5);
  expect(seek('bai-a', 4)).toBe(true);
  expect(el.currentTime).toBe(60);
  expect(seek('bai-b', 0.1)).toBe(false);
  expect(el.currentTime).toBe(60);
  stopAll();
  expect(seek('bai-a', 0.1)).toBe(false);
});

it('bấm vào sóng âm thì tua; rê chuột hiện thời điểm; phím mũi tên lùi 5 giây', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ audio_url: '/api/narration/x' }), { headers: { 'Content-Type': 'application/json' } }));
  render(<NarrationBar id="bai" text="Nội dung thuyết minh." autoPlay={false} />);
  const wave = screen.getByRole('slider', { name: 'Vị trí thuyết minh' });
  expect(wave.getAttribute('aria-disabled')).toBe('true');
  await speak('bai|vi', 'Nội dung thuyết minh.', 'vi');
  const el = audios[audios.length - 1];
  el.duration = 80;
  wave.getBoundingClientRect = () => ({ left: 100, width: 400, right: 500, top: 0, bottom: 34, height: 34, x: 100, y: 0, toJSON: () => ({}) });
  fireEvent.mouseMove(wave, { clientX: 300 });
  expect(wave.querySelector('.wave-tip')).toBeTruthy();
  fireEvent.click(wave, { clientX: 200 });
  expect(el.currentTime).toBe(20);
  expect(wave.getAttribute('aria-disabled')).toBe('false');
  expect(wave.querySelector('.wave-tip')!.textContent).toBe('00:40');
  fireEvent.keyDown(wave, { key: 'ArrowLeft' });
  expect(el.currentTime).toBe(15);
  stopAll();
});

it('panel chú bộ đội: chip và ô hỏi gửi vào khung trợ lý dùng chung; ô trống thì không gửi', () => {
  const api: AssistantApi = { register: vi.fn(), open: vi.fn(), ask: vi.fn(), listen: vi.fn() };
  render(<AssistantContext.Provider value={api}><GuidePanel narrator={narrators.bridge} zoneId="bridge" /></AssistantContext.Provider>);
  fireEvent.click(screen.getByRole('button', { name: 'Ý nghĩa 2 màu sơn' }));
  expect(api.ask).toHaveBeenLastCalledWith('Vì sao cầu Hiền Lương có hai màu?');
  const box = screen.getByRole('textbox', { name: 'Hỏi chú bộ đội' }) as HTMLInputElement;
  expect(box.placeholder).toBe('Hỏi chú bộ đội…');
  const sendButton = screen.getByRole('button', { name: 'Gửi câu hỏi' }) as HTMLButtonElement;
  expect(sendButton.disabled).toBe(true);
  fireEvent.submit(box.closest('form')!);
  expect(api.ask).toHaveBeenCalledTimes(1);
  fireEvent.change(box, { target: { value: '  Cầu dài bao nhiêu? ' } });
  expect(sendButton.disabled).toBe(false);
  fireEvent.submit(box.closest('form')!);
  expect(api.ask).toHaveBeenLastCalledWith('Cầu dài bao nhiêu?');
  expect(box.value).toBe('');
  fireEvent.click(screen.getByRole('button', { name: 'Nhập bằng giọng nói' }));
  expect(api.listen).toHaveBeenCalled();
});

it('avatar ở thanh trên mở bảng tài khoản kèm đồng hồ lượt, Esc để đóng', () => {
  const props = { fullscreen: false, sharing: false, copied: false, onFullscreen: vi.fn(), onShare: vi.fn(), onCopy: vi.fn(), onLanguage: vi.fn() };
  const view = render(<AccountContext.Provider value={{ access }}><VisitToolbar {...props} showAccount /></AccountContext.Provider>);
  const avatar = screen.getByRole('button', { name: 'Tài khoản: Lan Anh (Khách tham quan)' });
  fireEvent.click(avatar);
  const box = screen.getByRole('region', { name: 'Tài khoản của bạn' });
  expect(within(box).getByText('Chưa bắt đầu lượt tham quan')).toBeTruthy();
  expect(within(box).getByRole('link', { name: 'Vé và lượt còn lại' }).getAttribute('href')).toBe('/tickets');
  fireEvent.keyDown(box, { key: 'Escape' });
  expect(screen.queryByRole('region', { name: 'Tài khoản của bạn' })).toBeNull();
  view.rerender(<VisitToolbar {...props} />);
  expect(screen.queryByRole('button', { name: /^Tài khoản/ })).toBeNull();
});

it('thanh tab dùng chung chuyển bằng phím mũi tên, Home, End', () => {
  const onChange = vi.fn();
  const items = [{ id: 'a', label: 'A' }, { id: 'b', label: 'B' }, { id: 'c', label: 'C' }];
  function Demo() { return <Tabs label="Thử" ids={useTabs()} items={items} value="a" onChange={onChange} />; }
  render(<Demo />);
  const list = screen.getByRole('tablist', { name: 'Thử' });
  fireEvent.keyDown(list, { key: 'ArrowLeft' });
  expect(onChange).toHaveBeenLastCalledWith('c');
  expect(document.activeElement).toBe(screen.getByRole('tab', { name: 'C' }));
  fireEvent.keyDown(list, { key: 'End' });
  expect(onChange).toHaveBeenLastCalledWith('c');
  fireEvent.keyDown(list, { key: 'Home' });
  expect(onChange).toHaveBeenLastCalledWith('a');
});
