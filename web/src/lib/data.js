import { D } from './base.js';
// Loads the generated JSON files. Lists and detail buckets are cached per session.

const cache = new Map();

function load(path) {
  if (!cache.has(path)) {
    const p = fetch(`${D}data/${path}`, { cache: "no-cache" }).then((r) => {
      if (!r.ok) throw new Error(`${path}: ${r.status}`);
      return r.json();
    });
    p.catch(() => cache.delete(path));
    cache.set(path, p);
  }
  return cache.get(path);
}

export const meta = () => load('meta.json');

/** Entries the game marks as deprecated in any language's name ("Deprecate", "[DEPRECATED] …", "[Depricated] …")
 * stay out of lists, search and pickers; their detail page still opens from a direct link. */
const DEPRECATED = /deprecat|depricat/i;
export const isHidden = (...names) => names.some((n) => n && DEPRECATED.test(n));

/** A type's list as an array of objects keyed by column name. */
const lists = new Map();
export function list(type) {
  if (!lists.has(type)) {
    lists.set(type, load(`${type}/list.json`).then(({ cols, rows }) =>
      rows.map((r) => {
        const o = {};
        for (let i = 0; i < cols.length; i++) o[cols[i]] = r[i];
        return o;
      }).filter((o) => !isHidden(o.n, o.nd, o.nf))));
  }
  return lists.get(type);
}

export async function detail(type, id) {
  const m = await meta();
  const nb = m.types[type]?.buckets ?? 1;
  const bucket = await load(`${type}/${Number(id) % nb}.json`);
  return bucket[id] ?? null;
}

let searchIndex;
export function searchData() {
  if (!searchIndex) {
    searchIndex = load('search.json').then((rows) =>
      rows.filter((r) => !isHidden(r[2], r[3], r[6])).map(([t, id, n, nd, i, q, nf]) => ({ t, id, n, nd, nf, i, q, s: (n + ' ' + (nd || '') + ' ' + (nf || '')).toLowerCase() })));
  }
  return searchIndex;
}

/** All search hits for a text, best first (exact name, then name start, then type order). `name` gives the
 * entry's name in the current language. */
export async function searchAll(text, name, order) {
  const s = text.trim().toLowerCase();
  if (s.length < 2) return [];
  const data = await searchData();
  const words = s.split(/\s+/);
  const hits = [];
  for (const e of data) {
    if (words.every((w) => e.s.includes(w))) {
      const n = name(e).toLowerCase();
      hits.push([(n === s ? 0 : n.startsWith(s) ? 1 : 2) * 100 + order.indexOf(e.t) + n.length / 1000, e]);
    }
  }
  hits.sort((a, b) => a[0] - b[0]);
  return hits.map((h) => h[1]);
}

export function iconUrl(name) {
  return name ? `${D}icons/${name}.webp` : null;
}
