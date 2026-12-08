// Shared app state: language and the current route.

const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('bezdb.lang') : null;

export const app = $state({
  lang: ['en', 'fr'].includes(saved) ? saved : 'de',
  route: parse(location.hash),
});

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
  const alt = app.lang === 'en' ? o.nd : o.n;
  return alt && alt !== main ? alt : null;
}
