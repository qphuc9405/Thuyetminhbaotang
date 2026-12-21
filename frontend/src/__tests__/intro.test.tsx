import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import MuseumIntro from '../MuseumIntro';
import { parseVtt } from '../IntroVideoPlayer';
import type { Access } from '../workspace';

const VTT_BY_LANG: Record<string, string> = {
  '/intro/welcome-vi.vtt': 'WEBVTT\n\n1\n00:00.400 --> 00:05.400\nPhụ đề tiếng Việt\n',
  '/intro/welcome-en.vtt': 'WEBVTT\n\n1\n00:00.400 --> 00:05.400\nEnglish subtitle line\n',
  '/intro/welcome-zh.vtt': 'WEBVTT\n\n1\n00:00.400 --> 00:05.400\n中文字幕内容\n',
};

const access: Access = { account: { id: 'alice', email: 'alice@example.test', display_name: 'Lan', role: 'visitor' }, allowed: true, reason: 'active_visit', server_now: 1000, active: { id: 'v', ticket_id: 't', started_at: 1000, expires_at: 1300, duration_seconds: 300 } };
beforeEach(() => {
  localStorage.setItem('tm-lang', 'vi');
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => undefined);
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue(undefined);
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = typeof input === 'string' ? input : input instanceof URL ? input.pathname : input.url;
    return new Response(VTT_BY_LANG[url] ?? '', { status: 200 });
  });
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it('parses WebVTT cue start and end timestamps accurately', () => {
  const cues = parseVtt('WEBVTT\n\n1\n00:00.400 --> 00:05.400\nXin chào\n');
  expect(cues).toEqual([{ start: 0.4, end: 5.4, text: 'Xin chào' }]);
});

it('welcomes the correct person and offers skip without forcing playback', () => {
  const enter = vi.fn(); render(<MuseumIntro access={access} onEnter={enter} />);
  expect(screen.getByText('Xin chào, Lan.')).toBeTruthy();
  expect(screen.getByText(/Tiến độ bắt đầu từ 0\/6/)).toBeTruthy();
  expect(document.querySelector('video')).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: 'Bỏ qua intro' }));
  expect(enter).toHaveBeenCalledTimes(1);
  expect(localStorage.getItem('tm-lang')).toBe('vi');
});

it('plays the local subtitled video muted with YouTube-style controls and switches captions', async () => {
  const enter = vi.fn(); const view = render(<MuseumIntro access={access} onEnter={enter} />);
  fireEvent.click(screen.getByRole('button', { name: 'Xem video giới thiệu' }));
  const video = document.querySelector('video')!;
  expect(video.getAttribute('src')).toBe('/intro/welcome-vi.mp4');
  expect(video.muted).toBe(true);
  expect(video.controls).toBe(false);
  expect(video.querySelector('track')?.getAttribute('src')).toBe('/intro/welcome-vi.vtt');

  // Advance playback into cue window and verify Vietnamese caption renders
  Object.defineProperty(video, 'currentTime', { value: 2, writable: true });
  fireEvent.timeUpdate(video);
  await waitFor(() => expect(screen.getByText('Phụ đề tiếng Việt')).toBeTruthy());

  // Settings menu adjusts playback speed
  fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }));
  fireEvent.click(screen.getByRole('menuitem', { name: /Tốc độ phát/ }));
  fireEvent.click(screen.getByRole('menuitemradio', { name: '1.5x' }));
  expect(video.playbackRate).toBe(1.5);

  // Switch captions to English, then Chinese, then Off
  fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }));
  fireEvent.click(screen.getByRole('menuitem', { name: /Phụ đề/ }));
  fireEvent.click(screen.getByRole('menuitemradio', { name: 'English' }));
  await waitFor(() => expect(screen.getByText('English subtitle line')).toBeTruthy());

  fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }));
  fireEvent.click(screen.getByRole('menuitem', { name: /Phụ đề/ }));
  fireEvent.click(screen.getByRole('menuitemradio', { name: '中文' }));
  await waitFor(() => expect(screen.getByText('中文字幕内容')).toBeTruthy());

  fireEvent.click(screen.getByRole('button', { name: 'Cài đặt' }));
  fireEvent.click(screen.getByRole('menuitem', { name: /Phụ đề/ }));
  fireEvent.click(screen.getByRole('menuitemradio', { name: 'Tắt' }));
  expect(video.querySelector('track')).toBeNull();
  expect(screen.queryByText('中文字幕内容')).toBeNull();

  fireEvent.ended(video); expect(enter).toHaveBeenCalledTimes(1);
  view.unmount(); expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled();
});

it('uses matching English audio and captions when the visitor switches language', () => {
  render(<MuseumIntro access={access} onEnter={() => undefined} />);
  fireEvent.click(screen.getByRole('button', { name: 'EN' }));
  fireEvent.click(screen.getByRole('button', { name: 'Watch the introduction' }));
  expect(document.querySelector('video')?.getAttribute('src')).toBe('/intro/welcome-en.mp4');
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
  expect(screen.queryByText(/Tiến độ bắt đầu từ 0\/6/)).toBeNull();
});
