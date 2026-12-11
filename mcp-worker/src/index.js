// Datacube connector: a small MCP server (Streamable HTTP, stateless) on a Cloudflare Worker.
// Claude sends JSON-RPC messages as POST to /mcp; we answer with plain JSON.
// The data comes from the R2 bucket (binding DATA), from the files pipeline/build_mcp.py writes to mcp/.

const SITE = 'https://datacube.nexus/#/';
const VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const STOP = new Set(['of', 'the', 'a', 'an', 'and', 'der', 'die', 'das', 'des', 'den', 'dem', 'von', 'und', 'ein', 'eine',
  'de', 'la', 'le', 'les', 'du', 'et', 'un', 'une', 'en', 'l', 'd']);
const QUALITY = { 1: 'Inferior (grey)', 2: 'Average (white)', 3: 'Good (green)', 4: 'Excellent (blue)',
  5: 'Superb (purple)', 6: 'Legendary (orange)', 7: 'Artifact (pink)' };
// list column -> lookups.json table (same as LOOKUP_COLS in build_mcp.py)
const LOOKUP_COLS = { fam: 'item_families', cat: 'item_categories', typ: 'item_types', slot: 'item_slots', zone: 'zones',
  path: 'player_paths', cls: 'player_classes', skill: 'tradeskills', dtype: 'housing_decor_types',
  grp: 'achievement_groups', cur: 'currencies' };
const LOOKUP_BY_TYPE = { quests: { cat: 'quest_categories', ep: 'quest_episodes' }, spells: { cls: 'spell_classes' } };
const TYPES = ['items', 'creatures', 'quests', 'contracts', 'challenges', 'events', 'episodes', 'missions', 'spells',
  'schematics', 'achievements', 'datacubes', 'titles', 'dyes', 'factions', 'currencies', 'zones', 'pets', 'mounts',
  'flairs', 'decor', 'enhancements', 'skies'];

const LEGEND = 'Keys: n = English name, nd = German, nf = French; sd/dd/fd = German summary/description/flavor ' +
  '(sf/df/ff French), q/quality = item quality 1-7 (' + Object.entries(QUALITY).map(([k, v]) => k + ' ' + v).join(', ') +
  '), fac = faction (Exile/Dominion/Both), lvl = level, ilvl = item level, c = times seen dropping (count from the old ' +
  'Jabbithole database), a = amount, p/cu = price/currency id. References to other entries are {t: type, id, n, ...}; ' +
  'their page is ' + SITE + '<t>/<id>. Item src letters: d drop, v vendor, q quest, c crafted, b container, ' +
  'h challenge, f reputation, s salvage. Creature flags: v vendor, t trainer, r rare, h harvestable, x veteran, ' +
  'q quest giver, o object. locations = spots where a creature/object (also challenges, path missions) was ' +
  'seen in the Jabbithole archive, as [x, z] world coordinates (x grows east, z grows south, height left out), ' +
  'up to 150 per creature; mapBounds = edges of its zone map {west, north, east, south} in ' +
  'the same units, to say where on the map a spot is.';

