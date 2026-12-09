import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { NEWS_SOURCE, RELEASES_SOURCE, parseNews, parseReleases } from './src/lib/newsparse.js';

// In production /api/news is a Cloudflare Pages Function (functions/api/news.js).
// The dev and preview servers answer it the same way, so the news gallery works locally too.
function devNews() {
  const handler = async (req, res, next) => {
    if (!req.url.startsWith('/api/news')) return next();
    try {
      const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error('GitHub ' + r.status); return r.text(); };
      const [n, r] = await Promise.all([get(NEWS_SOURCE), get(RELEASES_SOURCE)]);
      const body = JSON.stringify({ news: parseNews(n), releases: parseReleases(r), fetched: new Date().toISOString() });
      res.setHeader('content-type', 'application/json; charset=utf-8');
      res.end(body);
    } catch (e) {
      res.statusCode = 502;
      res.setHeader('content-type', 'application/json; charset=utf-8');
      res.end(JSON.stringify({ news: [], releases: [], error: String(e.message || e) }));
    }
  };
  return {
    name: 'dev-news',
    configureServer(s) { s.middlewares.use(handler); },
    configurePreviewServer(s) { s.middlewares.use(handler); },
  };
}

// Relative base so the built site works from any folder or GitHub/Cloudflare Pages path.
export default defineConfig({
  base: './',
  plugins: [svelte(), devNews()],
  build: { copyPublicDir: true, chunkSizeWarningLimit: 800 },
});
