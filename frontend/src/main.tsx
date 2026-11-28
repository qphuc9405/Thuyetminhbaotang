import { createRoot } from 'react-dom/client';
import App from './App';
import { applyFontScale } from './fontScale';
import './style.css';
import './responsive.css';
import './zones.css';
import './hall.css';
import './camera.css';
import './guide.css';
import './museum-topics.css';
import './toolbar.css';

applyFontScale(); // P2.4: áp cỡ chữ đã lưu trước lần vẽ đầu

createRoot(document.getElementById('root')!).render(<App />);

// P2.5: service worker chỉ ở bản build (dev dùng HMR, không cache).
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js').catch(() => { /* không chặn app */ }); });
}
