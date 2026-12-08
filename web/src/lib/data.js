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

/** A type's list as an array of objects keyed by column name. */
const lists = new Map();
export function list(type) {
  if (!lists.has(type)) {
    lists.set(type, load(`${type}/list.json`).then(({ cols, rows }) =>
      rows.map((r) => {
        const o = {};
        for (let i = 0; i < cols.length; i++) o[cols[i]] = r[i];
        return o;
      })));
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
      rows.map(([t, id, n, nd, i, q, nf]) => ({ t, id, n, nd, nf, i, q, s: (n + ' ' + (nd || '') + ' ' + (nf || '')).toLowerCase() })));
  }
  return searchIndex;
}

export function iconUrl(name) {
  return name ? `${D}icons/${name}.webp` : null;
}
