import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Film, Landmark, Play, SkipForward } from 'lucide-react';
import { LANGS, tr, type Lang } from './i18n';
import { saveStoredLang } from './accountI18n';
import { zones, tourOrder } from './data';
import { ZONE_TEXT } from './i18n';
import VisitMeter from './VisitMeter';
import type { Access } from './workspace';
import './museum-intro.css';

export const INTRO_COPY = {
  vi: { brand: 'VĨ TUYẾN 17', place: 'HIỀN LƯƠNG – BẾN HẢI', guideAlt: 'Hướng dẫn viên số chào đón bạn', hello: 'Xin chào', welcome: 'Chào mừng đến với', title: 'Vĩ tuyến 17', subtitle: 'Nơi ký ức gặp hôm nay.', body: 'Mời bạn bước vào không gian di sản số đôi bờ Hiền Lương – Bến Hải. Mỗi điểm dừng là một câu chuyện; mỗi tư liệu là một lời nhắc nhớ.', video: 'Xem video giới thiệu', enter: 'Bắt đầu hành trình', skip: 'Bỏ qua intro', label: 'LỘ TRÌNH GỢI Ý', note: 'Video 24 giây · Hình minh họa và giọng đọc từ tài nguyên dự án', sound: 'Video bắt đầu không tiếng. Bạn có thể bật tiếng trong trình phát.', fail: 'Chưa phát được video. Bạn vẫn có thể bắt đầu tham quan.', back: 'Vé của tôi', ready: 'Hành trình mới · Tiến độ bắt đầu từ 0/5' },
  en: { brand: '17TH PARALLEL', place: 'HIEN LUONG – BEN HAI', guideAlt: 'Your digital museum guide', hello: 'Hello', welcome: 'Welcome to the', title: '17th Parallel', subtitle: 'Where memory meets today.', body: 'Step into the digital heritage of Hien Luong and Ben Hai. Every stop has a story; every document carries a memory.', video: 'Watch the introduction', enter: 'Begin your journey', skip: 'Skip introduction', label: 'SUGGESTED JOURNEY', note: '24-second film · Existing project illustrations and local narration', sound: 'The film starts muted. You can enable sound in the player.', fail: 'The film is unavailable. You can still begin your visit.', back: 'My tickets', ready: 'A new journey · Progress begins at 0/5' },
  zh: { brand: '十七度线', place: '贤良 — 边海', guideAlt: '数字导游欢迎您', hello: '您好', welcome: '欢迎来到', title: '十七度线', subtitle: '让记忆与今天相遇。', body: '走进贤良桥与边海河的数字遗产空间。每一站都有故事，每一份文献都承载着记忆。', video: '观看介绍视频', enter: '开始参观', skip: '跳过介绍', label: '推荐参观路线', note: '24秒短片 · 使用项目现有插图及本地配音', sound: '视频默认静音，可在播放器中开启声音。', fail: '暂时无法播放视频，您仍可开始参观。', back: '我的门票', ready: '新的旅程 · 参观进度从0/5开始' },
};
function initialLang(): Lang {
  try { const v = localStorage.getItem('tm-lang'); if (v === 'vi' || v === 'en' || v === 'zh') return v; } catch { /* optional preferences */ }
  return navigator.language.toLowerCase().startsWith('zh') ? 'zh' : navigator.language.toLowerCase().startsWith('en') ? 'en' : 'vi';
}

export default function MuseumIntro({ access, onEnter, replay = false }: { access: Access; onEnter: () => void; replay?: boolean }) {
  const [lang, setLang] = useState<Lang>(initialLang);
  const [playing, setPlaying] = useState(false), [failed, setFailed] = useState(false);
  const video = useRef<HTMLVideoElement>(null);
  const copy = INTRO_COPY[lang];
  useEffect(() => { document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang; }, [lang]);
  const name = access.account?.display_name?.trim() || access.account?.email.split('@')[0] || '';
  const enter = () => { saveStoredLang(lang); onEnter(); };
  useEffect(() => { const element = video.current; return () => element?.pause(); }, [playing, lang]);
  return <main className={`museum-intro ${playing ? 'is-playing' : ''}`}>
    <div className="intro-architecture" aria-hidden="true" />
    <header className="intro-header"><a href="/tickets"><Landmark /><span>{copy.brand}<small>{copy.place}</small></span></a><div className="intro-languages" role="group" aria-label={tr(lang, 'language')}>{LANGS.map(l => <button key={l.id} aria-pressed={lang === l.id} onClick={() => { setLang(l.id); saveStoredLang(l.id); }}>{l.short}</button>)}</div><button className="intro-skip" onClick={enter}>{copy.skip}<SkipForward size={16} /></button></header>
    {!playing ? <section className="intro-arrival">
      <div className="intro-guide"><img src="/soldier-guide-present.png" alt={copy.guideAlt} /><span className="intro-guide-label">{copy.hello}, {name}.</span></div>
      <div className="intro-welcome"><p className="intro-eyebrow">{copy.welcome}</p><h1>{copy.title}<span>{copy.subtitle}</span></h1><p className="intro-body">{copy.body}</p><div className="intro-actions"><button className="intro-primary" onClick={() => setPlaying(true)}><Play size={18} />{copy.video}</button><button className="intro-secondary" onClick={enter}>{copy.enter}<ArrowRight size={18} /></button></div>
        {!replay && <p className="intro-entry-note">{copy.ready}</p>}
        <nav className="intro-route" aria-label={copy.label}><p>{copy.label}</p><ol>{tourOrder.map((id, i) => <li key={id}><span>{String(i + 1).padStart(2, '0')}</span><img src={zones.find(z => z.id === id)?.image} alt="" /><strong>{ZONE_TEXT[id].title[lang]}</strong></li>)}</ol></nav>
      </div>
    </section> : <section className="intro-cinema"><div className="intro-cinema-heading"><span><Film size={18} />{copy.video}</span><small>{copy.note}</small></div>
      <div className="intro-screen"><video key={lang} ref={video} src={`/intro/welcome-${lang}.mp4`} poster="/museum-room.webp" autoPlay muted controls playsInline preload="auto" onEnded={enter} onError={() => setFailed(true)} aria-label={copy.video}><track default kind="captions" src={`/intro/welcome-${lang}.vtt`} srcLang={lang} label={LANGS.find(l => l.id === lang)?.label} /></video></div>
      <div className="intro-cinema-footer"><p>{failed ? copy.fail : copy.sound}</p><button className="intro-primary" onClick={enter}>{copy.enter}<ArrowRight size={18} /></button></div>
    </section>}
    <footer className="intro-footer"><span>{copy.note}</span><div className="intro-visit-meter"><VisitMeter access={access} /></div><a href="/tickets">{copy.back} ↗</a></footer>
  </main>;
}
