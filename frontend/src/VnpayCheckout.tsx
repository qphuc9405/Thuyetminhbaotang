import { useEffect, useState } from 'react';
import { ArrowRight, LoaderCircle } from 'lucide-react';
import { portal } from './visitPortalApi';
import { useLang } from './i18n';
import { VNPAY_TEXT } from './vnpayText';
import { money } from './workspace';

type Checkout = { url: string; qr: string; expires_in: number };

/** QR chứa chính link VNPAY đã ký; tự tạo link mới khi link cũ hết hạn. */
export default function VnpayCheckout({ ticketId, amount }: { ticketId: string; amount: number }) {
  const t = VNPAY_TEXT[useLang()];
  const [checkout, setCheckout] = useState<Checkout>();
  const [error, setError] = useState('');
  const [round, setRound] = useState(0);
  useEffect(() => {
    const ctrl = new AbortController();
    let timer: number | undefined;
    setCheckout(undefined); setError('');
    void portal<Checkout>(`/tickets/${ticketId}/vnpay`, 'POST', undefined, ctrl.signal).then(value => {
      if (ctrl.signal.aborted) return;
      setCheckout(value);
      timer = window.setTimeout(() => setRound(n => n + 1), Math.max(30, value.expires_in - 60) * 1000);
    }, err => { if (!ctrl.signal.aborted) setError((err as Error).message); });
    return () => { ctrl.abort(); window.clearTimeout(timer); };
  }, [ticketId, round]);
  if (error) return <><p className="ws-error" role="alert">{error}</p><button className="secondary" onClick={() => setRound(n => n + 1)}>{t.retry}</button></>;
  if (!checkout) return <p role="status"><LoaderCircle className="spin" size={18} aria-hidden="true" /> {t.creating}</p>;
  return <>
    <img className="payment-code vnpay-code" width={320} height={320} src={checkout.qr} alt={t.qrAlt} />
    <strong className="payment-amount">{money(amount)}</strong><p>{t.hint}</p>
    <a className="primary" href={checkout.url}>{t.open}<ArrowRight size={18} /></a>
    <small>{t.expires(Math.round(checkout.expires_in / 60))}</small>
  </>;
}
