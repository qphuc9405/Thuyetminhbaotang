import { useEffect, useState } from 'react';
import { CheckCircle2, LoaderCircle } from 'lucide-react';
import { portal } from './visitPortalApi';
import { useLang } from './i18n';
import { problemOf, problemText, ta, type AccountKey, type Problem } from './accountI18n';

export default function PaymentPage() {
  const lang = useLang();
  const t = (key: AccountKey) => ta(lang, key);
  const [success, setSuccess] = useState(false), [error, setError] = useState<Problem>();
  useEffect(() => {
    let token = new URLSearchParams(window.location.hash.slice(1)).get('token');
    try { token ||= sessionStorage.getItem('museum-payment-token'); } catch { /* storage may be blocked */ }
    if (!token) { setError({ key: 'payNoToken' }); return; }
    let alive = true;
    void portal('/tickets/payment/scan', 'POST', { code: 'museum-payment:' + token }).then(() => {
      try { sessionStorage.removeItem('museum-payment-token'); } catch { /* storage may be blocked */ }
      if (alive) setSuccess(true);
    }, err => { if (alive) setError(problemOf(err)); });
    return () => { alive = false; };
  }, []);
  return <section className="ws-card payment-result">{success ? <><CheckCircle2 /><span className="eyebrow">{t('payOkEyebrow')}</span><h1>{t('payOkTitle')}</h1><p>{t('payOkText')}</p><a className="primary" href="/">{t('startVisit')}</a></> : error ? <><h1>{t('payFailTitle')}</h1><p className="ws-error" role="alert">{problemText(error, lang)}</p></> : <><LoaderCircle className="spin" /><h1>{t('payChecking')}</h1></>}<a className="secondary" href="/tickets">{t('backToTickets')}</a><small>{t('fakePayment')}</small></section>;
}
