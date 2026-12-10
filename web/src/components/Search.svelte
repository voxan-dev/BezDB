<script>
  import { searchData, searchAll } from '../lib/data.js';
  import { app, nm, go, altName } from '../lib/state.svelte.js';
  import { t, L, tx } from '../lib/i18n.js';
  import { TYPES } from '../lib/types.js';
  import Icon from './Icon.svelte';

  let { big = false } = $props();
  let q = $state('');
  let results = $state([]);
  let open = $state(false);
  let sel = $state(0);
  let loading = $state(false);
  let timer;

  const ORDER = Object.keys(TYPES);

  let total = $state(0);
  async function run(text) {
    if (text.trim().length < 2) { results = []; total = 0; return; }
    loading = true;
    const all = await searchAll(text, nm, ORDER);
    loading = false;
    total = all.length;
    results = all.slice(0, 40);
    sel = 0;
  }

  function showAll() {
    const s = q.trim();
    open = false;
    q = '';
    results = [];
    go('search?q=' + encodeURIComponent(s));
  }

  function input() {
    open = true;
    clearTimeout(timer);
    timer = setTimeout(() => run(q), 120);
  }

  function key(e) {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey || e.shiftKey) && q.trim().length >= 2) { showAll(); e.preventDefault(); return; }
    if (!results.length) return;
    if (e.key === 'ArrowDown') { sel = Math.min(sel + 1, results.length - 1); e.preventDefault(); }
    else if (e.key === 'ArrowUp') { sel = Math.max(sel - 1, 0); e.preventDefault(); }
    else if (e.key === 'Enter') { pick(results[sel]); }
    else if (e.key === 'Escape') { open = false; }
  }

  function pick(r) {
    open = false;
    q = '';
    results = [];
    go(`${r.t}/${r.id}`);
  }
</script>

<div class="search" class:big>
  <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
  <input
    type="search" bind:value={q} oninput={input} onkeydown={key} onfocus={() => { open = true; searchData(); }}
    onblur={() => setTimeout(() => (open = false), 150)} placeholder={t('search')} aria-label={t('search')} autocomplete="off" />
  {#if open && q.trim().length >= 2}
    <div class="drop" role="listbox">
      {#if loading}<div class="empty">{t('loading')}</div>
      {:else if !results.length}<div class="empty">{t('noResults')}</div>
      {:else}
        {#each results as r, i (r.t + r.id)}
          <button class="hit" class:sel={i === sel} onmousedown={() => pick(r)} onmouseenter={() => (sel = i)} role="option" aria-selected={i === sel}>
            {#if r.i || TYPES[r.t]?.icon}<Icon name={r.i} size={28} q={r.q} />{:else}<span class="dot"></span>{/if}
            <span class="name {r.q ? 'q' + r.q : ''}">{nm(r)}</span>
            {#if altName(r)}<span class="alt">{altName(r)}</span>{/if}
            <span class="type">{L(TYPES[r.t]?.one)}</span>
          </button>
        {/each}
        <button class="all" onmousedown={showAll}>{tx('Alle Ergebnisse anzeigen', 'Show all results', 'Afficher tous les résultats')} ({total.toLocaleString(app.lang)}) →</button>
      {/if}
    </div>
  {/if}
</div>

<style>
  .search { position: relative; flex: 1; max-width: 560px; }
  .search svg { position: absolute; left: .85rem; top: 50%; width: 18px; height: 18px; transform: translateY(-50%);
    fill: none; stroke: var(--muted); stroke-width: 2; pointer-events: none; }
  input { width: 100%; height: 40px; padding: 0 1rem 0 2.6rem; border-radius: var(--r); border: 1px solid var(--line);
    background: var(--surface-2); color: var(--text); font: inherit; outline: none; transition: border-color .15s, box-shadow .15s; }
  input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
  .big { max-width: 720px; width: 100%; }
  .big input { height: 58px; font-size: 1.1rem; border-radius: var(--r); padding-left: 3.2rem; background: var(--surface-1); }
  .big svg { left: 1.15rem; width: 22px; height: 22px; }
  .drop { position: absolute; z-index: 50; top: calc(100% + 6px); left: 0; right: 0; max-height: 70vh; overflow: auto;
    background: var(--surface-1); border: 1px solid var(--line); border-radius: var(--r); padding: .35rem; box-shadow: var(--shadow); }
  .hit { display: flex; align-items: center; gap: .7rem; width: 100%; padding: .45rem .6rem; border: 0; background: none;
    color: var(--text); font: inherit; text-align: left; border-radius: var(--r); cursor: pointer; }
  .hit.sel { background: var(--surface-3); }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .alt { color: var(--muted); font-size: .85em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .type { margin-left: auto; font-size: .78rem; color: var(--muted); white-space: nowrap; padding-left: .5rem; }
  .dot { width: 28px; height: 28px; border-radius: 3px; background: var(--surface-3); flex: none; }
  .all { position: sticky; bottom: -.35rem; display: block; width: 100%; margin-top: .3rem; background: var(--surface-1) !important; padding: .55rem .6rem; border: 0; border-top: 1px solid var(--line);
    color: var(--accent); font: inherit; text-align: left; cursor: pointer; }
  .all:hover { color: var(--text); }
  .empty { padding: .8rem; color: var(--muted); }
</style>
