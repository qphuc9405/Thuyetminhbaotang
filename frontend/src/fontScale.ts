/** P2.4: cỡ chữ A−/A+ — biến CSS --font-scale trên :root, lưu localStorage tm-font-scale. */
export const FONT_STEPS = [0.9, 1, 1.15, 1.3] as const;

export function getFontScale(): number {
  try { const v = Number(localStorage.getItem('tm-font-scale')); if (FONT_STEPS.includes(v as never)) return v; } catch { /* ignore */ }
  return 1;
}

export function applyFontScale(scale = getFontScale()) {
  document.documentElement.style.setProperty('--font-scale', String(scale));
}

/** Bước lên/xuống trong FONT_STEPS; trả về cỡ mới. */
export function stepFontScale(dir: 1 | -1): number {
  const i = FONT_STEPS.indexOf(getFontScale() as never);
  const next = FONT_STEPS[Math.max(0, Math.min(FONT_STEPS.length - 1, (i < 0 ? 1 : i) + dir))];
  try { localStorage.setItem('tm-font-scale', String(next)); } catch { /* ignore */ }
  applyFontScale(next);
  return next;
}
