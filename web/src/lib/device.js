// Phones and tablets (touch, narrow screen) or data saver: 3D views load only on request,
// and render at a lower resolution.
export function light3D() {
  if (typeof window === 'undefined') return false;
  const mq = (q) => window.matchMedia?.(q).matches;
  return !!(navigator.connection?.saveData || mq('(pointer: coarse)') || mq('(max-width: 860px)'));
}
