import { useEffect, useState } from 'react';
import { Clock3 } from 'lucide-react';
import type { Access } from './workspace';

export default function VisitMeter({ access }: { access: Access }) {
  const [now, setNow] = useState(Date.now());
  const [offset, setOffset] = useState(() => (access.server_now ?? Date.now() / 1000) - Date.now() / 1000);
  useEffect(() => { setOffset((access.server_now ?? Date.now() / 1000) - Date.now() / 1000); }, [access.server_now]);
  useEffect(() => { const timer = window.setInterval(() => setNow(Date.now()), 250); return () => window.clearInterval(timer); }, []);
  if (!access.active) return <div className="visit-meter idle"><Clock3 size={20} /><span>{access.account?.role === 'admin' ? 'Quyền quản trị · không giới hạn lượt' : 'Chưa bắt đầu lượt tham quan'}</span></div>;
  const seconds = Math.min(access.active.duration_seconds, Math.max(0, Math.ceil(access.active.expires_at - (now / 1000 + offset))));
  const percent = Math.max(0, Math.min(100, seconds / access.active.duration_seconds * 100));
  return <div className={`visit-meter ${seconds <= 15 ? 'urgent' : seconds <= 60 ? 'warning' : ''}`}>
    <div className="meter-title"><span><Clock3 size={18} /> Lượt đang sử dụng</span><strong aria-label="Thời gian còn lại">{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</strong></div>
    <progress aria-label="Phần trăm thời gian còn lại" value={percent} max={100} />
    <small>{Math.round(percent)}% thời gian · Còn {access.available_today ?? 0} lượt dự phòng hôm nay</small>
    {seconds > 0 && seconds <= 60 && <p role="status">{seconds <= 15 ? 'Lượt tham quan sắp kết thúc.' : 'Bạn còn dưới một phút tham quan.'} {access.auto_renew && (access.available_today ?? 0) > 0 ? 'Lượt tiếp theo sẽ tự động được sử dụng.' : 'Bạn sẽ trở về trang vé khi hết giờ.'}</p>}
  </div>;
}
