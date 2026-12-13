import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import MuseumIntro from '../MuseumIntro';
import type { Access } from '../workspace';

const access: Access = { account: { id: 'alice', email: 'alice@example.test', display_name: 'Lan', role: 'visitor' }, allowed: true, reason: 'active_visit', server_now: 1000, active: { id: 'v', ticket_id: 't', started_at: 1000, expires_at: 1300, duration_seconds: 300 } };
beforeEach(() => { localStorage.setItem('tm-lang', 'vi'); vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => undefined); });
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it('welcomes the correct person and offers skip without forcing playback', () => {
  const enter = vi.fn(); render(<MuseumIntro access={access} onEnter={enter} />);
  expect(screen.getByText('Xin chào, Lan.')).toBeTruthy();
  expect(screen.getByText(/Tiến độ bắt đầu từ 0\/5/)).toBeTruthy();
  expect(document.querySelector('video')).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Bỏ qua intro' }));
  expect(enter).toHaveBeenCalledTimes(1);
  expect(localStorage.getItem('tm-lang')).toBe('vi');
});

it('plays the local subtitled video muted and enters when the film ends', () => {
  const enter = vi.fn(); const view = render(<MuseumIntro access={access} onEnter={enter} />);
  fireEvent.click(screen.getByRole('button', { name: 'Xem video giới thiệu' }));
  const video = document.querySelector('video')!;
  expect(video.getAttribute('src')).toBe('/intro/welcome-vi.mp4?v=20261213');
  expect(video.muted).toBe(true); expect(video.controls).toBe(true);
  expect(video.querySelector('track')?.getAttribute('src')).toBe('/intro/welcome-vi.vtt?v=20261213');
  fireEvent.ended(video); expect(enter).toHaveBeenCalledTimes(1);
  view.unmount(); expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled();
});

it('uses matching English audio and captions when the visitor switches language', () => {
  render(<MuseumIntro access={access} onEnter={() => undefined} />);
  fireEvent.click(screen.getByRole('button', { name: 'EN' }));
  fireEvent.click(screen.getByRole('button', { name: 'Watch the introduction' }));
  expect(document.querySelector('video')?.getAttribute('src')).toBe('/intro/welcome-en.mp4?v=20261213');
  expect(document.querySelector('track')?.getAttribute('srclang')).toBe('en');
});

it('keeps museum entry available when the video cannot load', () => {
  const enter = vi.fn(); render(<MuseumIntro access={access} onEnter={enter} />);
  fireEvent.click(screen.getByRole('button', { name: 'Xem video giới thiệu' }));
  fireEvent.error(document.querySelector('video')!);
  expect(screen.getByText(/Chưa phát được video/)).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: 'Bắt đầu hành trình' }));
  expect(enter).toHaveBeenCalledTimes(1);
});

it('does not claim progress was reset when the visitor simply replays the intro', () => {
  render(<MuseumIntro access={access} replay onEnter={() => undefined} />);
  expect(screen.queryByText(/Tiến độ bắt đầu từ 0\/5/)).toBeNull();
});
