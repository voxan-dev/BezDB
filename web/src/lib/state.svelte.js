// Shared app state: language and the current route.

const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('bezdb.lang') : null;

// No choice saved yet: follow the browser's language list (first of de/en/fr), otherwise English.
function browserLang() {
  const list = (typeof navigator !== 'undefined' && (navigator.languages?.length ? navigator.languages : [navigator.language])) || [];
  for (const l of list) {
    const k = String(l || '').slice(0, 2).toLowerCase();
    if (k === 'de' || k === 'en' || k === 'fr') return k;
  }
  return 'en';
}

function loadSaved() {
  try { return JSON.parse(localStorage.getItem('bezdb.saved') || '[]'); } catch { return []; }
}

export const app = $state({
  lang: ['de', 'en', 'fr'].includes(saved) ? saved : browserLang(),
  route: parse(location.hash),
  saved: loadSaved(),
  // language shown small under names: 'auto' (English, or German on the English page), 'de', 'en', 'fr' or 'off'
  sub: (typeof localStorage !== 'undefined' && localStorage.getItem('bezdb.sub')) || 'auto',   // remembered items for the comparison: [{ id, n, nd, nf, i, q }]
});

if (typeof document !== 'undefined') document.documentElement.lang = app.lang;

export function setSub(v) {
  app.sub = v;
  localStorage.setItem('bezdb.sub', v);
}

export function setLang(l) {
  app.lang = l;
  localStorage.setItem('bezdb.lang', l);
  document.documentElement.lang = l;
}

function parse(hash) {
  const raw = hash.replace(/^#\/?/, '');
  const [path, query = ''] = raw.split('?');
  const parts = path.split('/').filter(Boolean).map(decodeURIComponent);
  return { parts, query: new URLSearchParams(query) };
}

window.addEventListener('hashchange', () => {
  app.route = parse(location.hash);
  window.scrollTo(0, 0);
});

export function go(path) {
  location.hash = '#/' + path;
}

/** Name in the chosen language, falling back to English. */
export function nm(o) {
  if (!o) return '';
  return (app.lang === 'de' && o.nd) || (app.lang === 'fr' && o.nf) || o.n || '';
}

/** The other-language name worth showing beside the main one (English, or German on the English page). */
export function altName(o) {
  if (!o) return null;
  const main = nm(o);
  const s = app.sub === 'auto' ? (app.lang === 'en' ? 'de' : 'en') : app.sub;
  const alt = s === 'off' ? null : s === 'de' ? o.nd : s === 'fr' ? o.nf : o.n;
  return alt && alt !== main ? alt : null;
}

/** Recently opened detail pages, newest first (kept in this browser only). */
const RECENT_KEY = 'bezdb.recent';
export function remember(type, id, o) {
  try {
    const list = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]').filter((r) => !(r.t === type && String(r.id) === String(id)));
    list.unshift({ t: type, id, n: o.n, nd: o.nd, nf: o.nf, i: o.i, q: o.quality });
    localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, 12)));
  } catch { /* storage full or blocked: nothing to remember */ }
}
export function recent() {
  try { return JSON.parse(localStorage.getItem(RECENT_KEY) || '[]'); } catch { return []; }
}

/** Item watch list (Merkliste), kept in this browser. */
export function isSaved(id) {
  return app.saved.some((x) => String(x.id) === String(id));
}
export function toggleSaved(o) {
  app.saved = isSaved(o.id)
    ? app.saved.filter((x) => String(x.id) !== String(o.id))
    : [...app.saved, { id: o.id, n: o.n, nd: o.nd, nf: o.nf, i: o.i, q: o.quality ?? o.q }];
  try { localStorage.setItem('bezdb.saved', JSON.stringify(app.saved)); } catch { /* storage blocked */ }
}
export function clearSaved() {
  app.saved = [];
  try { localStorage.removeItem('bezdb.saved'); } catch { /* storage blocked */ }
}
