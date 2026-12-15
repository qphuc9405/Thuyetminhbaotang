import { useEffect, useRef, useState } from 'react';
import { Camera, X } from 'lucide-react';
import jsQR from 'jsqr';
import VisitDialog from './VisitDialog';
import { useLang } from './i18n';
import { problemOf, problemText, ta, type AccountKey, type Problem } from './accountI18n';

export default function QrCamera({ onCode, onClose }: { onCode: (value: string) => Promise<void>; onClose: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const lang = useLang();
  const t = (key: AccountKey) => ta(lang, key);
  const [error, setError] = useState<Problem>();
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
          void onCode(qr.data).catch(err => { if (!cancelled) { setError(problemOf(err)); setReading(false); } });
          return;
        }
      }
      frame = requestAnimationFrame(scan);
    };
    void (async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) { setError({ key: 'camHttps' }); return; }
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' }, audio: false });
        if (cancelled) { stream.getTracks().forEach(t => t.stop()); return; }
        if (video.current) { video.current.srcObject = stream; await video.current.play(); frame = requestAnimationFrame(scan); }
      } catch (err) { if (!cancelled) setError((err as Error).name === 'NotAllowedError' ? { key: 'camDenied' } : problemOf(err)); }
    })();
    return () => { cancelled = true; cancelAnimationFrame(frame); stream?.getTracks().forEach(t => t.stop()); };
  }, []);
  return <VisitDialog title={t('camTitle')} className="scanner-dialog" onClose={onClose}>
    <button className="icon-button close" aria-label={t('camClose')} onClick={onClose}><X /></button><Camera className="scanner-icon" /><h2>{t('scanPayQr')}</h2>
    <p>{t('camHelp')}</p>
    <div className="camera-preview"><video ref={video} muted playsInline /><div className="camera-guide" /></div>
    {reading && <p role="status">{t('camReading')}</p>}{error && <p className="ws-error" role="alert">{problemText(error, lang)}</p>}
    <small>{t('camNote')}</small>
  </VisitDialog>;
}
