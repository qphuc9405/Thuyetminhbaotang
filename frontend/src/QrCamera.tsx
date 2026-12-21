import { useEffect, useRef, useState } from 'react';
import { Camera, X } from 'lucide-react';
import VisitDialog from './VisitDialog';
import { useLang } from './i18n';
import { PORTAL_TEXT } from './portalI18n';

export default function QrCamera({ onCode, onClose }: { onCode: (value: string) => Promise<void>; onClose: () => void }) {
  const lang = useLang();
  const t = PORTAL_TEXT[lang];
  const video = useRef<HTMLVideoElement>(null);
  const [error, setError] = useState('');
  const [reading, setReading] = useState(false);
  useEffect(() => {
    let cancelled = false, stream: MediaStream | undefined, frame = 0, scanning = true;
    const canvas = document.createElement('canvas'); const ctx = canvas.getContext('2d', { willReadFrequently: true });
    let decodeQr: ((data: Uint8ClampedArray, w: number, h: number) => { data: string } | null) | undefined;
    const scan = () => {
      if (cancelled || !scanning) return;
      const v = video.current;
      if (v && v.readyState >= 2 && ctx && v.videoWidth && decodeQr) {
        canvas.width = Math.min(v.videoWidth, 720); canvas.height = v.videoHeight * canvas.width / v.videoWidth;
        ctx.drawImage(v, 0, 0, canvas.width, canvas.height);
        const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const qr = decodeQr(pixels.data, pixels.width, pixels.height);
        if (qr) {
          scanning = false; setReading(true); stream?.getTracks().forEach(tr => tr.stop());
          void onCode(qr.data).catch(err => { if (!cancelled) { setError((err as Error).message); setReading(false); } });
          return;
        }
      }
      frame = requestAnimationFrame(scan);
    };
    void (async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error(t.camNeedHttps);
        const [mod, media] = await Promise.all([
          import('jsqr'),
          navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false }),
        ]);
        decodeQr = mod.default;
        stream = media;
        if (cancelled) { stream.getTracks().forEach(tr => tr.stop()); return; }
        if (video.current) { video.current.srcObject = stream; await video.current.play(); frame = requestAnimationFrame(scan); }
      } catch (err) { if (!cancelled) setError((err as Error).name === 'NotAllowedError' ? t.camDenied : (err as Error).message); }
    })();
    return () => { cancelled = true; cancelAnimationFrame(frame); stream?.getTracks().forEach(tr => tr.stop()); };
  }, []);
  return <VisitDialog title={t.camDialogTitle} className="scanner-dialog" onClose={onClose}>
    <button className="icon-button close" aria-label={t.camCloseAria} onClick={onClose}><X /></button><Camera className="scanner-icon" /><h2>{t.camHeading}</h2>
    <p>{t.camDesc}</p>
    <div className="camera-preview"><video ref={video} muted playsInline /><div className="camera-guide" /></div>
    {reading && <p role="status">{t.camReading}</p>}{error && <p className="ws-error" role="alert">{error}</p>}
    <small>{t.camFoot}</small>
  </VisitDialog>;
}
