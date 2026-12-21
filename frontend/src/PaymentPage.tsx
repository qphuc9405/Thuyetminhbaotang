import { useEffect, useState } from 'react';
import { CheckCircle2, LoaderCircle } from 'lucide-react';
import { portal } from './visitPortalApi';
import { useLang } from './i18n';
import { PORTAL_TEXT } from './portalI18n';

export default function PaymentPage() {
  const lang = useLang();
  const t = PORTAL_TEXT[lang];
  const [success, setSuccess] = useState(false), [error, setError] = useState('');
  useEffect(() => {
    let token = new URLSearchParams(window.location.hash.slice(1)).get('token');
    try { token ||= sessionStorage.getItem('museum-payment-token'); } catch { /* storage may be blocked */ }
    if (!token) { setError(t.errNoPayToken); return; }
    let alive = true;
    void portal('/tickets/payment/scan', 'POST', { code: 'museum-payment:' + token }).then(() => {
      try { sessionStorage.removeItem('museum-payment-token'); } catch { /* storage may be blocked */ }
      if (alive) setSuccess(true);
    }, err => { if (alive) setError((err as Error).message); });
    return () => { alive = false; };
  }, []);
  return <section className="ws-card payment-result">{success ? <><CheckCircle2 /><span className="eyebrow">{t.paySuccessEyebrow}</span><h1>{t.paySuccessTitle}</h1><p>{t.paySuccessDesc}</p><a className="primary" href="/">{t.startTourLink}</a></> : error ? <><h1>{t.payFailTitle}</h1><p className="ws-error" role="alert">{error}</p></> : <><LoaderCircle className="spin" /><h1>{t.payCheckingTitle}</h1></>}<a className="secondary" href="/tickets">{t.backToTickets}</a><small>{t.payDemoSmall}</small></section>;
}
