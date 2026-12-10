<script>
  // Patch notes (#/patchnotes): every WildStar patch note 2014–2017 from the WildStar wiki on Fandom (CC BY-SA 3.0),
  // built by pipeline/patchnotes into public/patchnotes.json. Routes: #/patchnotes (start), #/patchnotes/p/<date>,
  // #/patchnotes/t/<topic>, #/patchnotes/themen, #/patchnotes/stichwoerter, ?q= full-text search.
  // The notes themselves are English; only the frame is translated.
  import { app } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';
  import { topicName, groupName, loadNames, lookup } from '../lib/patchnames.js';

  let data = $state(null);
  let err = $state(null);
  let tab = $state('time');
  let q = $state(app.route.query.get('q') || '');
  load().then((d) => (data = d)).catch((e) => (err = e.message));
  let nready = $state(0);
  loadNames().then(() => nready++);
  const tn = (t) => (nready, topicName(t, app.lang));
  const gn = (g) => groupName(g, app.lang);
  // second language for game names inside the English notes: the page language, or the subtitle language on the English page
  const L2 = $derived(app.lang !== 'en' ? app.lang : app.sub === 'de' || app.sub === 'fr' ? app.sub : null);

  // link game names in the notes to their Datacube page and show their German/French name
  const LINKED = new Set(['spells', 'items', 'zones', 'creatures', 'mounts', 'pets', 'decor', 'achievements', 'quests']);
  function annotate(el) {
    if (!el) return;
    const loc = (e) => (L2 === 'de' ? e.nd : L2 === 'fr' ? e.nf : null);
    const tag = (e) => { const n = loc(e); if (!n || n === e.n) return null; const s = document.createElement('span'); s.className = 'loc'; s.textContent = n; return s; };
    // names the wiki links (#/w/<wiki page>): to the Datacube entry of that name, otherwise plain text
    for (const a of el.querySelectorAll('a[href^="#/w/"]')) {
      const target = decodeURIComponent(a.getAttribute('href').slice(4));
      const e = lookup(target) || lookup(a.textContent);
      if (!e) { a.replaceWith(...a.childNodes); continue; }
      a.setAttribute('href', `#/${e.t}/${e.id}`); a.className = 'dc';
      const t = tag(e); if (t) a.after(t);
    }
    if (page?.k === 's') {
      for (const st of el.querySelectorAll('li > strong')) {
        const e = lookup(st.textContent); if (!e) continue;
        const dc = [...st.parentElement.querySelectorAll('a')].find((a) => a.textContent === 'Datacube');
        if (dc) dc.setAttribute('href', `#/${e.t}/${e.id}`);
        const t = tag(e); if (t) st.after(t);
      }
      return;
    }
    for (const li of el.querySelectorAll('li')) {
      const n = li.firstChild;   // ability or item name heading a list item without a wiki link
      if (!n || n.nodeType !== 3) continue;
      const txt = n.nodeValue.trim();
      if (txt.length < 4 || txt.length > 60) continue;
      const e = lookup(txt);
      if (!e || !LINKED.has(e.t)) continue;
      const a = document.createElement('a'); a.href = `#/${e.t}/${e.id}`; a.textContent = txt; a.className = 'dc';
      const t = tag(e);
      n.replaceWith(a, ...(t ? [t] : []));
    }
  }

  const parts = $derived(app.route.parts);
  const kind = $derived(parts[1] || '');
  const pid = $derived(parts[2] || '');
  const query = $derived((app.route.query.get('q') || '').trim());
  const hl = $derived(app.route.query.get('hl') || '');

  // all = patches with notes (k 'p') and patches the wiki lists without notes (k 'm'), by date
  const all = $derived(data ? data.pages.filter((p) => p.k === 'p' || p.k === 'm').sort((a, b) => (a.d < b.d ? -1 : 1)) : []);
  const patches = $derived(all.filter((p) => p.k === 'p'));
  const missing = $derived(all.length - patches.length);
  const byKey = $derived(data ? Object.fromEntries(data.pages.map((p) => [p.k + ':' + p.id, p])) : {});
  const page = $derived(kind === 'p' ? byKey['p:' + pid] || byKey['m:' + pid] : kind === 't' ? byKey['t:' + pid] : kind === 'stichwoerter' ? byKey['s:stichwoerter'] : null);
  const idx = $derived(page?.k === 'p' || page?.k === 'm' ? all.indexOf(page) : -1);
  const drops = $derived(patches.filter((p, i) => p.n && (i === 0 || patches[i - 1].n !== p.n)));
  const years = $derived.by(() => {
    const g = [];
    for (const p of [...all].reverse()) { const y = p.d.slice(0, 4); if (g.at(-1)?.y !== y) g.push({ y, ps: [] }); g.at(-1).ps.push(p); }
    return g;
  });
  $effect(() => { if (kind === 't' || kind === 'themen' || kind === 'stichwoerter') tab = 'topic'; else if (kind === 'p') tab = 'time'; });

  const fmt = (d) => { const [y, m, t] = d.split('-'); return `${t}.${m}.${y}`; };
  const href = (p) => `#/patchnotes/${p.k === 'm' ? 'p' : p.k}/${p.id}`;

  // full-text search over all pages (lazy plain-text copy)
  let plain = null;
  const results = $derived.by(() => {
    if (!data || query.length < 2) return null;
    plain ||= data.pages.map((p) => { const t = p.h.replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/\s+/g, ' '); return { p, t, l: t.toLowerCase() }; });
    const ql = query.toLowerCase(), out = [];
    for (const e of plain) {
      let c = 0, i = e.l.indexOf(ql); const first = i;
      while (i >= 0 && c < 999) { c++; i = e.l.indexOf(ql, i + ql.length); }
      const inT = (e.p.n || e.p.t || '').toLowerCase().includes(ql);
      if (c || inT) out.push({ e, c, first, s: c + (inT ? 1000 : 0) + (e.p.k === 't' ? 0.5 : 0) });
    }
    return out.sort((a, b) => b.s - a.s);
  });
  const snip = (e, i, n) => { if (i < 0) return null; const a = Math.max(0, i - 80); return { pre: (a ? '… ' : '') + e.t.slice(a, i), hit: e.t.slice(i, i + n), post: e.t.slice(i + n, i + n + 120) + ' …' }; };
  const lab = (p) => p.k === 'p' ? tx('Patch', 'Patch', 'Patch') + ' · ' + fmt(p.d) : p.k === 't' ? tx('Thema', 'Topic', 'Thème') : tx('Verzeichnis', 'Index', 'Index');

  let tm;
  function onInput() {
    clearTimeout(tm);
    tm = setTimeout(() => { location.hash = q.trim().length >= 2 ? '#/patchnotes?q=' + encodeURIComponent(q.trim()) : '#/patchnotes'; }, 300);
  }

  // mark the search term in the opened page and scroll to the first hit
  let doc = $state(null);
  $effect(() => {
    if (!doc || !page) return;
    page; const term = hl;
    if (!term) return;
    queueMicrotask(() => {
      const re = new RegExp(term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
      const w = document.createTreeWalker(doc, NodeFilter.SHOW_TEXT), ns = [];
      while (w.nextNode()) { re.lastIndex = 0; if (re.test(w.currentNode.nodeValue)) ns.push(w.currentNode); }
      let first = null;
      for (const n of ns) {
        re.lastIndex = 0; const f = document.createDocumentFragment(), s = n.nodeValue; let last = 0, m;
        while ((m = re.exec(s))) { f.append(s.slice(last, m.index)); const mk = document.createElement('mark'); mk.textContent = m[0]; f.append(mk); first ??= mk; last = m.index + m[0].length; }
        f.append(s.slice(last)); n.replaceWith(f);
      }
      first?.scrollIntoView({ block: 'center' });
    });
  });

  // keyword index: letter buttons
  let letters = $state([]);
  $effect(() => { if (doc && page?.k === 's') queueMicrotask(() => (letters = [...doc.querySelectorAll('h2')])); else letters = []; });

  // timeline picture on the start page
  let svg = $state(null), W = $state(0), H = $state(0);
  const tl = $derived.by(() => {
    if (!all.length || !W) return null;
    const t0 = Date.parse(all[0].d), t1 = Date.parse(all.at(-1).d);
    const L = 16, R = 16, B = 30, T = 90, x = (d) => L + (Date.parse(d) - t0) / (t1 - t0) * (W - L - R);
    const mx = Math.max(...patches.map((p) => p.h.length)), bh = (p) => 4 + Math.sqrt(p.h.length / mx) * (H - B - T);
    const bw = Math.max(3, Math.min(8, (W - L - R) / all.length * 0.7));
    const dropSet = new Set(drops.map((p) => p.id));
    const bars = all.map((p) => { const h = p.k === 'm' ? 8 : bh(p); return { p, x: x(p.d) - bw / 2, y: H - B - h, w: bw, h, drop: dropSet.has(p.id), miss: p.k === 'm' }; });
    const yrs = [2015, 2016, 2017].map((y) => ({ y, x: x(y + '-01-01') }));
    const lv = [16, 34, 52, 70], last = lv.map(() => -1e9), labels = [];
    for (const p of drops) {
      const xx = x(p.d), name = W < 520 ? p.n.split(':')[0].split(' ').slice(0, 2).join(' ') : p.n, w = name.length * 7.4 + 10;
      const end = xx + w > W - 4, lx = end ? xx - w : xx;
      const k = lv.findIndex((_, i) => lx > last[i]); if (k < 0) continue; last[k] = lx + w;
      labels.push({ name, x: xx, y: lv[k], end, y2: H - B - bh(p) });
    }
    return { bars, yrs, labels, base: H - B, top: T };
  });
  $effect(() => {
    if (!svg) return;
    const ro = new ResizeObserver(() => { W = svg.clientWidth; H = svg.clientHeight; });
    ro.observe(svg);
    return () => ro.disconnect();
  });

  $effect(() => { document.title = (page ? (page.n || page.t) + ' · ' : '') + tx('Patchnotes', 'Patch notes', 'Notes de mise à jour') + ' · Datacube'; });
</script>

<script module>
  let cache = null;
  function load() {
    cache ||= fetch('patchnotes.json', { cache: 'no-cache' }).then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });
    return cache;
  }
