<script>
  // The game's credits ("Mitwirkende") as the client shows them, in its English, German or French version. Each
  // version has its own cast of voice actors; their parts link to the creature pages where a creature of that
  // name exists, otherwise to the search. Data: pipeline/build_credits.py -> data/credits/<en|de|fr>.json.
  // Query: ?v=<en|de|fr> (version), ?q= (filter text), ?cast=1 (only the voice cast).
  import { D } from '../lib/base.js';
  import { app } from '../lib/state.svelte.js';
  import { tx, num } from '../lib/i18n.js';

  const q0 = app.route.query;
  const VERSIONS = [['en', 'English'], ['de', 'Deutsch'], ['fr', 'Français']];
  let ver = $state(['en', 'de', 'fr'].includes(q0.get('v')) ? q0.get('v') : app.lang);
  let text = $state(q0.get('q') || '');
  let castOnly = $state(q0.get('cast') === '1');
  let doc = $state(null);
  let failed = $state(false);

  // all three versions (about 100 kB each), so a search can point to the version that has the name
  const files = new Map();
  let docs = $state({});
  for (const [v] of VERSIONS) {
    files.set(v, fetch(`${D}data/credits/${v}.json`, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
    files.get(v).then((x) => { docs[v] = x; });
  }
  $effect(() => {
    const v = ver;
    failed = false;
    files.get(v).then((x) => { if (v === ver) { doc = x; failed = !x; } });
  });

  // keep the address in step, without a new history entry per keystroke
  $effect(() => {
    const p = new URLSearchParams();
    if (ver !== app.lang) p.set('v', ver);
    if (text.trim()) p.set('q', text.trim());
    if (castOnly) p.set('cast', '1');
    const h = '#/credits' + (p.toString() ? '?' + p : '');
    if (location.hash !== h) history.replaceState(null, '', h);
  });

  const fold = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  const hit = (s, g, [p, t]) => fold(p).includes(s) || t.some((x) => fold(x).includes(s)) || fold(g.n).includes(s);
  /** entries matching the filter in another version, for the hint when this one has none */
  const elsewhere = $derived.by(() => {
    const s = fold(text.trim());
    if (!s) return [];
    return VERSIONS.filter(([k]) => k !== ver && docs[k]).map(([k, label]) => [k, label,
      docs[k].g.reduce((a, g) => a + (castOnly && !g.v ? 0 : g.c.filter((r) => hit(s, g, r)).length), 0)]).filter((x) => x[2]);
  });
  const groups = $derived.by(() => {
    if (!doc) return [];
    const s = fold(text.trim());
    const out = [];
    let lastHead = null;
    for (const g of doc.g) {
      if (castOnly && !g.v) continue;
      // all-caps groups are department headings; they are shown above the next group with matches
      const head = !g.c.length && g.n === g.n.toUpperCase() && /\p{L}/u.test(g.n);
      if (head) { lastHead = g.n; continue; }
      const rows = s ? g.c.filter((r) => hit(s, g, r)) : g.c;
      if (!rows.length && !(g.n && !s && !g.c.length)) continue;
      out.push({ ...g, c: rows, head: lastHead });
      lastHead = null;
    }
    return out;
  });
  const total = $derived(groups.reduce((a, g) => a + g.c.length, 0));
  const link = (role) => doc?.links?.[role.toLowerCase()];
  const plain = $derived(new Set(doc?.plain || []));
</script>

<div class="page">
  <h1>{tx('Mitwirkende', 'Credits', 'Générique')}</h1>
  <p class="lead">{tx(
    'Die Mitwirkenden von WildStar, wie sie im Spielclient stehen. Jede Sprachfassung hat ihre eigenen Sprecher; deren Rollen führen zur Kreatur, wo es eine gibt.',
    'The people behind WildStar, as the game client lists them. Each language version has its own voice cast; their parts lead to the creature where there is one.',
    'Les personnes derrière WildStar, telles que le client du jeu les liste. Chaque version linguistique a ses propres comédiens ; leurs rôles mènent à la créature quand elle existe.')}</p>

  <div class="bar">
    <div class="vers" role="group" aria-label={tx('Fassung', 'Version', 'Version')}>
      {#each VERSIONS as [k, label]}<button class:on={ver === k} onclick={() => (ver = k)}>{label}</button>{/each}
    </div>
    <input type="search" bind:value={text} placeholder={tx('Name oder Rolle …', 'Name or part …', 'Nom ou rôle …')} />
    <label><input type="checkbox" bind:checked={castOnly} /> {tx('Nur Sprecher', 'Voice cast only', 'Doublage seulement')}</label>
    {#if doc}<span class="muted">{num(total)} {tx('Einträge', 'entries', 'entrées')}</span>{/if}
  </div>

  {#if failed}
    <p class="muted">{tx('Die Mitwirkenden konnten nicht geladen werden.', 'The credits could not be loaded.', 'Le générique n’a pas pu être chargé.')}</p>
  {:else if !doc}
    <p class="muted">{tx('Lädt …', 'Loading …', 'Chargement …')}</p>
  {:else if !groups.length}
    <p class="muted">{tx('Keine Treffer in dieser Fassung.', 'No results in this version.', 'Aucun résultat dans cette version.')}
      {#each elsewhere as [k, label, n], i}{#if !i}{tx('Gefunden in:', 'Found in:', 'Trouvé dans :')}{/if} <button class="ghost" onclick={() => (ver = k)}>{label} ({num(n)})</button>{/each}</p>
  {:else}
    <div class="credits">
      {#each groups as g}
        {#if g.head}<h2 class="dept">{g.head}</h2>{/if}
        <section class:cast={g.v}>
          {#if g.n}<h3>{g.n}</h3>{/if}
          {#each g.c as [person, titles]}
            <div class="row">
              <span class="p">{person}</span>
              <span class="t">
                {#each titles as role, i}{#if i}<span class="sep">{', '}</span>{/if}{#if g.v && link(role)}<a href="#/creatures/{link(role)}">{role}</a>{:else if g.v && !plain.has(role.toLowerCase())}<a class="soft" href="#/search?q={encodeURIComponent(role)}">{role}</a>{:else}{role}{/if}{/each}
              </span>
            </div>
          {/each}
        </section>
      {/each}
    </div>
  {/if}
</div>

<style>
  .lead { color: var(--text-2); margin-top: -.3rem; max-width: 760px; }
  .bar { display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: center; margin: 1rem 0 1.4rem; }
  .bar input[type=search] { width: 260px; max-width: 100%; }
  .bar label { display: flex; gap: .4rem; align-items: center; font-size: .9rem; color: var(--text-2); }
  .vers { display: flex; }
  .vers button { background: var(--surface-2); color: var(--text-2); border: 1px solid var(--line); padding: .45rem .8rem; font: inherit; font-size: .88rem; cursor: pointer; }
  .vers button + button { border-left: 0; }
  .vers button.on { background: var(--brand); border-color: var(--brand); color: #1a1405; font-weight: 600; }
  .credits { max-width: 900px; }
  .dept { font-size: 1.35rem; color: var(--brand); text-align: center; margin: 2.2rem 0 .6rem; letter-spacing: .04em; }
  section { margin: 0 0 1.4rem; }
  h3 { font-size: 1.05rem; color: var(--text); text-align: center; margin: 0 0 .4rem; padding: .3rem 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
  .row { display: flex; justify-content: space-between; gap: 1.2rem; padding: .22rem .2rem; border-bottom: 1px solid var(--line-soft); font-size: .92rem; }
  .row:last-child { border-bottom: 0; }
  .p { color: var(--text); white-space: nowrap; }
  .t { color: var(--text-2); text-align: right; }
  .cast .t { max-width: 70%; }
  .soft { color: var(--text-2); text-decoration: underline dotted; text-underline-offset: 3px; }
  .sep { color: var(--muted); }
  @media (max-width: 640px) { .row { flex-direction: column; gap: 0; } .t { text-align: left; } .cast .t { max-width: none; } .p { white-space: normal; } }
</style>
