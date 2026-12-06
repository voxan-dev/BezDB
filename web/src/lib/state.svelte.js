// Shared app state: language and the current route.

const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('bezdb.lang') : null;

export const app = $state({
  lang: saved === 'en' ? 'en' : 'de',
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
  return (app.lang === 'de' && o.nd) || o.n || '';
}
