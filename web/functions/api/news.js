// Cloudflare Pages Function: GET /api/news
// Fetches the Bezgelor news posts and release notes from the public repo on
// GitHub, turns them into one JSON answer and caches it at the edge. Visitors'
// browsers only talk to datacube.nexus; GitHub sees Cloudflare, not them.
import { NEWS_SOURCE, RELEASES_SOURCE, parseNews, parseReleases } from '../../src/lib/newsparse.js';

const FRESH = 30 * 60;          // serve from cache for 30 minutes
const STALE = 7 * 24 * 60 * 60; // keep the last good copy for a week if GitHub fails

function json(body, maxAge, status = 200) {
  return new Response(body, {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': `public, max-age=${maxAge}` },
  });
}

async function load(url, parse) {
  const r = await fetch(url, { cf: { cacheTtl: 300 } });
  if (!r.ok) throw new Error('GitHub ' + r.status);
  return parse(await r.text());
}

export async function onRequestGet({ request, waitUntil }) {
  const cache = caches.default;
  const origin = new URL(request.url).origin;
  const freshKey = new Request(origin + '/api/news?fresh');
  const staleKey = new Request(origin + '/api/news?stale');

  const hit = await cache.match(freshKey);
  if (hit) return hit;

  // both sources at once; one failing still leaves the other
  const [n, r] = await Promise.allSettled([load(NEWS_SOURCE, parseNews), load(RELEASES_SOURCE, parseReleases)]);
  let old = null;
  if (n.status === 'rejected' || r.status === 'rejected') {
    const s = await cache.match(staleKey);
    old = s ? await s.json() : null;
  }
  const news = n.status === 'fulfilled' ? n.value : old?.news || [];
  const releases = r.status === 'fulfilled' ? r.value : old?.releases || [];
  if (!news.length && !releases.length) {
    return json(JSON.stringify({ news, releases, error: String(n.reason?.message || r.reason?.message) }), 60, 502);
  }
  const body = JSON.stringify({ news, releases, fetched: new Date().toISOString() });
  const complete = n.status === 'fulfilled' && r.status === 'fulfilled';
  const age = complete ? FRESH : 300;
  waitUntil(Promise.all([
    cache.put(freshKey, json(body, age)),
    complete ? cache.put(staleKey, json(body, STALE)) : null,
  ]));
  return json(body, age);
}
