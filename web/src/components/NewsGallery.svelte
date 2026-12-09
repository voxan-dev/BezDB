<script>
  // Bezgelor news posts and release notes as a slim row of preview cards at the top
  // of the start page; a card opens the whole post in a popup.
  // Both come from /api/news (Pages Function, see functions/api/news.js).
  import { tx } from '../lib/i18n.js';
  import { app } from '../lib/state.svelte.js';

  let all = $state([]);
  let phase = $state('load'); // load | ok | off
  let show = $state('all');   // all | news | rel
  let cur = $state(-1);       // index in `posts` shown in the popup
  let strip = $state();
  let dlg = $state();
  let canL = $state(false), canR = $state(false);

  const posts = $derived(show === 'all' ? all : all.filter((x) => x.kind === show));
  const p = $derived(posts[cur]);

  fetch('api/news')
    .then((r) => (r.ok ? r.json() : Promise.reject()))
    .then((d) => {
      const news = (d.news || []).map((x) => ({ ...x, kind: 'news' }));
      const rel = (d.releases || []).map((x) => ({ ...x, kind: 'rel', tone: x.version ? 'rel' : 'hotfix', category: x.version ? 'Release ' + x.version : 'Hotfix' }));
      // newest first; on the same day the release notes come before the post about them
      all = [...rel, ...news].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0)).slice(0, 16);
      phase = all.length ? 'ok' : 'off';
    })
    .catch(() => { phase = 'off'; });

  function edges() {
    if (!strip) return;
    canL = strip.scrollLeft > 4;
    canR = strip.scrollLeft + strip.clientWidth < strip.scrollWidth - 4;
  }
  $effect(() => { posts; phase; requestAnimationFrame(edges); });
  const page = (dir) => strip.scrollBy({ left: dir * strip.clientWidth * 0.8, behavior: 'smooth' });

  function pick(k) { show = k; strip?.scrollTo({ left: 0 }); }
  function openAt(i) { cur = i; dlg?.showModal(); dlg?.querySelector('.body')?.scrollTo(0, 0); }
  function step(d) {
    cur = (cur + d + posts.length) % posts.length;
    dlg?.querySelector('.body')?.scrollTo(0, 0);
    strip?.children[cur]?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }
  function key(e) {
    if (e.key === 'ArrowRight') { step(1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { step(-1); e.preventDefault(); }
  }
  // a click on the dimmed backdrop closes
  function backdrop(e) { if (e.target === dlg) dlg.close(); }

  const loc = $derived(app.lang === 'de' ? 'de-DE' : app.lang === 'fr' ? 'fr-FR' : 'en-GB');
  const day = (d) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString(loc, { day: 'numeric', month: 'long', year: 'numeric' }); } catch { return d; } };
  const short = (d) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString(loc, { day: 'numeric', month: 'short' }); } catch { return d; } };
  // posted in the last three days
  const fresh = (d) => Date.now() - new Date(d + 'T00:00:00Z').getTime() < 3 * 864e5;

  const SECS = [
    ['new', { de: 'Neu', en: 'New', fr: 'Nouveau' }],
    ['improved', { de: 'Verbessert', en: 'Improved', fr: 'Amélioré' }],
    ['fixed', { de: 'Behoben', en: 'Fixed', fr: 'Corrigé' }],
    ['known', { de: 'Bekannte Probleme', en: 'Known issues', fr: 'Problèmes connus' }],
  ];
  const lbl = (o) => tx(o.de, o.en, o.fr);
</script>

