<script>
  import { D } from '../lib/base.js';
  import { tx } from '../lib/i18n.js';
  // every mount item of the client (objects/mountitems.json, pipeline/build_objects.py) with its 3D model
  import { app, nm } from '../lib/state.svelte.js';
  import Icon from './Icon.svelte';
  import ModelView from './ModelView.svelte';
  import ViewTabs from './ViewTabs.svelte';

  const de = $derived(app.lang === 'de');
  let list = $state(null);
  let q = $state('');
  let sel = $state(null);
  fetch(D + 'objects/mountitems.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : [])).then((d) => {
    // one entry per name: provisionary licences and packages repeat a mount
    const seen = new Set();
    list = d.filter((m) => m.n && !seen.has(m.n) && seen.add(m.n));
    sel = list[0]?.id ?? null;
  }).catch(() => (list = []));
  const shown = $derived((list || []).filter((m) => !q || nm(m).toLowerCase().includes(q.toLowerCase()) || (m.n || '').toLowerCase().includes(q.toLowerCase()))
    .sort((a, b) => nm(a).localeCompare(nm(b))));
  const cur = $derived(list?.find((m) => m.id === sel));
</script>

<div class="page">
  <nav class="crumbs"><a href="#/">Datacube</a><span>/</span><a href="#/mounts">{tx('Reittiere', 'Mounts', 'Montures')}</a></nav>
  <div class="head">
    <h1>{tx('Alle Reittiere (3D)', 'All mounts (3D)', 'Toutes les montures (3D)')}</h1>
    <ViewTabs cur="allmounts" />
  </div>
  <p class="muted">{tx('Alle Reittier-Gegenstände aus dem Spielclient, auch die nach Jabbithole erschienenen.', 'Every mount item in the game client, including those released after Jabbithole.', 'Tous les objets de monture du client, y compris ceux sortis après Jabbithole.')}
    {list ? list.length : ''}</p>
  <div class="wrap">
    <aside class="card">
      <input type="search" placeholder={tx('Suchen …', 'Search …', 'Rechercher …')} bind:value={q} />
      <ul>
        {#each shown as m (m.id)}
          <li><button class:on={m.id === sel} onclick={() => (sel = m.id)}><Icon name={m.i} size={28} q={m.q} /><span>{nm(m)}</span></button></li>
        {/each}
      </ul>
    </aside>
    <div class="view">
      {#if cur}
        <h2 class="q{cur.q}">{nm(cur)} <span class="muted id">#{cur.id}</span></h2>
        {#key sel}<ModelView kind="mountitems" id={sel} />{/key}
      {/if}
    </div>
  </div>
</div>

<style>
  .head { display: flex; align-items: center; flex-wrap: wrap; gap: .5rem 1rem; }
  .head h1 { margin: 0; }
  .head + p { margin-top: .5rem; }
  .wrap { display: grid; grid-template-columns: minmax(240px, 320px) 1fr; gap: 1rem; align-items: start; }
  @media (max-width: 800px) { .wrap { grid-template-columns: 1fr; } }
  aside { padding: .8rem; }
  input { width: 100%; box-sizing: border-box; padding: .5rem .7rem; border-radius: 3px; border: 1px solid var(--line); background: var(--surface-2); color: var(--text); }
  ul { list-style: none; margin: .6rem 0 0; padding: 0; max-height: 70vh; overflow: auto; }
  li button { display: flex; gap: .55rem; align-items: center; width: 100%; text-align: left; background: none; border: 0; color: var(--text-2); padding: .3rem .4rem; border-radius: 3px; cursor: pointer; font: inherit; }
  li button:hover { background: var(--surface-2); }
  li button.on { background: var(--surface-3); color: var(--text); }
  h2 { margin: 0 0 .6rem; }
  .id { font-size: .8rem; font-weight: 400; }
</style>
