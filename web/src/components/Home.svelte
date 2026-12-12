<script>
  import { D } from '../lib/base.js';
  import Search from './Search.svelte';
  import Icon from './Icon.svelte';
  import { meta, list } from '../lib/data.js';
  import { light3D } from '../lib/device.js';
  import NewsGallery from './NewsGallery.svelte';
  import NewsRail from './NewsRail.svelte';
  import { L, num, tx } from '../lib/i18n.js';
  import { TYPES, GROUPS, TOOLS, HOME_LINKS, sections } from '../lib/types.js';
  import { app } from '../lib/state.svelte.js';
  import { nm, recent } from '../lib/state.svelte.js';

  let counts = $state({});
  let families = $state([]);
  meta().then((m) => {
    counts = Object.fromEntries(Object.entries(m.types).map(([k, v]) => [k, v.count]));
    const lk = m.lookups.item_families;
    families = Object.entries(m.itemTree || {})
      .filter(([f]) => lk[f]?.n && !/^ItemFamily-/.test(lk[f].n))
      .map(([f, cats]) => ({ id: f, o: lk[f], n: Object.values(cats).reduce((a, c) => a + c.n, 0) }))
      .sort((a, b) => b.n - a.n);
  });
  const total = $derived(Object.values(counts).reduce((a, b) => a + b, 0));
  const entries = (g) => [...Object.entries(TYPES), ...Object.entries(TOOLS)].filter(([, v]) => v.group === g);
  const seen = recent();

  // showcase: a random mount turning in 3D, with a link to its page
  let pool = $state([]);
  let pick = $state(null);
  // phones: no turning showcase (three.js and the model would load with the home page)
  if (!light3D()) Promise.all([fetch(D + 'objects/index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null), list('mounts')]).then(([idx, mounts]) => {
    if (!idx) return;
    pool = mounts.filter((m) => idx.mounts?.[m.id]).map((m) => ({ ...m, t: 'mounts' }));
    next();
  });
  function next() {
    if (!pool.length) return;
    let p; do { p = pool[Math.floor(Math.random() * pool.length)]; } while (pool.length > 1 && p === pick);
    pick = p;
  }
</script>

<div class="page home">
  <NewsGallery />
  <div class="top">
  <section class="find">
    <h1>Datacube <span class="what">{tx('Die Datenbank zu WildStar', 'The database for WildStar', 'La base de données de WildStar')}</span></h1>
    <Search big />
    <p class="hint">
      {#if total}{num(total)} {tx('Einträge aus dem Spielclient und gesammelten Spielerdaten.', 'entries from the game client and player-collected data.', 'entrées issues du client du jeu et de données collectées par les joueurs.')}{/if}
      {tx('Zum Beispiel „Augmentors“, „Klinge“ oder „Datenwürfel“.', 'For example “Augmentors”, “Blade” or “Datacube”.', 'Par exemple « Augmentors », « Lame » ou « Datacube ».')}
    </p>
  </section>
  {#if pick}
    <section class="show">
      {#key pick.t + pick.id}{#await import('./ModelView.svelte') then M}<M.default kind={pick.t} id={pick.id} bare spin height="300px" />{/await}{/key}
      <div class="cap">
        <a href="#/{pick.t}/{pick.id}">{nm(pick)}</a>
        <button class="ghost" onclick={next}>{tx('Nächstes', 'Next', 'Suivant')}</button>
      </div>
    </section>
  {/if}
  </div>

  <div class="cols">
    <section class="db">
      <h2 class="sec-h">{L(GROUPS[0])}</h2>
      <div class="secs">
        {#each sections(app.lang) as sec}
          <div class="sec">
            <h3>{L(sec)}</h3>
            <ul class="dir">
              {#each sec.entries as [k, v]}
                <li><a href="#/{k}">{L(v)}</a>{#if counts[k]}<span class="c">{num(counts[k])}</span>{/if}</li>
              {/each}
            </ul>
          </div>
        {/each}
      </div>
    </section>

    <section>
      <h2 class="sec-h">{tx('Gegenstände nach Art', 'Items by kind', 'Objets par genre')}</h2>
      <ul class="dir">
        {#each HOME_LINKS.items as l}<li><a href="#/items?{l.q}" class="hl">{L(l)}</a></li>{/each}
        {#each families as f}
          <li><a href="#/items?fam={f.id}">{nm(f.o)}</a><span class="c">{num(f.n)}</span></li>
        {/each}
      </ul>
    </section>

    <section>
      {#each GROUPS.slice(1) as g}
        <h2 class="sec-h">{L(g)}</h2>
        <ul class="dir">
          {#each entries(g.key) as [k, v]}
            <li><a href="#/{k}">{L(v)}</a>{#if counts[k]}<span class="c">{num(counts[k])}</span>{/if}</li>
          {/each}
        </ul>
      {/each}
      <h2 class="sec-h">{tx('Zuletzt angesehen', 'Recently viewed', 'Consultés récemment')}</h2>
      {#if seen.length}
        <ul class="dir recent">
          {#each seen as r}
            <li><a href="#/{r.t}/{r.id}" class={r.q ? 'q' + r.q : ''}>{#if r.i}<Icon name={r.i} size={20} q={r.q} />{/if}<span>{nm(r)}</span></a></li>
          {/each}
        </ul>
      {:else}
        <p class="muted small">{tx('Noch nichts. Geöffnete Seiten erscheinen hier.', 'Nothing yet. Pages you open show up here.', 'Rien pour l’instant. Les pages ouvertes apparaissent ici.')}</p>
      {/if}
      <!-- on wide screens the list sits in the left margin of every page instead (App.svelte) -->
      <div class="newshere"><NewsRail max={6} /></div>
    </section>
  </div>
</div>

<style>
  .home { padding-top: 2.2rem; }
  .newshere { margin-top: 1.4rem; }
  @media (min-width: 1920px) { .newshere { display: none; } }
  .top { display: grid; grid-template-columns: minmax(0, 760px) minmax(280px, 1fr); gap: 2rem; align-items: center; margin-bottom: 2rem; }
  .find { min-width: 0; }
  .show { position: relative; min-width: 0; }
  .cap { display: flex; align-items: center; justify-content: space-between; gap: 1rem; font-size: .88rem; margin-top: -.4rem; }
  .cap .ghost { padding: .25rem .6rem; font-size: .8rem; }
  @media (max-width: 960px) { .top { grid-template-columns: 1fr; } }
  h1 { font-size: 2.6rem; margin: 0 0 .7rem; line-height: 1; color: var(--brand); }
  .what { display: block; font-size: 1.1rem; color: var(--text-2); margin-top: .35rem; }
  .hint { color: var(--muted); font-size: .85rem; margin: .6rem 0 0; }
  .cols { display: grid; grid-template-columns: 2fr 1fr 1fr; gap: 2.4rem; align-items: start; }
  .sec-h:not(:first-child) { margin-top: 1.8rem; }
  .dir { list-style: none; margin: 0; padding: 0; }
  .secs { columns: 2; column-gap: 2.4rem; }
  .sec { break-inside: avoid; padding-bottom: 1rem; }
  .sec h3 { font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; color: var(--brand); margin: 0 0 .2rem; font-weight: 600; }
  .dir li { display: flex; justify-content: space-between; gap: 1rem; padding: .28rem 0; border-bottom: 1px solid var(--line-soft); break-inside: avoid; }
  .dir a { color: var(--text); }
  .dir a:hover { color: var(--accent); }
  .dir a.hl { color: var(--brand); }
  .c { color: var(--muted); font-size: .82rem; font-variant-numeric: tabular-nums; }
  .recent a { display: flex; align-items: center; gap: .5rem; min-width: 0; }
  .recent a span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .small { font-size: .85rem; }
  @media (max-width: 960px) { .cols { grid-template-columns: 1fr 1fr; } .db { grid-column: 1 / -1; } }
  @media (max-width: 600px) { .cols { grid-template-columns: 1fr; } .secs { columns: 1; } }
</style>
