// Bezgelor news and release notes, read from the public jrimmer/bezgelor repo.
// News: the portal's source file apps/bezgelor_portal/lib/bezgelor_portal_web/news.ex.
// Release notes: apps/bezgelor_world/priv/release_notes.json (also feeds /community/release-notes).
// The posts there are a plain Elixir literal: maps, lists, tuples, strings,
// atoms and ~D dates. This is a small reader for exactly that subset, so the
// Datacube can show the same posts as bezgelor.com without scraping HTML.
// Used by the Cloudflare Pages Function (functions/api/news.js) and by the
// Vite dev server.

export const NEWS_SOURCE = 'https://raw.githubusercontent.com/jrimmer/bezgelor/main/apps/bezgelor_portal/lib/bezgelor_portal_web/news.ex';
export const RELEASES_SOURCE = 'https://raw.githubusercontent.com/jrimmer/bezgelor/main/apps/bezgelor_world/priv/release_notes.json';
export const SITE = 'https://bezgelor.com';
export const DISCORD = 'https://discord.gg/HfWATTNQnk';

/** Parse the `@posts [...]` literal; returns posts newest first, ready for JSON. */
export function parseNews(src) {
  const at = src.indexOf('@posts');
  if (at < 0) throw new Error('no @posts in news.ex');
  const r = new Reader(src, src.indexOf('[', at));
  const raw = r.value();
  if (!Array.isArray(raw)) throw new Error('@posts is not a list');
  const posts = raw.filter((p) => p && typeof p === 'object' && p.title).map(clean);
  posts.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  return posts;
}

/** Release notes JSON -> newest `max` releases, each line as {t, credit}. */
export function parseReleases(text, max = 10) {
  const raw = JSON.parse(text);
  if (!Array.isArray(raw)) throw new Error('release notes are not a list');
  const line = (x, fk) => {
    const o = typeof x === 'string' ? { t: x } : { t: String(x?.text ?? ''), credit: x?.credit || undefined };
    if (fk) o.fk = fk;
    return o;
  };
  return raw
    .filter((e) => e && e.date && e.title)
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0))
    .slice(0, max)
    .map((e) => {
      const fk = e.field_kit || {};
      const sec = (k) => [...(e[k] || []).map((x) => line(x)), ...(fk[k] || []).map((x) => line(x, fk.version))];
      return {
        version: e.version || null,
        date: String(e.date),
        title: String(e.title),
        new: sec('new'),
        improved: sec('improved'),
        fixed: sec('fixed'),
        known: (e.known_issues || []).map((x) => line(x)),
        url: SITE + '/community/release-notes',
      };
    });
}

