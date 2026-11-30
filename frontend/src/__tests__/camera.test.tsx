import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import QrCamera from '../QrCamera';
vi.mock('jsqr', () => ({ default: vi.fn(() => ({ data: 'museum-payment:decoded-camera-token' })) }));
let originalMedia: PropertyDescriptor | undefined;
beforeEach(() => {
  originalMedia = Object.getOwnPropertyDescriptor(navigator, 'mediaDevices');
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({ drawImage: vi.fn(), getImageData: () => ({ data: new Uint8ClampedArray(4), width: 1, height: 1 }) } as unknown as CanvasRenderingContext2D);
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue();
  vi.spyOn(HTMLMediaElement.prototype, 'readyState', 'get').mockReturnValue(4);
  vi.spyOn(HTMLVideoElement.prototype, 'videoWidth', 'get').mockReturnValue(720);
  vi.spyOn(HTMLVideoElement.prototype, 'videoHeight', 'get').mockReturnValue(720);
});
afterEach(() => { vi.restoreAllMocks(); if (originalMedia) Object.defineProperty(navigator, 'mediaDevices', originalMedia); else Reflect.deleteProperty(navigator, 'mediaDevices'); });

it('submits one decoded code and releases camera tracks on completion and close', async () => {
  const stop = vi.fn(), onCode = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [{ stop }] }) } });
  const view = render(<QrCamera onCode={onCode} onClose={() => undefined} />);
  await waitFor(() => expect(onCode).toHaveBeenCalledTimes(1));
  expect(onCode).toHaveBeenCalledWith('museum-payment:decoded-camera-token');
  expect(stop).toHaveBeenCalled(); view.unmount(); expect(stop).toHaveBeenCalled();
});

it('explains camera permission denial instead of claiming a payment succeeded', async () => {
  const onCode = vi.fn();
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: vi.fn().mockRejectedValue(new DOMException('denied', 'NotAllowedError')) } });
  render(<QrCamera onCode={onCode} onClose={() => undefined} />);
  expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Bạn chưa cho phép sử dụng camera. Hãy cấp quyền hoặc dùng link thanh toán.');
  expect(onCode).not.toHaveBeenCalled();
});