</script>

<div class="page pn">
  <aside class="side">
    <input class="q" type="search" bind:value={q} oninput={onInput} placeholder={tx('Patchnotes durchsuchen …', 'Search patch notes …', 'Rechercher …')} aria-label={tx('Patchnotes durchsuchen', 'Search patch notes', 'Rechercher')} />
    <div class="tabs" role="tablist">
      <button role="tab" aria-selected={tab === 'time'} class:on={tab === 'time'} onclick={() => (tab = 'time')}>{tx('Zeitleiste', 'Timeline', 'Chronologie')}</button>
      <button role="tab" aria-selected={tab === 'topic'} class:on={tab === 'topic'} onclick={() => (tab = 'topic')}>{tx('Themen', 'Topics', 'Thèmes')}</button>
    </div>
    {#if data}
      <nav class="list">
        {#if tab === 'time'}
          {#each years as g}
            <h4>{g.y}</h4>
            {#each g.ps as p}<a href={href(p)} class:on={page === p} class:miss={p.k === 'm'}><span class="d">{fmt(p.d).slice(0, 6)}</span><span>{p.n || p.t}</span>{#if p.k === 'm'}<span class="c">{tx('fehlt', 'missing', 'manque')}</span>{/if}</a>{/each}
          {/each}
        {:else}
          <a href="#/patchnotes/themen" class:on={kind === 'themen'}>{tx('Alle Themen', 'All topics', 'Tous les thèmes')}</a>
          <a href="#/patchnotes/stichwoerter" class:on={kind === 'stichwoerter'}>{tx('Stichwortverzeichnis', 'Keyword index', 'Index des mots-clés')}</a>
          {#each data.groups as g}
            <h4>{gn(g.g)}</h4>
            {#each g.i as i}<a href="#/patchnotes/t/{i.id}" class:on={kind === 't' && pid === i.id}><span>{tn(i.t)}</span><span class="c">{i.c}</span></a>{/each}
          {/each}
        {/if}
      </nav>
    {/if}
  </aside>

  <section class="main">
    {#if err}
      <p class="muted">{tx('Die Patchnotes konnten nicht geladen werden', 'Could not load the patch notes', 'Chargement impossible')}: {err}</p>
    {:else if !data}
      <p class="muted">{tx('Lade Patchnotes …', 'Loading patch notes …', 'Chargement …')}</p>
    {:else if results}
      <div class="crumb"><a href="#/patchnotes">{tx('Patchnotes', 'Patch notes', 'Notes')}</a> › {tx('Suche', 'Search', 'Recherche')}</div>
      <h1 class="h">„{query}“</h1>
      <p class="muted">{results.length} {tx('Seiten', 'pages', 'pages')} · {results.reduce((a, b) => a + b.c, 0)} {tx('Treffer', 'hits', 'résultats')}</p>
      {#if !results.length}<p class="muted">{tx('Nichts gefunden. Die Patchnotes sind auf Englisch: probier den englischen Begriff, z. B. „Warrior“ statt „Krieger“.', 'Nothing found.', 'Rien trouvé. Les notes sont en anglais.')}</p>{/if}
      <ul class="res">
        {#each results.slice(0, 150) as o}
          {@const s = snip(o.e, o.first, query.length)}
          <li><a href="{href(o.e.p)}?hl={encodeURIComponent(query)}">{o.e.p.n || o.e.p.t}</a> <span class="muted">{lab(o.e.p)} · {o.c} {tx('Treffer', 'hits', 'résultats')}</span>
            {#if s}<p>{s.pre}<mark>{s.hit}</mark>{s.post}</p>{/if}</li>
        {/each}
      </ul>
    {:else if page}
      {#if page.k === 'p' || page.k === 'm'}
        <div class="crumb"><a href="#/patchnotes">{tx('Patchnotes', 'Patch notes', 'Notes')}</a> › {tx('Zeitleiste', 'Timeline', 'Chronologie')}</div>
        <h1 class="h">{page.n || page.t}</h1>
        <div class="meta"><span class="chip a">{fmt(page.d)}</span>{#if page.k === 'm'}<span class="chip miss">{tx('Keine Notizen', 'No notes', 'Pas de notes')}</span>{/if}{#if page.n}<span class="chip">{page.t}</span>{/if}{#if page.b}<span class="chip">Build {page.b}</span>{/if}{#if page.a}<span class="chip">API {page.a}</span>{/if}</div>
      {:else if page.k === 't'}
        <div class="crumb"><a href="#/patchnotes">{tx('Patchnotes', 'Patch notes', 'Notes')}</a> › <a href="#/patchnotes/themen">{tx('Themen', 'Topics', 'Thèmes')}</a></div>
        <h1 class="h">{tn(page.t)}</h1>
        {#if tn(page.t) !== page.t}<p class="muted orig">{page.t}</p>{/if}
        <p class="muted">{tx('Alle Abschnitte zu diesem Thema aus allen Patches, älteste zuerst.', 'Every section on this topic from all patches, oldest first.', 'Toutes les sections sur ce thème, de la plus ancienne à la plus récente.')}</p>
      {:else}
        <div class="crumb"><a href="#/patchnotes">{tx('Patchnotes', 'Patch notes', 'Notes')}</a></div>
        <h1 class="h">{tx('Stichwortverzeichnis', 'Keyword index', 'Index des mots-clés')}</h1>
        <div class="alpha">{#each letters as h}<button onclick={() => h.scrollIntoView({ block: 'start' })}>{h.textContent.slice(0, 1)}</button>{/each}</div>
      {/if}
      {#snippet pn()}
        {#if idx >= 0}
          <div class="pnav">
            {#if all[idx - 1]}<a href={href(all[idx - 1])}>← {fmt(all[idx - 1].d)}{all[idx - 1].n ? ' · ' + all[idx - 1].n : ''}</a>{:else}<span></span>{/if}
            {#if all[idx + 1]}<a href={href(all[idx + 1])}>{fmt(all[idx + 1].d)}{all[idx + 1].n ? ' · ' + all[idx + 1].n : ''} →</a>{/if}
          </div>
        {/if}
      {/snippet}
      {@render pn()}
      {#if page.k === 'm'}
        <p class="gap">{tx('Für diesen Patch gibt es im WildStar-Wiki keine Notizen, nur Datum, Build und API-Version aus der Patch-Übersicht. Die Originale standen in den offiziellen Foren, die mit der Abschaltung 2018 offline gingen.', 'The WildStar wiki has no notes for this patch, only the date, build and API version from its patch overview. The originals were on the official forums, which went offline when the game shut down in 2018.', 'Le wiki WildStar n’a pas de notes pour cette mise à jour, seulement la date, le build et la version de l’API. Les originaux se trouvaient sur les forums officiels, fermés en 2018.')}</p>
      {:else}
        {#key page.k + page.id + L2 + nready}<div class="doc" bind:this={doc} use:annotate>{@html page.h}</div>{/key}
      {/if}
      {@render pn()}
    {:else if kind === 'themen'}
      <div class="crumb"><a href="#/patchnotes">{tx('Patchnotes', 'Patch notes', 'Notes')}</a></div>
      <h1 class="h">{tx('Themen', 'Topics', 'Thèmes')}</h1>
      <p class="muted">{tx('Jede Themenseite sammelt alle Abschnitte mit dieser Überschrift aus allen Patches. Die Zahl nennt, in wie vielen Patches das Thema vorkommt.', 'Each topic page collects every section with that heading from all patches. The number says in how many patches it appears.', 'Chaque page de thème réunit toutes les sections portant ce titre.')}</p>
      <div class="cols">
        {#each data.groups as g}<div><h3>{gn(g.g)}</h3><div class="chips">{#each g.i as i}<a class="chip" href="#/patchnotes/t/{i.id}">{tn(i.t)} · {i.c}</a>{/each}</div></div>{/each}
      </div>
    {:else}
      <h1 class="h">{tx('WildStar-Patchnotes 2014–2017', 'WildStar patch notes 2014–2017', 'Notes de mise à jour WildStar 2014–2017')}</h1>
      <p class="muted lead">{tx(`Alle ${patches.length} Patches aus dem WildStar-Wiki, nach Datum und Thema sortiert und im Volltext durchsuchbar. Die Notizen sind auf Englisch. ${missing} frühe Patches von 2014 hat das Wiki nur in der Übersicht, ohne Notizen: sie sind grau markiert.`, `All ${patches.length} patches from the WildStar wiki, sorted by date and topic, with full-text search. ${missing} early 2014 patches appear only in the wiki’s overview, without notes: they are marked grey.`, `Les ${patches.length} mises à jour du wiki WildStar, par date et par thème. Les notes sont en anglais. ${missing} mises à jour de 2014 n’ont pas de notes : elles sont en gris.`)}</p>
      <div class="fig">
        <svg bind:this={svg} role="img" aria-label={tx('Zeitleiste aller Patches', 'Timeline of all patches', 'Chronologie')}>
          {#if tl}
            {#each tl.yrs as y}<line x1={y.x} x2={y.x} y1={tl.top - 10} y2={tl.base} class="grid" /><text x={y.x + 4} y={tl.base + 20}>{y.y}</text>{/each}
            <line x1="16" x2={W - 16} y1={tl.base} y2={tl.base} class="axis" />
            {#each tl.bars as b}<a href={href(b.p)}><rect x={b.x} y={b.y} width={b.w} height={b.h} rx="1" class:drop={b.drop} class:miss={b.miss}><title>{fmt(b.p.d)}{b.p.n ? ' · ' + b.p.n : ''}{b.miss ? ' · ' + tx('keine Notizen', 'no notes', 'pas de notes') : ''}</title></rect></a>{/each}
            {#each tl.labels as l}<line x1={l.x} x2={l.x} y1={l.y + 4} y2={l.y2} class="lead" /><text x={l.x + (l.end ? -3 : 3)} y={l.y} text-anchor={l.end ? 'end' : 'start'}>{l.name}</text>{/each}
          {/if}
        </svg>
      </div>
      <p class="muted small">{tx('Jeder Balken ist ein Patch, die Höhe zeigt den Umfang. Gelb sind die großen Content-Drops, grau die Patches ohne Notizen. Klick öffnet den Patch.', 'Each bar is a patch, its height shows the size of the notes. Yellow marks the big content drops, grey the patches without notes. Click to open.', 'Chaque barre est une mise à jour ; en jaune les grandes extensions, en gris celles sans notes.')}</p>
      <div class="cols">
        {#each data.groups.filter((g) => ['Klassen', 'Pfade', 'Raids', 'Dungeons'].includes(g.g)) as g}
          <div><h3>{gn(g.g)}</h3><div class="chips">{#each g.i as i}<a class="chip" href="#/patchnotes/t/{i.id}">{tn(i.t)}</a>{/each}</div></div>
        {/each}
      </div>
      <p><a href="#/patchnotes/themen">{tx('Alle Themen', 'All topics', 'Tous les thèmes')}</a> · <a href="#/patchnotes/stichwoerter">{tx('Stichwortverzeichnis', 'Keyword index', 'Index des mots-clés')}</a></p>
      <div class="lic muted small">{@html data.lic}</div>
    {/if}
  </section>
</div>

<style>
  .pn { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 2rem; align-items: start; padding-top: 1.2rem; }
  .side { position: sticky; top: 70px; max-height: calc(100vh - 86px); display: flex; flex-direction: column; gap: .5rem; }
  .q { width: 100%; font-size: 16px; }
  .tabs { display: flex; gap: 2px; background: var(--surface-2); border: 1px solid var(--line); border-radius: var(--r); padding: 3px; }
  .tabs button { flex: 1; background: none; border: 0; color: var(--muted); font: inherit; font-weight: 600; padding: .45rem; border-radius: 2px; cursor: pointer; min-height: 36px; }
  .tabs button.on { background: var(--surface-3); color: var(--text); }
  .list { overflow-y: auto; padding-right: .3rem; }
  .list h4 { margin: .9rem .5rem .3rem; font-family: var(--head); color: var(--brand); font-size: 1rem; font-weight: 600; }
  .list a { display: flex; gap: .6rem; align-items: baseline; padding: .32rem .5rem; border-left: 2px solid transparent; color: var(--text-2); }
  .list a:hover { background: var(--surface-2); color: var(--text); text-decoration: none; }
  .list a.on { border-left-color: var(--brand); background: var(--surface-2); color: var(--text); }
  .list .d { flex: none; width: 3.2em; color: var(--muted); font-variant-numeric: tabular-nums; font-size: .9em; }
  .list .c { margin-left: auto; color: var(--muted); font-size: .85em; }
  .main { min-width: 0; max-width: 920px; }
  .crumb { color: var(--muted); font-size: .85rem; }
  .crumb a { color: var(--muted); }
  .h { font-size: clamp(1.7rem, 3vw, 2.4rem); margin: .2rem 0 .5rem; line-height: 1.1; }
  .lead { font-size: 1rem; max-width: 65ch; }
  .small { font-size: .85rem; }
  .meta, .chips { display: flex; flex-wrap: wrap; gap: .4rem; margin: .4rem 0 1rem; }
  .chip { border: 1px solid var(--line); background: var(--surface-2); padding: .15rem .6rem; border-radius: 2px; color: var(--text-2); white-space: nowrap; font-size: .85rem; }
  a.chip:hover { border-color: var(--brand); color: var(--text); text-decoration: none; }
  .chip.a { background: var(--brand); border-color: var(--brand); color: #1a1408; font-weight: 600; }
  .pnav { display: flex; justify-content: space-between; gap: .5rem; flex-wrap: wrap; margin: .8rem 0 1.2rem; }
  .pnav a { border: 1px solid var(--line); background: var(--surface-2); padding: .5rem .8rem; color: var(--text-2); }
  .pnav a:hover { border-color: var(--brand); color: var(--text); text-decoration: none; }
  .doc { font-size: 15px; line-height: 1.6; }
  .doc :global(h2) { font-size: 1.6rem; margin: 2rem 0 .5rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); }
  .doc :global(h3) { font-size: 1.25rem; margin: 1.5rem 0 .4rem; color: var(--warm); }
  .doc :global(h4), .doc :global(h5), .doc :global(h6) { font-family: var(--head); font-size: 1.05rem; margin: 1.1rem 0 .3rem; }
  .doc :global(ul) { padding-left: 1.3em; margin: .3rem 0 .7rem; }
  .doc :global(li::marker) { color: var(--muted); }
  .doc :global(table) { border-collapse: collapse; margin: .6rem 0 1.2rem; display: block; overflow-x: auto; max-width: 100%; }
  .doc :global(td), .doc :global(th) { border: 1px solid var(--line); padding: .35rem .7rem; vertical-align: top; }
  .doc > :global(table:first-child td:first-child) { color: var(--muted); background: var(--surface-2); }
  .doc :global(.loc) { color: var(--muted); font-size: .9em; margin-left: .45em; }
  .doc :global(.loc)::before { content: '· '; }
  .orig { margin: -.3rem 0 .4rem; }
  .doc :global(hr) { border: 0; border-top: 1px solid var(--line); margin: 2rem 0 1rem; }
  .doc :global(p:has(> em:only-child)) { color: var(--muted); font-size: .85rem; margin-top: -.2rem; }
  .doc :global(em:only-child a) { color: var(--accent); }
  :global(.pn mark) { background: rgba(246, 194, 52, .3); color: inherit; padding: 0 2px; }
  .alpha { display: flex; flex-wrap: wrap; gap: 3px; position: sticky; top: 57px; background: var(--bg); padding: .5rem 0; z-index: 2; }
  .alpha button { min-width: 32px; min-height: 32px; border: 1px solid var(--line); background: var(--surface-2); color: var(--text); font: inherit; font-weight: 600; cursor: pointer; }
  .alpha button:hover { border-color: var(--brand); }
  .res { list-style: none; padding: 0; }
  .res li { padding: .7rem 0; border-bottom: 1px solid var(--line-soft); }
  .res a { font-weight: 600; font-size: 1.05rem; }
  .res p { margin: .25rem 0 0; color: var(--text-2); }
  .fig { position: relative; height: 300px; margin: 1rem 0 .4rem; background: var(--surface-1); border: 1px solid var(--line); }
  .fig svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .fig text { font-size: 12.5px; fill: var(--text-2); }
  .fig rect { fill: var(--accent); opacity: .7; }
  .fig rect.drop { fill: var(--brand); opacity: 1; }
  .fig rect.miss { fill: var(--muted); opacity: .6; }
  .list a.miss { color: var(--muted); font-style: italic; }
  .chip.miss { border-style: dashed; color: var(--muted); }
  .gap { border-left: 3px solid var(--muted); background: var(--surface-1); padding: .8rem 1rem; color: var(--text-2); max-width: 65ch; }
  .fig a:hover rect { opacity: 1; fill: var(--text); }
  .fig .grid { stroke: var(--line); }
  .fig .axis { stroke: var(--muted); }
  .fig .lead { stroke: rgba(246, 194, 52, .45); }
  .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: .2rem 2rem; margin: 1rem 0; }
  .cols h3 { margin: .8rem 0 .2rem; font-size: 1.1rem; }
  .lic { margin-top: 2rem; border-top: 1px solid var(--line); padding-top: .8rem; }
  @media (max-width: 860px) {
    .pn { grid-template-columns: minmax(0, 1fr); gap: 1rem; }
    .side { position: static; max-height: none; }
    .list { max-height: 40vh; border: 1px solid var(--line); }
    .fig { height: 240px; }
  }
</style>