// absolute links: paths on the portal point to bezgelor.com
const abs = (h) => (/^https?:\/\//.test(h) ? h : SITE + (h.startsWith('/') ? '' : '/') + h);

// one paragraph part -> {t: text} | {code} | {href, t}
function part(p) {
  if (typeof p === 'string') return { t: p };
  if (p && p.tuple) {
    const [kind, a, b] = p.tuple;
    if (kind === 'code') return { code: String(a) };
    if (kind === 'link') return { href: abs(String(a)), t: String(b) };
    if (kind === 'discord') return { href: DISCORD, t: String(a) };
    return { t: String(p.tuple.slice(1).find((x) => typeof x === 'string') ?? '') };
  }
  return { t: '' };
}

function clean(p) {
  const link = p.link && p.link.tuple ? { href: abs(String(p.link.tuple[0])), t: String(p.link.tuple[1]) } : null;
  return {
    id: String(p.id ?? ''),
    date: String(p.date ?? ''),
    category: String(p.category ?? ''),
    tone: String(p.tone ?? ''),
    title: String(p.title),
    paragraphs: (p.paragraphs || []).map((para) => (Array.isArray(para) ? para : [para]).map(part)),
    link,
    url: SITE + '/news' + (p.id ? '#post-' + p.id : ''),
  };
}

class Reader {
  constructor(s, i) { this.s = s; this.i = i; }
  fail(m) { throw new Error(m + ' at ' + this.i); }
  ws() {
    const s = this.s;
    for (;;) {
      const c = s[this.i];
      if (c === ' ' || c === '\n' || c === '\r' || c === '\t' || c === ',') this.i++;
      else if (c === '#') { while (this.i < s.length && s[this.i] !== '\n') this.i++; }
      else return;
    }
  }
  value() {
    this.ws();
    const s = this.s, c = s[this.i];
    if (c === '[') return this.seq(']', true);
    if (c === '{') return { tuple: this.seq('}', false) };
    if (c === '%' && s[this.i + 1] === '{') { this.i++; return this.map(); }
    if (c === '"') return this.concat(this.str());
    if (c === ':') { this.i++; if (s[this.i] === '"') return this.str(); return this.word(); }
    if (c === '~') return this.sigil();
    if (c === '-' || (c >= '0' && c <= '9')) { const m = /^-?[\d_]+(\.\d+)?/.exec(s.slice(this.i, this.i + 40)); this.i += m[0].length; return Number(m[0].replace(/_/g, '')); }
    const w = this.word();
    if (w === 'nil') return null;
    if (w === 'true') return true;
    if (w === 'false') return false;
    this.fail('unexpected "' + w + '"');
  }
  // "a" <> "b" string concatenation
  concat(v) {
    for (;;) {
      const save = this.i; this.ws();
      if (this.s.startsWith('<>', this.i)) { this.i += 2; this.ws(); v += this.str(); } else { this.i = save; return v; }
    }
  }
  word() {
    const m = /^[A-Za-z_][\w.?!]*/.exec(this.s.slice(this.i, this.i + 80));
    if (!m) this.fail('bad token');
    this.i += m[0].length;
    return m[0];
  }
  str() {
    const s = this.s;
    if (s.startsWith('"""', this.i)) this.fail('heredoc not supported');
    this.i++;
    let out = '';
    for (;;) {
      const c = s[this.i++];
      if (c === undefined) this.fail('unterminated string');
      if (c === '"') return out;
      if (c === '\\') {
        const e = s[this.i++];
        out += e === 'n' ? '\n' : e === 't' ? '\t' : e === 'r' ? '\r' : e;
      } else if (c === '#' && s[this.i] === '{') this.fail('interpolation not supported');
      else out += c;
    }
  }
  sigil() {
    // ~D[2026-11-28], ~s(...) and friends: return the raw contents
    this.i++;
    this.i++; // sigil letter
    const open = this.s[this.i], close = { '[': ']', '(': ')', '{': '}', '<': '>', '"': '"', '|': '|', '/': '/' }[open];
    if (!close) this.fail('bad sigil');
    const end = this.s.indexOf(close, this.i + 1);
    const v = this.s.slice(this.i + 1, end);
    this.i = end + 1;
    while (/[a-z]/.test(this.s[this.i])) this.i++; // modifiers
    return v;
  }
  seq(close, isList) {
    this.i++;
    const out = [];
    for (;;) {
      this.ws();
      if (this.s[this.i] === close) { this.i++; return out; }
      // keyword list entry `key: value` inside a list -> {key: value}
      const kw = isList && /^[a-z_]\w*:\s/.exec(this.s.slice(this.i, this.i + 60));
      if (kw) { const k = kw[0].slice(0, kw[0].indexOf(':')); this.i += kw[0].length; out.push({ [k]: this.value() }); }
      else out.push(this.value());
    }
  }
  map() {
    this.i++;
    const out = {};
    for (;;) {
      this.ws();
      if (this.s[this.i] === '}') { this.i++; return out; }
      const m = /^([a-z_]\w*[?!]?):\s/.exec(this.s.slice(this.i, this.i + 60));
      if (m) { this.i += m[0].length; out[m[1]] = this.value(); continue; }
      const k = this.value(); this.ws();
      if (!this.s.startsWith('=>', this.i)) this.fail('expected =>');
      this.i += 2;
      out[typeof k === 'string' ? k : JSON.stringify(k)] = this.value();
    }
  }
}
