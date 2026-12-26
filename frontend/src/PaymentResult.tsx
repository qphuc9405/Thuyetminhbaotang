import { useEffect, useState } from 'react';
import { CheckCircle2, LoaderCircle } from 'lucide-react';
import { portal, type Ticket } from './visitPortalApi';
import { useLang } from './i18n';
import { VNPAY_TEXT } from './vnpayText';
import { money } from './workspace';

type Result = { order: string; status: Ticket['status']; total_vnd: number; quantity: number; success: boolean };

/** Trang VNPAY chuyển khách về (/payment-result?vnp_...). Backend kiểm chữ ký; trang chỉ hiển thị trạng thái đơn. */
export default function PaymentResult() {
  const t = VNPAY_TEXT[useLang()];
  const [result, setResult] = useState<Result>();
  const [error, setError] = useState('');
  useEffect(() => {
    const ctrl = new AbortController();
    let timer: number | undefined;
    const load = () => void portal<Result>('/tickets/vnpay/return' + window.location.search, 'GET', undefined, ctrl.signal).then(value => {
      if (ctrl.signal.aborted) return;
      setResult(value); setError('');
      if (value.success && value.status === 'pending') timer = window.setTimeout(load, 3000); // chờ IPN
    }, err => { if (!ctrl.signal.aborted) setError((err as Error).message); });
    load();
    return () => { ctrl.abort(); window.clearTimeout(timer); };
  }, []);
  const paid = result?.status === 'paid' || result?.status === 'used';
  const [title, text] = !result ? [t.checking, ''] : paid ? [t.okTitle, t.okDesc]
    : result.status === 'cancelled' ? [t.cancelledTitle, t.cancelledDesc]
      : result.success ? [t.waitTitle, t.waitDesc] : [t.failTitle, t.failDesc];
  return <section className="ws-card payment-result" aria-live="polite">
    {error ? <><h1>{t.errorTitle}</h1><p className="ws-error" role="alert">{error}</p></>
      : <>{paid ? <CheckCircle2 /> : (!result || (result.success && result.status === 'pending')) && <LoaderCircle className="spin" />}
        <h1>{title}</h1>{text && <p>{text}</p>}
        {result && <p>{t.order(result.order, result.quantity)} · <strong>{money(result.total_vnd)}</strong></p>}</>}
    <a className={paid ? 'primary' : 'secondary'} href="/tickets">{t.back}</a>
  </section>;
}
