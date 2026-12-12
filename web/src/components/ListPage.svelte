<script>
  import { list, meta } from '../lib/data.js';
  import { app, nm, altName } from '../lib/state.svelte.js';
  import { t, L, num, tx } from '../lib/i18n.js';
  import { TYPES, QUALITY, FACTION, SOURCES, CREATURE_FLAGS, VIEW_TABS } from '../lib/types.js';
  import ViewTabs from './ViewTabs.svelte';
  import SaveStar from './SaveStar.svelte';
  import Icon from './Icon.svelte';
  import Money from './Money.svelte';

  let { type } = $props();
  const T = TYPES[type];
  const PAGE = 50;

  let rows = $state(null);
  let lookups = $state({});
  let error = $state(null);

  // filter state, initialised from the URL
  const qs = app.route.query;
  let text = $state(qs.get('q') || '');
  let sel = $state(Object.fromEntries(T.cols.filter((c) => c.filter && c.kind !== 'quality').map((c) => [c.k, qs.get(c.k) ?? ''])));
  let quality = $state(new Set((qs.get('quality') || '').split(',').filter(Boolean).map(Number)));
  let ranges = $state(Object.fromEntries(T.cols.filter((c) => c.range).map((c) => {
    const [a = '', b = ''] = (qs.get(c.k + 'r') || '').split('-');
    return [c.k, { min: a, max: b }];
  })));
  let sort = $state(qs.get('sort') ? [qs.get('sort').replace(/^-/, ''), qs.get('sort').startsWith('-') ? -1 : 1] : T.sort || ['n', 1]);
  let page = $state(Number(qs.get('p') || 0));

  Promise.all([list(type), meta()]).then(([r, m]) => { lookups = m.lookups; rows = r; }).catch((e) => (error = e.message));

  const hasQuality = T.cols.some((c) => c.kind === 'quality');
  const visibleCols = T.cols.filter((c) => !c.hidden);

  function cellText(c, r) {
    const v = r[c.k];
    switch (c.kind) {
      case 'name': return nm(r);
      case 'lookup': { const o = lookups[c.table]?.[v]; return o ? nm(o) : v ?? ''; }
      case 'enum': return v == null ? '' : L(c.values[v]) || String(v);
      case 'fac': return v ? L(FACTION[v]) : '';
      case 'bool': return v ? '✓' : '';
      default: return v ?? '';
    }
  }

  // One test per active filter, so each select can be counted against all the *other* filters.
  const tests = $derived.by(() => {
    const out = [];
    const words = text.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (words.length) out.push(['__text', (r) => { const s = ((r.n || '') + ' ' + (r.nd || '') + ' ' + (r.nf || '')).toLowerCase(); return words.every((w) => s.includes(w)); }]);
    if (quality.size) out.push(['__quality', (r) => quality.has(r.q)]);
    for (const c of T.cols) {
      const want = sel[c.k];
      if (want === undefined || want === '') continue;
      if (c.kind === 'src' || c.kind === 'flags') out.push([c.k, (r) => (r[c.k] || '').includes(want)]);
      else out.push([c.k, (r) => String(r[c.k]) === want]);
    }
    for (const c of T.cols) {
      if (!c.range) continue;
      const { min, max } = ranges[c.k];
      if (min === '' && max === '') continue;
      out.push([c.k + '__range', (r) => r[c.k] != null && (min === '' || r[c.k] >= Number(min)) && (max === '' || r[c.k] <= Number(max))]);
    }
    return out;
  });

  // options for the select filters: values that occur in the rows the other filters leave, with counts
  const options = $derived.by(() => {
    if (!rows) return {};
    const out = {};
    for (const c of T.cols) {
      if (!c.filter || c.kind === 'quality') continue;
      const others = tests.filter(([k]) => k !== c.k).map(([, f]) => f);
      const counts = new Map();
      const multi = c.kind === 'src' || c.kind === 'flags';
      for (const r of rows) {
        if (!others.every((f) => f(r))) continue;
        if (multi) { for (const ch of r[c.k] || '') counts.set(ch, (counts.get(ch) || 0) + 1); continue; }
        const v = r[c.k];
        if (v != null && v !== '' && v !== false) counts.set(v, (counts.get(v) || 0) + 1);
      }
      if (multi) {
        const dict = c.kind === 'src' ? SOURCES : CREATURE_FLAGS;
        out[c.k] = [...counts].map(([v, n]) => ({ v, n, label: L(dict[v]) || v })).sort((a, b) => b.n - a.n);
      } else {
        out[c.k] = [...counts].map(([v, n]) => ({ v: String(v), n, label: c.kind === 'bool' ? '✓' : cellText(c, { [c.k]: v }) || String(v) }))
          .sort((a, b) => a.label.localeCompare(b.label, app.lang));
      }
    }
    return out;
  });

  const filtered = $derived.by(() => {
    if (!rows) return [];
    const fs = tests.map(([, f]) => f);
    const out = rows.filter((r) => fs.every((f) => f(r)));
    const [k, dir] = sort;
    const col = T.cols.find((c) => c.k === k);
    const numeric = col && (col.kind === 'num' || col.kind === 'money' || col.kind === 'quality');
    out.sort((a, b) => {
      if (numeric) return ((a[k] ?? -Infinity) - (b[k] ?? -Infinity)) * dir || (b.q ?? 0) - (a.q ?? 0);
      return String(col ? cellText(col, a) : nm(a)).localeCompare(String(col ? cellText(col, b) : nm(b)), app.lang) * dir;
    });
    return out;
  });

  const pages = $derived(Math.max(1, Math.ceil(filtered.length / PAGE)));
  const shown = $derived(filtered.slice(page * PAGE, page * PAGE + PAGE));

  // keep the URL in step without adding history entries
  $effect(() => {
    const p = new URLSearchParams();
    if (text) p.set('q', text);
    for (const [k, v] of Object.entries(sel)) if (v !== '') p.set(k, v);
    if (quality.size) p.set('quality', [...quality].join(','));
    for (const [k, r] of Object.entries(ranges)) if (r.min !== '' || r.max !== '') p.set(k + 'r', `${r.min}-${r.max}`);
    const def = T.sort || ['n', 1];
    if (sort[0] !== def[0] || sort[1] !== def[1]) p.set('sort', (sort[1] < 0 ? '-' : '') + sort[0]);
    if (page) p.set('p', page);
    const s = p.toString();
    history.replaceState(null, '', `#/${type}${s ? '?' + s : ''}`);
  });

  function changed() { page = 0; }
  let showF = $state(false);   // phones: the filters beyond the text box fold away
  const active = $derived(Object.values(sel).filter((v) => v !== '').length + Object.values(ranges).filter((r) => r.min !== '' || r.max !== '').length + quality.size);
  function toggleQ(q) { const s = new Set(quality); s.has(q) ? s.delete(q) : s.add(q); quality = s; changed(); }
  function setSort(k) { sort = sort[0] === k ? [k, -sort[1]] : [k, T.cols.find((c) => c.k === k)?.kind === 'num' ? -1 : 1]; changed(); }
  function reset() {
    text = ''; quality = new Set();
    for (const k in sel) sel[k] = '';
    for (const k in ranges) ranges[k] = { min: '', max: '' };
    sort = T.sort || ['n', 1]; page = 0;
  }
  function endgame() { reset(); ranges.ilvl = { min: '60', max: '' }; sort = ['ilvl', -1]; }