{#if phase !== 'off'}
  <section class="news" aria-label={tx('Neues von Bezgelor', 'News from Bezgelor', 'Nouvelles de Bezgelor')}>
    <div class="head">
      <h2>{tx('Neues von Bezgelor', 'News from Bezgelor', 'Nouvelles de Bezgelor')}</h2>
      {#if phase === 'ok'}
        <div class="tabs" role="radiogroup">
          {#each [['all', tx('Alle', 'All', 'Tout')], ['news', 'News'], ['rel', tx('Release Notes', 'Release notes', 'Notes de version')]] as [k, l]}
            <button role="radio" aria-checked={show === k} class:on={show === k} onclick={() => pick(k)}>{l}</button>
          {/each}
        </div>
      {/if}
      <span class="links">
        <a href="https://bezgelor.com/news" target="_blank" rel="noopener">News ↗</a>
        <a href="https://bezgelor.com/community/release-notes" target="_blank" rel="noopener">{tx('Release Notes', 'Release notes', 'Notes de version')} ↗</a>
      </span>
    </div>

    <div class="row">
      {#if canL}<button class="pg l" onclick={() => page(-1)} aria-label={tx('Zurück', 'Back', 'Retour')}>‹</button>{/if}
      <div class="strip" bind:this={strip} onscroll={edges}>
        {#if phase === 'load'}
          {#each Array(6) as _}<span class="card skel"></span>{/each}
        {:else}
          {#each posts as q, i (q.kind + q.date + q.title)}
            <button class="card tone-{q.tone}" onclick={() => openAt(i)}>
              <span class="meta"><span class="cat">{q.category}</span> · {short(q.date)}{#if fresh(q.date)}<span class="new">{tx('neu', 'new', 'nouveau')}</span>{/if}</span>
              <span class="tt">{q.title}</span>
            </button>
          {/each}
        {/if}
      </div>
      {#if canR}<button class="pg r" onclick={() => page(1)} aria-label={tx('Weiter', 'More', 'Suite')}>›</button>{/if}
    </div>
  </section>
{/if}

<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
<dialog bind:this={dlg} class="pop" onclick={backdrop} onkeydown={key} onclose={() => (cur = -1)} aria-label={p?.title}>
  {#if p}
    <div class="box tone-{p.tone}">
      <header>
        <div class="meta"><span class="cat">{p.category}</span><time datetime={p.date}>{day(p.date)}</time>{#if app.lang !== 'en'}<span>· {tx('auf Englisch', 'in English', 'en anglais')}</span>{/if}</div>
        <h3>{p.title}</h3>
        <button class="x" onclick={() => dlg.close()} aria-label={tx('Schließen', 'Close', 'Fermer')}>✕</button>
      </header>
      <div class="body">
        {#if p.kind === 'news'}
          {#each p.paragraphs as para}
            <p>{#each para as part}{#if part.code}<code>{part.code}</code>{:else if part.href}<a href={part.href} target="_blank" rel="noopener">{part.t}</a>{:else}{part.t}{/if}{/each}</p>
          {/each}
        {:else}
          <div class="counts">
            {#each SECS as [k, l]}{#if p[k].length}<span class="cnt-{k}"><b>{p[k].length}</b> {lbl(l)}</span>{/if}{/each}
          </div>
          {#each SECS as [k, l]}
            {#if p[k].length}
              <h4 class="cnt-{k}">{lbl(l)}</h4>
              <ul>{#each p[k] as it}<li>{#if it.fk}<span class="fk">Field Kit {it.fk}</span>{' '}{/if}{it.t}{#if it.credit}{' '}<span class="cr">({it.credit})</span>{/if}</li>{/each}</ul>
            {/if}
          {/each}
        {/if}
      </div>
      <footer>
        {#if posts.length > 1}
          <button class="ghost" onclick={() => step(-1)}>‹ {tx('Neuer', 'Newer', 'Plus récent')}</button>
          <span class="pos">{cur + 1} / {posts.length}</span>
          <button class="ghost" onclick={() => step(1)}>{tx('Älter', 'Older', 'Plus ancien')} ›</button>
        {/if}
        <span class="grow"></span>
        {#if p.link}<a href={p.link.href} target="_blank" rel="noopener">{p.link.t}</a>{/if}
        <a href={p.url} target="_blank" rel="noopener">{tx('Auf bezgelor.com', 'On bezgelor.com', 'Sur bezgelor.com')} ↗</a>
      </footer>
    </div>
  {/if}
</dialog>

<style>
  .news { margin-bottom: 1.6rem; }
  .head { display: flex; align-items: baseline; gap: .8rem; flex-wrap: wrap; margin-bottom: .4rem; }
  .head h2 { font-size: .95rem; margin: 0; color: var(--brand); text-transform: uppercase; letter-spacing: .06em; }
  .tabs { display: flex; gap: 2px; }
  .tabs button { background: none; color: var(--muted); border: 1px solid transparent; padding: .05rem .5rem; font-size: .76rem; cursor: pointer; border-radius: var(--r); }
  .tabs button:hover { color: var(--text); }
  .tabs button.on { color: var(--text); border-color: var(--line); background: var(--surface-1); }
  .links { margin-left: auto; display: flex; gap: 1rem; font-size: .8rem; }

  .tone-cyan { --tone: var(--accent); }
  .tone-magenta { --tone: #e06ab8; }
  .tone-orange { --tone: var(--warm); }
  .tone-rel { --tone: var(--brand); }
  .tone-hotfix { --tone: var(--q3); }

  .row { position: relative; }
  .strip { display: flex; gap: 6px; overflow-x: auto; scrollbar-width: none; scroll-snap-type: x proximity; }
  .strip::-webkit-scrollbar { display: none; }
  .card {
    flex: 0 0 auto; width: 220px; height: 62px; scroll-snap-align: start; text-align: left; cursor: pointer;
    display: flex; flex-direction: column; gap: .15rem; padding: .4rem .65rem;
    background: var(--surface-1); color: var(--text-2); border: 1px solid var(--line-soft); border-left: 2px solid var(--tone, var(--line));
    border-radius: var(--r); font: inherit;
  }
  .card:hover { background: var(--surface-2); color: var(--text); border-color: var(--line); border-left-color: var(--tone); }
  .card .meta { font-size: .68rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .card .cat { color: var(--tone); }
  .new { margin-left: .4rem; color: #1a1405; background: var(--brand); padding: 0 .3rem; border-radius: var(--r); font-weight: 600; }
  .tt { font-size: .82rem; line-height: 1.25; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
  .skel { background: linear-gradient(90deg, var(--surface-1), var(--surface-2), var(--surface-1)); background-size: 200% 100%; animation: sh 1.4s linear infinite; }
  @keyframes sh { to { background-position: -200% 0; } }
  .pg { position: absolute; top: 0; bottom: 0; z-index: 1; width: 2.2rem; border: 0; cursor: pointer; font-size: 1.4rem; color: var(--text); padding: 0 .3rem; }
  .pg.l { left: 0; background: linear-gradient(90deg, var(--bg) 45%, transparent); text-align: left; }
  .pg.r { right: 0; background: linear-gradient(270deg, var(--bg) 45%, transparent); text-align: right; }
  .pg:hover { color: var(--brand); }

  /* popup */
  .pop { padding: 0; border: 0; background: none; color: var(--text); max-width: min(760px, calc(100vw - 2rem)); width: 100%; max-height: 86vh; }
  .pop:focus, .pop:focus-visible { outline: none; }
  .pop::backdrop { background: rgba(0, 0, 0, .65); }
  .box { display: flex; flex-direction: column; max-height: 86vh; background: var(--surface-1); border: 1px solid var(--line); border-top: 3px solid var(--tone); box-shadow: var(--shadow); }
  header { position: relative; padding: 1rem 3rem .7rem 1.3rem; border-bottom: 1px solid var(--line-soft); }
  header .meta { display: flex; gap: .6rem; font-size: .74rem; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
  header .cat { color: var(--tone); font-weight: 600; }
  h3 { font-size: 1.45rem; line-height: 1.15; margin: .3rem 0 0; }
  .x { position: absolute; top: .7rem; right: .7rem; background: none; border: 0; color: var(--muted); font-size: 1.1rem; cursor: pointer; padding: .3rem .45rem; }
  .x:hover { color: var(--text); }
  .body { overflow-y: auto; padding: .9rem 1.3rem .4rem; }
  .body p { margin: 0 0 .7rem; color: var(--text-2); line-height: 1.55; }
  code { font-family: var(--mono); font-size: .88em; background: var(--surface-3); padding: .05rem .3rem; border-radius: var(--r); }
  .counts { display: flex; gap: 1.1rem; flex-wrap: wrap; font-size: .82rem; color: var(--muted); margin-bottom: .3rem; }
  .counts b { font-size: 1.05rem; font-family: var(--head); }
  .cnt-new { color: var(--q3); }
  .cnt-improved b, h4.cnt-improved { color: var(--accent); }
  .cnt-fixed b, h4.cnt-fixed { color: var(--warm); }
  .cnt-known b, h4.cnt-known { color: var(--dom); }
  h4 { font-family: var(--head); font-size: .92rem; margin: .7rem 0 .25rem; text-transform: uppercase; letter-spacing: .05em; }
  ul { margin: 0 0 .5rem; padding-left: 1.1rem; color: var(--text-2); line-height: 1.5; }
  li { margin-bottom: .2rem; }
  .fk { font-size: .72rem; color: var(--violet); border: 1px solid currentColor; padding: 0 .3rem; border-radius: var(--r); white-space: nowrap; }
  .cr { color: var(--muted); font-size: .85em; }
  footer { display: flex; align-items: center; gap: .8rem; flex-wrap: wrap; padding: .6rem 1.3rem; border-top: 1px solid var(--line-soft); font-size: .85rem; }
  footer .ghost { padding: .25rem .6rem; font-size: .8rem; }
  .pos { font-size: .78rem; color: var(--muted); }
  .grow { flex: 1; }

  @media (max-width: 640px) {
    .links { margin-left: 0; }
    .card { width: 180px; }
    h3 { font-size: 1.2rem; }
  }
  @media (prefers-reduced-motion: reduce) { .skel { animation: none; } }
</style>
