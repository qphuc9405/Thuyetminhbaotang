import type { CSSProperties } from 'react';
import type { Narrator } from './guides';
import { useAudio } from './Narration';
import { pick, useLang, useT } from './i18n';
import { useAssistantApi } from './Assistant';

/** Nhân vật hướng dẫn: nhún nhẹ và mấp máy môi khi bất kỳ thuyết minh nào đang phát.
 *  Khi có khung trợ lý, bấm vào nhân vật sẽ mở khung chat. */
export function NarratorGuide({ narrator, className = '' }: { narrator: Narrator; className?: string }) {
  const a = useAudio();
  const lang = useLang();
  const t = useT();
  const assistant = useAssistantApi();
  const speaking = a.status === 'playing';
  const name = pick(narrator.label, lang) ?? '';
  const cls = `soldier-guide ${className} ${speaking ? 'is-speaking has-speech-boundary' : ''} ${speaking && a.level > 0.3 ? 'mouth-open' : ''}`;
  const style = { '--mouth-x': narrator.mouthX, '--mouth-y': narrator.mouthY } as CSSProperties;
  const sprite = (
    <span className="soldier-sprite" aria-hidden="true">
      <img className="soldier-pose" src={narrator.present} alt="" />
      <img className="soldier-mouth" src={narrator.speaking} alt="" />
    </span>
  );
  const imgLabel = `${name}${speaking ? ` ${t('guideSpeaking')}` : ''}`;
  if (assistant) {
    return (
      <button type="button" className={`${cls} guide-ask`} data-narrator={narrator.id} style={style}
        onClick={assistant.open} aria-label={t('askNarrator', { x: name })} title={t('askNarrator', { x: name })}>
        <span className="guide-ask-figure" role="img" aria-label={imgLabel}>{sprite}</span>
      </button>
    );
  }
  return (
    <div className={cls} data-narrator={narrator.id} style={style} role="img" aria-label={imgLabel}>{sprite}</div>
  );
}
