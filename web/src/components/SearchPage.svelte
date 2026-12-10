<script>
  // #/search?q=… : every search hit, with a filter per type (the header search shows the first 40).
  import { searchAll } from '../lib/data.js';
  import { app, nm, altName, go } from '../lib/state.svelte.js';
  import { t, L, tx } from '../lib/i18n.js';
  import { TYPES } from '../lib/types.js';
  import Icon from './Icon.svelte';

  const ORDER = Object.keys(TYPES);
  let q = $state(app.route.query.get('q') || '');
  let type = $state(app.route.query.get('t') || '');
  let hits = $state([]);
  let loading = $state(false);
  let shown = $state(100);
  let timer;

  async function run() {
    loading = true;
    hits = await searchAll(q, nm, ORDER);
    loading = false;
    shown = 100;
  }
  run();

  function input() {
    clearTimeout(timer);
    timer = setTimeout(() => {
      history.replaceState(null, '', '#/search?q=' + encodeURIComponent(q.trim()) + (type ? '&t=' + type : ''));
      run();
    }, 200);
  }
  function setType(k) {
    type = k;
    shown = 100;
    history.replaceState(null, '', '#/search?q=' + encodeURIComponent(q.trim()) + (k ? '&t=' + k : ''));
  }

  const counts = $derived.by(() => {
    const c = {};
    for (const h of hits) c[h.t] = (c[h.t] || 0) + 1;
    return ORDER.filter((k) => c[k]).map((k) => [k, c[k]]);
  });
  const list = $derived(type ? hits.filter((h) => h.t === type) : hits);
</script>

<div class="page">
  <h1>{tx('Suche', 'Search', 'Recherche')}</h1>
  <!-- svelte-ignore a11y_autofocus -->
  <input type="search" bind:value={q} oninput={input} placeholder={t('search')} autofocus />
  {#if q.trim().length < 2}
    <p class="muted">{tx('Mindestens zwei Zeichen eingeben.', 'Type at least two characters.', 'Saisissez au moins deux caractères.')}</p>
  {:else if loading && !hits.length}
    <p class="muted">{t('loading')}</p>
  {:else if !hits.length}
    <p class="muted">{t('noResults')}</p>
  {:else}
    <div class="tabs">
      <button class:on={!type} onclick={() => setType('')}>{tx('Alle', 'All', 'Tous')} <b>{hits.length.toLocaleString(app.lang)}</b></button>
      {#each counts as [k, n]}
        <button class:on={type === k} onclick={() => setType(k)}>{L(TYPES[k])} <b>{n.toLocaleString(app.lang)}</b></button>
      {/each}
    </div>
    <div class="rows">
      {#each list.slice(0, shown) as r (r.t + r.id)}
        <a class="hit" href="#/{r.t}/{r.id}">
          {#if r.i || TYPES[r.t]?.icon}<Icon name={r.i} size={28} q={r.q} />{:else}<span class="dot"></span>{/if}
          <span class="name {r.q ? 'q' + r.q : ''}">{nm(r)}</span>
          {#if altName(r)}<span class="alt">{altName(r)}</span>{/if}
          <span class="type">{L(TYPES[r.t]?.one)}</span>
        </a>
      {/each}
    </div>
    {#if list.length > shown}<button class="btn more" onclick={() => (shown += 200)}>{tx('Mehr', 'More', 'Plus')} ({(list.length - shown).toLocaleString(app.lang)})</button>{/if}
  {/if}
</div>

<style>
  .page { max-width: 1000px; margin: 0 auto; padding: 1.2rem 1rem 3rem; }
  h1 { font-family: var(--head); font-weight: 600; margin: 0 0 .8rem; }
  input { width: 100%; height: 44px; font-size: 1rem; }
  .tabs { display: flex; flex-wrap: wrap; gap: .3rem; margin: .9rem 0 .6rem; }
  .tabs button { background: var(--surface-2); color: var(--text-2); border: 1px solid var(--line); border-radius: var(--r); padding: .3rem .6rem; font: inherit; font-size: .85rem; cursor: pointer; }
  .tabs button b { color: var(--muted); font-weight: 400; margin-left: .25rem; }
  .tabs button.on { border-color: var(--brand); color: var(--text); }
  .rows { display: grid; }
  .hit { display: flex; align-items: center; gap: .7rem; padding: .4rem .5rem; border-bottom: 1px solid var(--line-soft); color: var(--text); text-decoration: none; }
  .hit:hover { background: var(--surface-2); }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .alt { color: var(--muted); font-size: .85em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .type { margin-left: auto; font-size: .78rem; color: var(--muted); white-space: nowrap; padding-left: .5rem; }
  .dot { width: 28px; height: 28px; border-radius: 3px; background: var(--surface-3); flex: none; }
  .more { margin-top: .8rem; }
</style>