const TOOLS = [
  {
    name: 'search',
    title: 'Search the Datacube',
    description: 'Find WildStar entries (items, creatures/NPCs, quests, spells, zones, mounts, pets, decor, ...) by name ' +
      'in English, German or French. Returns type, id, names and the Datacube link. Use get for the details. ' +
      'Full words work best; every query word must start a word of the name.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Name or part of it, e.g. "Bandit Carver" or "Kriegsschwein"' },
        type: { type: 'string', enum: TYPES, description: 'Only this type (optional)' },
        limit: { type: 'integer', minimum: 1, maximum: 50, description: 'Max results (default 15)' },
      },
      required: ['query'],
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'get',
    title: 'Show an entry',
    description: 'All data of one entry: e.g. an item with stats, drop sources, vendors and quest rewards; a creature ' +
      'with zone, level, drops, quests and the spots where it was seen (locations); a quest with givers, objectives and rewards; a zone with its creatures and ' +
      'quests. ' + LEGEND,
    inputSchema: {
      type: 'object',
      properties: {
        type: { type: 'string', enum: TYPES },
        id: { type: 'integer', description: 'The id from search, browse or a reference' },
      },
      required: ['type', 'id'],
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'browse',
    title: 'Browse and filter a list',
    description: 'List entries of one type with filters, like the tables on the site. Items are grouped by item ' +
      'category, creatures by zone, spells by class, schematics by tradeskill, achievements by group: call without ' +
      '"group" to get the groups with their ids and names, then call again with a group (id or name). ' +
      'Item quality: ' + Object.entries(QUALITY).map(([k, v]) => k + ' ' + v).join(', ') + '.',
    inputSchema: {
      type: 'object',
      properties: {
        type: { type: 'string', enum: TYPES },
        group: { type: 'string', description: 'Group id or name (items: category like "Heavy Armor", creatures: zone)' },
        name: { type: 'string', description: 'Only names containing this text (any language)' },
        level_min: { type: 'integer' },
        level_max: { type: 'integer' },
        quality: { type: 'integer', minimum: 1, maximum: 7, description: 'Items/schematics: only this quality' },
        slot: { type: 'string', description: 'Items: equipment slot name or id, e.g. "Chest", "Brust"' },
        faction: { type: 'string', enum: ['Exile', 'Dominion'], description: 'Hide entries of the other faction' },
        limit: { type: 'integer', minimum: 1, maximum: 100, description: 'Max rows (default 30)' },
      },
      required: ['type'],
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
  {
    name: 'mounts',
    title: 'Find mounts',
    description: 'All mount items in the game (about 340, ground mounts and hoverboards), optionally filtered by name ' +
      '(English, German or French). Each has its item id and Datacube link (with 3D view).',
    inputSchema: {
      type: 'object',
      properties: { name: { type: 'string' }, limit: { type: 'integer', minimum: 1, maximum: 400 } },
    },
    annotations: { readOnlyHint: true, openWorldHint: false },
  },
];

const INSTRUCTIONS = 'Datacube (' + SITE.slice(0, -3) + ') is a WildStar database (game version as of 2016, ' +
  'data from the Jabbithole archive and the game client), used for the private server Bezgelor. ' +
  'Start with search, then get. Always give the Datacube link of entries you mention. ' + LEGEND;

// ---------- reading files from R2 ----------
// Parsed files stay in memory while Cloudflare keeps this Worker instance, but at most 10 minutes,
// so a new upload (deploy\upload-data.bat) shows up without redeploying the Worker.

const TTL = 10 * 60 * 1000;
const cache = new Map();
async function file(env, key) {
  const hit = cache.get(key);
  if (hit && Date.now() - hit.t < TTL) return hit.v;
  const obj = await env.DATA.get('mcp/' + key);
  const v = obj ? await obj.json() : null;
  cache.delete(key);
  if (cache.size > 80) cache.delete(cache.keys().next().value); // forget the oldest
  cache.set(key, { v, t: Date.now() });
  return v;
}

// same as norm() in build_mcp.py: lower case, no accents, only letters/digits
function norm(s) {
  return (s || '').replace(/ß/g, 'ss').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ').trim();
}

const link = (t, id) => SITE + t + '/' + id;
const names = (o) => ({ name: o.n, name_de: o.nd || undefined, name_fr: o.nf || undefined });

// ---------- tools ----------

async function search(env, { query, type, limit = 15 }) {
  const words = norm(query).split(' ').filter((w) => w.length >= 2);
  const keyWords = words.filter((w) => !STOP.has(w));
  if (!keyWords.length) throw new Error('Please search with at least one word of 2 or more letters.');
  const meta = await file(env, 'meta.json');
  // the longest word has the smallest shard; shard key = first 3 letters, or 4 for keys that were split
  const w = keyWords.reduce((a, b) => (b.length > a.length ? b : a));
  const k3 = w.slice(0, 3);
  const key = meta.split.includes(k3) && w.length > 3 ? w.slice(0, 4) : k3;
  const rows = (await file(env, 's/' + key + '.json')) || [];
  const q = norm(query);
  const hits = [];
  for (const [t, id, n, nd, nf, ql] of rows) {
    if (type && t !== type) continue;
    const hay = [n, nd, nf].map(norm);
    const hw = hay.join(' ').split(' ');
    if (!words.every((x) => hw.some((h) => h.startsWith(x)))) continue;
    // rank: exact name 0, name starts with the query 1, otherwise 2; then shorter names first
    const rank = hay.includes(q) ? 0 : hay.some((h) => h.startsWith(q)) ? 1 : 2;
    hits.push({ rank, len: n.length, r: { type: t, id, ...names({ n, nd, nf }), quality: ql ?? undefined, url: link(t, id) } });
  }
  hits.sort((a, b) => a.rank - b.rank || a.len - b.len);
  const max = Math.min(Math.max(1, limit), 50);
  return { total: hits.length, results: hits.slice(0, max).map((h) => h.r),
    note: hits.length > max ? `Showing ${max} of ${hits.length}. Add words or a type to narrow it down.` : undefined };
}

async function get(env, { type, id }) {
  const meta = await file(env, 'meta.json');
  const tm = meta.types[type];
  if (!tm) throw new Error('Unknown type ' + type);
  const recs = await file(env, `d/${type}/${Number(id) % tm.files}.json`);
  const rec = recs && recs[String(id)];
  if (!rec) throw new Error(`No ${type} with id ${id}. Use search to find the id.`);
  return { ...rec, type, url: link(type, id) };
}

async function browse(env, a) {
  const { type, limit = 30 } = a;
  if (!TYPES.includes(type)) throw new Error('Unknown type ' + type);
  const [g, lk] = await Promise.all([file(env, `l/${type}/_groups.json`), file(env, 'lookups.json')]);
  const cols = { ...LOOKUP_COLS, ...LOOKUP_BY_TYPE[type] };
  const label = (col, v) => lk[cols[col]]?.[String(v)]?.n;
  const lvMin = a.level_min ?? -Infinity, lvMax = a.level_max ?? Infinity;

  let group;
  if (g.groupBy) {
    if (a.group == null || a.group === '') {
      return { type, groupBy: g.groupBy, note: 'Call browse again with one of these groups.',
        groups: g.groups.map((e) => ({ group: e.group, name: e.n, name_de: e.nd || undefined, count: e.count })) };
    }
    const s = norm(String(a.group));
    group = g.groups.find((e) => e.group === String(a.group)) ||
      g.groups.find((e) => [e.n, e.nd, e.nf].some((x) => norm(x) === s)) ||
      g.groups.find((e) => [e.n, e.nd, e.nf].some((x) => x && norm(x).includes(s)));
    if (!group) throw new Error(`No ${g.groupBy} group "${a.group}" in ${type}. Call browse without group for the list.`);
  } else {
    group = g.groups[0];
  }

  // which files: the group, or the level bands of the group that overlap the level range (at most 3)
  let keys, note;
  if (group.bands) {
    let bands = Object.keys(group.bands).map(Number)
      .filter((b) => b < 0 ? a.level_min == null && a.level_max == null : b + 9 >= lvMin && b <= lvMax)
      .sort((x, y) => y - x);
    if (bands.length > 3) {
      note = `Large group: only levels ${bands[2]}-${bands[0] + 9} searched. Use level_min/level_max for others.`;
      bands = bands.slice(0, 3);
    }
    keys = bands.map((b) => `l/${type}/${group.group}~${b}.json`);
  } else {
    keys = [`l/${type}/${group.group}.json`];
  }
  let rows = (await Promise.all(keys.map((k) => file(env, k)))).flat().filter(Boolean);

  const lv = (r) => r[g.levelCol];
  const nm = a.name && norm(a.name);
  let slot = a.slot;
  if (slot != null && isNaN(Number(slot))) {
    const s = norm(slot);
    slot = Object.entries(lk.item_slots || {}).find(([, v]) => [v.n, v.nd, v.nf].some((x) => norm(x) === s))?.[0];
    if (slot == null) throw new Error(`Unknown slot "${a.slot}".`);
  }
  rows = rows.filter((r) =>
    (lv(r) == null || (lv(r) >= lvMin && lv(r) <= lvMax)) &&
    (a.quality == null || (r.q ?? r.quality) === a.quality) &&
    (slot == null || String(r.slot) === String(slot)) &&
    (!a.faction || !r.fac || r.fac === a.faction || r.fac === 'Both') &&
    (!nm || [r.n, r.nd, r.nf].some((x) => x && norm(x).includes(nm))));
  rows.sort((x, y) => (lv(y) ?? 0) - (lv(x) ?? 0) || String(x.n).localeCompare(String(y.n)));

  const max = Math.min(Math.max(1, limit), 100);
  const out = rows.slice(0, max).map((r) => {
    const o = { id: r.id, ...names(r), url: link(type, r.id) };
    for (const [k, v] of Object.entries(r)) {
      if (['id', 'n', 'nd', 'nf'].includes(k)) continue;
      o[k] = v;
      if (cols[k] && label(k, v)) o[k + 'Name'] = label(k, v);
    }
    return o;
  });
  return { type, group: group.group, groupName: group.n, total: rows.length, rows: out,
    note: [note, rows.length > max ? `Showing ${max} of ${rows.length}.` : null].filter(Boolean).join(' ') || undefined };
}

async function mounts(env, { name, limit = 400 }) {
  const all = (await file(env, 'mounts.json')) || [];
  const s = name && norm(name);
  const hits = all.filter((m) => !s || [m.n, m.nd, m.nf].some((x) => x && norm(x).includes(s)));
  return { total: hits.length,
    mounts: hits.slice(0, limit).map((m) => ({ id: m.id, ...names(m), quality: m.q, url: link('items', m.id) })) };
}

const HANDLERS = { search, get, browse, mounts };

// ---------- MCP / JSON-RPC ----------

async function rpc(env, msg) {
  const { id, method, params = {} } = msg;
  const ok = (result) => ({ jsonrpc: '2.0', id, result });
  const fail = (code, message) => ({ jsonrpc: '2.0', id: id ?? null, error: { code, message } });
  if (msg.jsonrpc !== '2.0' || typeof method !== 'string') return fail(-32600, 'Invalid request');
  if (id === undefined) return null; // a notification (e.g. notifications/initialized): no answer

  switch (method) {
    case 'initialize':
      return ok({
        protocolVersion: VERSIONS.includes(params.protocolVersion) ? params.protocolVersion : VERSIONS[0],
        capabilities: { tools: {} },
        serverInfo: { name: 'datacube', title: 'Datacube (WildStar database)', version: '1.0.0' },
        instructions: INSTRUCTIONS,
      });
    case 'ping':
      return ok({});
    case 'tools/list':
      return ok({ tools: TOOLS });
    case 'tools/call': {
      const h = HANDLERS[params.name];
      if (!h) return fail(-32602, 'Unknown tool ' + params.name);
      try {
        const res = await h(env, params.arguments || {});
        let text = JSON.stringify(res);
        if (text.length > 80000) text = text.slice(0, 80000) + ' …[cut, ask for less]';
        return ok({ content: [{ type: 'text', text }] });
      } catch (e) {
        // tool errors go back to Claude as a normal result, so it can try again
        return ok({ content: [{ type: 'text', text: String(e.message || e) }], isError: true });
      }
    }
    default:
      return fail(-32601, 'Method not found: ' + method);
  }
}

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Session-Id, Mcp-Protocol-Version, Authorization',
  'Access-Control-Expose-Headers': 'Mcp-Session-Id',
};

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...CORS } });

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    if (url.pathname !== '/mcp') {
      return new Response('Datacube MCP server. Connector URL: ' + url.origin + '/mcp\n',
        { headers: { 'Content-Type': 'text/plain; charset=utf-8', ...CORS } });
    }
    // no server-to-client stream (GET) and no sessions (DELETE) in this stateless server
    if (request.method !== 'POST') return new Response('Method Not Allowed', { status: 405, headers: { Allow: 'POST', ...CORS } });

    let body;
    try {
      body = await request.json();
    } catch {
      return json({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }, 400);
    }
    const batch = Array.isArray(body);
    const answers = (await Promise.all((batch ? body : [body]).map((m) => rpc(env, m)))).filter(Boolean);
    if (!answers.length) return new Response(null, { status: 202, headers: CORS });
    return json(batch ? answers : answers[0]);
  },
};