</script>

<div class="page">
  <div class="head">
    <h1>{L(T)}</h1>
    {#if rows}<span class="total">{num(filtered.length)} {t('of')} {num(rows.length)}</span>{/if}
    {#if VIEW_TABS[type]}<span class="vt"><ViewTabs cur={type} /></span>{/if}
  </div>

  <div class="filters card" class:open={showF}>
    <div class="trow">
      <input class="text" type="search" bind:value={text} oninput={changed} placeholder={t('filter')} />
      <button class="ftoggle ghost" aria-expanded={showF} onclick={() => (showF = !showF)}>{tx('Filter', 'Filters', 'Filtres')}{#if active} ({active}){/if} {showF ? '▴' : '▾'}</button>
    </div>
    {#each T.cols.filter((c) => c.filter && c.kind !== 'quality' && (options[c.k]?.length > 1 || sel[c.k] !== '' || !rows)) as c}
      <label class="f">
        <span>{L(c)}</span>
        <select bind:value={sel[c.k]} onchange={changed}>
          <option value="">{t('all')}</option>
          {#each options[c.k] || [] as o}<option value={o.v}>{o.label} ({num(o.n)})</option>{/each}
        </select>
      </label>
    {/each}
    {#each T.cols.filter((c) => c.range) as c}
      <label class="f range">
        <span>{L(c)}</span>
        <span class="pair">
          <input type="number" placeholder={t('min')} bind:value={ranges[c.k].min} oninput={changed} />
          <input type="number" placeholder={t('max')} bind:value={ranges[c.k].max} oninput={changed} />
        </span>
      </label>
    {/each}
    {#if hasQuality}
      <div class="qual">
        {#each Object.entries(QUALITY) as [q, v]}
          <button class="chip {v.c}" class:on={quality.has(+q)} onclick={() => toggleQ(+q)}>{L(v)}</button>
        {/each}
      </div>
    {/if}
    <div class="actions">
      {#if type === 'items'}<button class="ghost" onclick={endgame}>{tx('Endgame-Beute', 'Endgame loot', 'Butin de fin de jeu')}</button>{/if}
      <button class="ghost" onclick={reset}>{t('reset')}</button>
    </div>
  </div>

  {#if error}
    <p class="muted">{error}</p>
  {:else if !rows}
    <div class="skeleton">{#each Array(10) as _}<div></div>{/each}</div>
  {:else if T.grid}
    <div class="grid">
      {#each shown as r (r.id)}
        <a class="gcard" href="#/{type}/{r.id}">
          <Icon name={r.i} size={72} q={r.q} />
          <span class="gname">{nm(r)}</span>
          {#each visibleCols.filter((c) => c.kind !== 'name') as c}
            <span class="gmeta">{#if c.kind === 'money'}<Money v={r[c.k]} cu={r[c.cur]} />{:else}{cellText(c, r)}{/if}</span>
          {/each}
        </a>
      {/each}
    </div>
  {:else}
    <div class="table card">
      <table>
        <thead>
          <tr>
            {#each visibleCols as c}
              <th class:num={c.kind === 'num' || c.kind === 'money'} class:sorted={sort[0] === c.k}>
                <button onclick={() => setSort(c.k)}>{c.kind === 'name' ? (tx('Name', 'Name', 'Nom')) : L(c.short || c)}{#if sort[0] === c.k}<span class="arr">{sort[1] > 0 ? '▲' : '▼'}</span>{/if}</button>
              </th>
            {/each}
          </tr>
        </thead>
        <tbody>
          {#each shown as r (r.id)}
            <tr>
              {#each visibleCols as c}
                {#if c.kind === 'name'}
                  <td class="name">
                    <a href="#/{type}/{r.id}" class={r.q ? 'q' + r.q : ''}>
                      {#if T.icon}<Icon name={r.i} size={24} q={r.q} />{/if}
                      <span>{nm(r)}{#if altName(r)}<small>{altName(r)}</small>{/if}</span>
                    </a>
                    {#if type === 'items'}<SaveStar item={r} />{/if}
                  </td>
                {:else if c.kind === 'src' || c.kind === 'flags'}
                  <td><span class="tags">{#each (r[c.k] || '').split('') as ch}<span class="tag">{L((c.kind === 'src' ? SOURCES : CREATURE_FLAGS)[ch])}</span>{/each}</span></td>
                {:else if c.kind === 'money'}
                  <td class="num"><Money v={r[c.k]} cu={r[c.cur]} /></td>
                {:else if c.kind === 'num'}
                  <td class="num">{c.fmt ? c.fmt(r) : r[c.k] ?? ''}</td>
                {:else}
                  <td>{cellText(c, r)}</td>
                {/if}
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
      {#if !shown.length}<p class="empty">{t('noResults')}</p>{/if}
    </div>
  {/if}

  {#if rows && pages > 1}
    <nav class="pager">
      <button disabled={page === 0} onclick={() => { page = 0; scrollTo(0, 0); }}>«</button>
      <button disabled={page === 0} onclick={() => { page--; scrollTo(0, 0); }}>‹</button>
      <span>{page + 1} / {pages}</span>
      <button disabled={page >= pages - 1} onclick={() => { page++; scrollTo(0, 0); }}>›</button>
      <button disabled={page >= pages - 1} onclick={() => { page = pages - 1; scrollTo(0, 0); }}>»</button>
    </nav>
  {/if}
</div>

<style>
  .head { display: flex; align-items: baseline; gap: .8rem; margin: 1.4rem 0 .6rem; }
  .vt { margin-left: auto; align-self: center; }
  h1 { margin: 0; font-size: 2.2rem; line-height: 1; }
  .total { color: var(--muted); font-variant-numeric: tabular-nums; }
  .filters { display: flex; flex-wrap: wrap; gap: .7rem 1rem; align-items: flex-end; padding: .7rem 0 .9rem; margin-bottom: .4rem; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
  .text { flex: 1 1 260px; }
  .f { display: grid; gap: .3rem; font-size: .78rem; color: var(--muted); }
  .f select { min-width: 150px; max-width: 230px; }
  .pair { display: flex; gap: .35rem; } .pair input { width: 72px; }
  .qual { display: flex; flex-wrap: wrap; gap: .35rem; flex-basis: 100%; }
  .chip { border: 1px solid var(--line); background: var(--surface-2); padding: .2rem .6rem; border-radius: var(--r); font: inherit; font-size: .82rem; cursor: pointer; opacity: .65; }
  .chip.on { opacity: 1; border-color: currentColor; background: color-mix(in srgb, currentColor 14%, var(--surface-2)); }
  .q1.chip { color: var(--q1); } .q2.chip { color: var(--q2); } .q3.chip { color: var(--q3); } .q4.chip { color: var(--q4); }
  .q5.chip { color: var(--q5); } .q6.chip { color: var(--q6); } .q7.chip { color: var(--q7); }
  .actions { margin-left: auto; display: flex; gap: .5rem; }
  .table { overflow-x: auto; padding: 0; }
  table { width: 100%; border-collapse: collapse; }
  th { text-align: left; font-family: var(--head); font-size: .95rem; color: var(--text-2); font-weight: 600; border-bottom: 1px solid var(--line); white-space: nowrap; }
  th button { background: none; border: 0; color: inherit; font: inherit; padding: .45rem .6rem; cursor: pointer; width: 100%; text-align: inherit; }
  th.sorted { color: var(--text); }
  .arr { margin-left: .3rem; font-size: .7em; color: var(--brand); }
  td { padding: .22rem .6rem; border-bottom: 1px solid var(--line-soft); vertical-align: middle; font-size: .9rem; }
  tr:hover td { background: var(--surface-2); }
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  th.num button { text-align: right; }
  td.name { display: flex; align-items: center; justify-content: space-between; gap: .5rem; }
  td.name a { display: flex; align-items: center; gap: .55rem; min-width: 0; }
  td.name :global(.star) { opacity: .35; }
  tr:hover td.name :global(.star), td.name :global(.star.on) { opacity: 1; }
  td.name small { color: var(--muted); font-size: .78rem; margin-left: .5rem; }
  .tags { display: flex; flex-wrap: wrap; gap: .25rem; }
  .tag { font-size: .72rem; padding: .05rem .4rem; border-radius: var(--r); background: var(--surface-3); color: var(--text-2); white-space: nowrap; }
  .empty { padding: 1.2rem; color: var(--muted); }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: .8rem; }
  .gcard { display: flex; flex-direction: column; align-items: center; gap: .5rem; text-align: center; padding: 1.1rem .8rem; border-radius: var(--r);
    background: var(--surface-1); border: 1px solid var(--line); color: var(--text); transition: border-color .15s, transform .15s; }
  .gcard:hover { text-decoration: none; border-color: var(--text-2); background: var(--surface-2); }
  .gname { font-weight: 600; line-height: 1.25; }
  .gmeta { font-size: .8rem; color: var(--muted); }
  .pager { display: flex; justify-content: center; align-items: center; gap: .4rem; margin: 1.2rem 0; font-variant-numeric: tabular-nums; }
  .pager span { padding: 0 .8rem; color: var(--text-2); }
  .skeleton { display: grid; gap: .4rem; } .skeleton div { height: 42px; border-radius: var(--r); background: linear-gradient(90deg, var(--surface-1), var(--surface-2), var(--surface-1)); background-size: 200% 100%; animation: sh 1.2s infinite; }
  .trow { display: contents; }
  .ftoggle { display: none; }
  @media (max-width: 640px) {
    .trow { display: flex; gap: .5rem; width: 100%; } .trow .text { flex: 1; min-width: 0; }
    .ftoggle { display: block; white-space: nowrap; }
    .filters:not(.open) > :not(.trow) { display: none; }
    td { padding: .3rem .45rem; } td.name small { display: none; }
  }
  @media (max-width: 640px) { h1 { font-size: 1.5rem; } .head { flex-direction: column; gap: .2rem; } .f, .f select { width: 100%; max-width: none; } .actions { margin-left: 0; } }
  @keyframes sh { to { background-position: -200% 0; } }
</style>
