import { createRoot } from 'react-dom/client';
import './fonts.css';
import './design-tokens.css';
import './base.css';
import './ui.css';
import './zones.css';
import './workspace.css';
import './museum-intro.css';
import './map.css';
import './home.css';
import SiteEntry from './SiteEntry';

createRoot(document.getElementById('root')!).render(<SiteEntry />);

// P2.5: service worker chỉ ở bản build (dev dùng HMR, không cache).
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js').catch(() => { /* không chặn app */ }); });
}
