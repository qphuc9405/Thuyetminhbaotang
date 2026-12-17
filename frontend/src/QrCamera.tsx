import { useEffect, useRef, useState } from 'react';
import { Camera, X } from 'lucide-react';
import jsQR from 'jsqr';
import VisitDialog from './VisitDialog';

export default function QrCamera({ onCode, onClose }: { onCode: (value: string) => Promise<void>; onClose: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [error, setError] = useState('');
  const [reading, setReading] = useState(false);
  useEffect(() => {
    let cancelled = false, stream: MediaStream | undefined, frame = 0, scanning = true;
    const canvas = document.createElement('canvas'); const ctx = canvas.getContext('2d', { willReadFrequently: true });
    const scan = () => {
      if (cancelled || !scanning) return;
      const v = video.current;
      if (v && v.readyState >= 2 && ctx && v.videoWidth) {
        canvas.width = Math.min(v.videoWidth, 720); canvas.height = v.videoHeight * canvas.width / v.videoWidth;
        ctx.drawImage(v, 0, 0, canvas.width, canvas.height);
        const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const qr = jsQR(pixels.data, pixels.width, pixels.height);
        if (qr) {
          scanning = false; setReading(true); stream?.getTracks().forEach(t => t.stop());
          void onCode(qr.data).catch(err => { if (!cancelled) { setError((err as Error).message); setReading(false); } });
          return;
        }
      }
      frame = requestAnimationFrame(scan);
    };
    void (async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera cần HTTPS hoặc localhost. Bạn có thể mở link thanh toán mô phỏng thay thế.');
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
        if (cancelled) { stream.getTracks().forEach(t => t.stop()); return; }
        if (video.current) { video.current.srcObject = stream; await video.current.play(); frame = requestAnimationFrame(scan); }
      } catch (err) { if (!cancelled) setError((err as Error).name === 'NotAllowedError' ? 'Bạn chưa cho phép sử dụng camera. Hãy cấp quyền hoặc dùng link thanh toán.' : (err as Error).message); }
    })();
    return () => { cancelled = true; cancelAnimationFrame(frame); stream?.getTracks().forEach(t => t.stop()); };
  }, []);
  return <VisitDialog title="Quét QR thanh toán mô phỏng" className="scanner-dialog" onClose={onClose}>
    <button className="icon-button close" aria-label="Đóng camera" onClick={onClose}><X /></button><Camera className="scanner-icon" /><h2>Quét QR thanh toán</h2>
    <p>Đưa mã QR của đơn vé vào khung. Hệ thống tự xác nhận thanh toán giả khi đọc được mã hợp lệ.</p>
    <div className="camera-preview"><video ref={video} muted playsInline /><div className="camera-guide" /></div>
    {reading && <p role="status">Đã đọc mã · Đang cập nhật đơn vé…</p>}{error && <p className="ws-error" role="alert">{error}</p>}
    <small>Không chuyển tiền thật. Camera được tắt khi đóng cửa sổ.</small>
  </VisitDialog>;
}
