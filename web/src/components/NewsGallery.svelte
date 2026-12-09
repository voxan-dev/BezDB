<script>
  // Bezgelor news posts and release notes as one gallery at the top of the start page.
  // Both come from /api/news (Pages Function, see functions/api/news.js).
  import { onDestroy } from 'svelte';
  import { tx } from '../lib/i18n.js';
  import { app } from '../lib/state.svelte.js';

  const AUTO = 9000; // ms per slide while nobody interacts

  let all = $state([]);
  let show = $state('all'); // all | news | rel
  const posts = $derived(show === 'all' ? all : all.filter((x) => x.kind === show));
  let phase = $state('load'); // load | ok | off
  let cur = $state(0);
  let open = $state(false);   // full text shown
  let hold = $state(false);   // pointer or focus inside: no auto-advance
  let strip = $state();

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

  const reduce = typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  let timer;
  $effect(() => {
    clearInterval(timer);
    if (phase !== 'ok' || open || hold || reduce || posts.length < 2) return;
    timer = setInterval(() => go(cur + 1, false), AUTO);
    return () => clearInterval(timer);
  });
  onDestroy(() => clearInterval(timer));

  function go(i, user = true) {
    const n = posts.length;
    cur = ((i % n) + n) % n;
    if (user) open = false;
    // keep the active thumbnail in view without moving the page
    const el = strip?.children[cur];
    if (el) strip.scrollTo({ left: el.offsetLeft - strip.clientWidth / 2 + el.clientWidth / 2, behavior: reduce ? 'auto' : 'smooth' });
  }

  function key(e) {
    if (e.key === 'ArrowRight') { go(cur + 1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft') { go(cur - 1); e.preventDefault(); }
  }

  // swipe on touch screens
  let sx = null, sy = 0;
  function down(e) { if (e.pointerType !== 'mouse') { sx = e.clientX; sy = e.clientY; } }
  function up(e) {
    if (sx == null) return;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    sx = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) go(cur + (dx < 0 ? 1 : -1));
  }

  const loc = $derived(app.lang === 'de' ? 'de-DE' : app.lang === 'fr' ? 'fr-FR' : 'en-GB');
  const day = (d) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString(loc, { day: 'numeric', month: 'long', year: 'numeric' }); } catch { return d; } };
  const short = (d) => { try { return new Date(d + 'T12:00:00Z').toLocaleDateString(loc, { day: 'numeric', month: 'short' }); } catch { return d; } };
  const p = $derived(posts[cur] ?? posts[0]);
  function pick(k) { show = k; cur = 0; open = false; strip?.scrollTo({ left: 0 }); }

  // release notes: the sections in reading order, and a short preview for the closed slide
  const SECS = [
    ['new', { de: 'Neu', en: 'New', fr: 'Nouveau' }],
    ['improved', { de: 'Verbessert', en: 'Improved', fr: 'Amélioré' }],
    ['fixed', { de: 'Behoben', en: 'Fixed', fr: 'Corrigé' }],
    ['known', { de: 'Bekannte Probleme', en: 'Known issues', fr: 'Problèmes connus' }],
  ];
  const lbl = (o) => tx(o.de, o.en, o.fr);
  const preview = (r) => [...r.new, ...r.improved, ...r.fixed].slice(0, 3);
</script>

{#if phase !== 'off'}
  <section class="news" aria-roledescription="carousel" aria-label={tx('Bezgelor-Neuigkeiten', 'Bezgelor news', 'Actualités de Bezgelor')}
    onmouseenter={() => (hold = true)} onmouseleave={() => (hold = false)}
    onfocusin={() => (hold = true)} onfocusout={() => (hold = false)}>
    <div class="head">
      <h2>{tx('Neues von Bezgelor', 'News from Bezgelor', 'Nouvelles de Bezgelor')}</h2>
      {#if app.lang !== 'en'}<span class="muted lang">{tx('Beiträge auf Englisch', 'in English', 'articles en anglais')}</span>{/if}
      {#if phase === 'ok'}
        <div class="tabs" role="radiogroup">
          {#each [['all', tx('Alle', 'All', 'Tout')], ['news', 'News'], ['rel', tx('Release Notes', 'Release notes', 'Notes de version')]] as [k, l]}
            <button role="radio" aria-checked={show === k} class:on={show === k} onclick={() => pick(k)}>{l}</button>
          {/each}
        </div>
      {/if}
      <span class="all">
        <a href="https://bezgelor.com/news" target="_blank" rel="noopener">News ↗</a>
        <a href="https://bezgelor.com/community/release-notes" target="_blank" rel="noopener">{tx('Release Notes', 'Release notes', 'Notes de version')} ↗</a>
      </span>
    </div>

    {#if phase === 'load'}
      <div class="stage skel" aria-busy="true"></div>
    {:else}
      <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
      <div class="stage tone-{p.tone}" tabindex="0" role="group" aria-roledescription="slide"
        aria-label="{cur + 1} / {posts.length}: {p.title}"
        onkeydown={key} onpointerdown={down} onpointerup={up}>
        <span class="mark" aria-hidden="true">{p.category}</span>
        {#key p.kind + p.date + p.title}
          <article class="slide">
            <div class="meta"><span class="cat">{p.category}</span><time datetime={p.date}>{day(p.date)}</time></div>
            <h3><a href={p.url} target="_blank" rel="noopener">{p.title}</a></h3>
            {#if p.kind === 'news'}
              <div class:notes={open}>
              {#each open ? p.paragraphs : p.paragraphs.slice(0, 1) as para, i}
                <p class:lede={!open && i === 0}>
                  {#each para as part}{#if part.code}<code>{part.code}</code>{:else if part.href}<a href={part.href} target="_blank" rel="noopener">{part.t}</a>{:else}{part.t}{/if}{/each}
                </p>
              {/each}
              </div>
            {:else}
              <div class="counts">
                {#each SECS as [k, l]}{#if p[k].length}<span class="cnt cnt-{k}"><b>{p[k].length}</b> {lbl(l)}</span>{/if}{/each}
              </div>
              {#if open}
                <div class="notes">
                  {#each SECS as [k, l]}
                    {#if p[k].length}
                      <h4 class="cnt-{k}">{lbl(l)}</h4>
                      <ul>{#each p[k] as it}<li>{#if it.fk}<span class="fk">Field Kit {it.fk}</span>{' '}{/if}{it.t}{#if it.credit}{' '}<span class="cr">({it.credit})</span>{/if}</li>{/each}</ul>
                    {/if}
                  {/each}
                </div>
              {:else}
                <ul class="pre">{#each preview(p) as it}<li>{it.t}</li>{/each}</ul>
              {/if}
            {/if}
            <div class="acts">
              {#if (p.kind === 'news' && p.paragraphs.length > 1) || p.kind === 'rel'}
                <button class="ghost" onclick={() => (open = !open)} aria-expanded={open}>{open ? tx('Weniger', 'Less', 'Moins') : p.kind === 'rel' ? tx('Alle Änderungen', 'All changes', 'Tous les changements') : tx('Weiterlesen', 'Read more', 'Lire la suite')}</button>
              {/if}
              {#if open && p.link}<a href={p.link.href} target="_blank" rel="noopener">{p.link.t}</a>{/if}
              {#if open && p.kind === 'rel'}<a href={p.url} target="_blank" rel="noopener">{tx('Auf bezgelor.com', 'On bezgelor.com', 'Sur bezgelor.com')} ↗</a>{/if}
            </div>
          </article>
        {/key}
        {#if posts.length > 1}
          <button class="nav prev" onclick={() => go(cur - 1)} aria-label={tx('Vorheriger Beitrag', 'Previous post', 'Article précédent')}>‹</button>
          <button class="nav next" onclick={() => go(cur + 1)} aria-label={tx('Nächster Beitrag', 'Next post', 'Article suivant')}>›</button>
          {#if !open && !hold && !reduce}{#key cur}<span class="bar" style="animation-duration:{AUTO}ms"></span>{/key}{/if}
        {/if}
      </div>

      <div class="strip" bind:this={strip} role="tablist">
        {#each posts as q, i}
          <button class="thumb tone-{q.tone}" class:on={i === cur} role="tab" aria-selected={i === cur} onclick={() => go(i)}>
            <span class="tmeta">{q.category} · {short(q.date)}</span>
            <span class="tt">{q.title}</span>
          </button>
        {/each}
      </div>
    {/if}
  </section>
{/if}

<style>
  .news { margin-bottom: 2rem; --tone: var(--accent); }
  .head { display: flex; align-items: baseline; gap: .8rem; flex-wrap: wrap; margin-bottom: .55rem; }
  .head h2 { font-size: 1.05rem; margin: 0; color: var(--brand); text-transform: uppercase; letter-spacing: .06em; }
  .lang { font-size: .8rem; }
  .all { margin-left: auto; font-size: .85rem; }

  .tone-cyan { --tone: var(--accent); }
  .tone-magenta { --tone: #e06ab8; }
  .tone-orange { --tone: var(--warm); }
  .tone-rel { --tone: var(--brand); }
  .tone-hotfix { --tone: var(--q3); }
  .tabs { display: flex; gap: 2px; }
  .tabs button { background: var(--surface-1); color: var(--muted); border: 1px solid var(--line-soft); padding: .15rem .6rem; font-size: .78rem; cursor: pointer; border-radius: var(--r); }
  .tabs button:hover { color: var(--text); }
  .tabs button.on { color: var(--text); border-color: var(--brand); }
  .all { display: flex; gap: 1rem; }
  .counts { display: flex; gap: 1.1rem; flex-wrap: wrap; font-size: .82rem; color: var(--muted); margin: -.1rem 0 .55rem; }
  .cnt b { font-size: 1.05rem; font-family: var(--head); }
  .cnt-new, .cnt-new b { color: var(--q3); }
  .cnt-improved b, h4.cnt-improved { color: var(--accent); }
  .cnt-fixed b, h4.cnt-fixed { color: var(--warm); }
  .cnt-known b, h4.cnt-known { color: var(--dom); }
  h4.cnt-new { color: var(--q3); }
  .pre, .notes ul { margin: 0 0 .6rem; padding-left: 1.1rem; color: var(--text-2); line-height: 1.5; }
  .pre li { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .notes { max-height: 420px; overflow-y: auto; padding-right: .6rem; margin-bottom: .4rem; }
  .notes h4 { font-family: var(--head); font-size: .95rem; margin: .4rem 0 .25rem; text-transform: uppercase; letter-spacing: .05em; }
  .notes li { margin-bottom: .2rem; }
  .fk { font-size: .72rem; color: var(--violet); border: 1px solid currentColor; padding: 0 .3rem; border-radius: var(--r); white-space: nowrap; }
  .cr { color: var(--muted); font-size: .85em; }

  .stage {
    position: relative; overflow: hidden; min-height: 210px; outline: none;
    background:
      radial-gradient(120% 140% at 100% 0%, color-mix(in srgb, var(--tone) 16%, transparent) 0%, transparent 55%),
      linear-gradient(180deg, var(--surface-2), var(--surface-1));
    border: 1px solid var(--line); border-left: 3px solid var(--tone);
    touch-action: pan-y;
  }
  .stage:focus-visible { box-shadow: 0 0 0 2px var(--accent-soft); border-color: var(--accent); }
  .skel { background: linear-gradient(90deg, var(--surface-1), var(--surface-2), var(--surface-1)); background-size: 200% 100%; animation: sh 1.4s linear infinite; border-left-color: var(--line); }
  @keyframes sh { to { background-position: -200% 0; } }

  .mark {
    position: absolute; right: 3.2rem; bottom: -1.2rem; font-family: var(--head); font-weight: 700;
    font-size: clamp(3.5rem, 9vw, 7.5rem); line-height: 1; text-transform: uppercase; letter-spacing: .02em;
    color: var(--tone); opacity: .07; pointer-events: none; white-space: nowrap; user-select: none;
  }
  .slide { position: relative; padding: 1.2rem 3.6rem 1.1rem 3.4rem; max-width: 900px; animation: in .35s ease-out; }
  @keyframes in { from { opacity: 0; transform: translateX(14px); } }
  .meta { display: flex; gap: .8rem; font-size: .78rem; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
  .cat { color: var(--tone); font-weight: 600; }
  h3 { font-size: 1.7rem; line-height: 1.1; margin: .35rem 0 .6rem; }
  h3 a { color: var(--text); }
  h3 a:hover { color: var(--tone); text-decoration: none; }
  p { margin: 0 0 .6rem; color: var(--text-2); line-height: 1.55; }
  p.lede { display: -webkit-box; -webkit-line-clamp: 3; line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
  code { font-family: var(--mono); font-size: .88em; background: var(--surface-3); padding: .05rem .3rem; border-radius: var(--r); }
  .acts { display: flex; align-items: center; gap: 1rem; margin-top: .2rem; font-size: .88rem; }
  .acts .ghost { padding: .3rem .7rem; font-size: .82rem; }

  .nav {
    position: absolute; top: 50%; transform: translateY(-50%); width: 2.2rem; height: 3.2rem;
    background: rgba(18, 17, 16, .55); border: 1px solid var(--line); color: var(--text-2);
    font-size: 1.6rem; line-height: 1; cursor: pointer; border-radius: var(--r);
  }
  .nav:hover { color: var(--brand); border-color: var(--brand); }
  .prev { left: .5rem; opacity: 0; transition: opacity .15s; }
  .stage:hover .prev, .prev:focus-visible { opacity: 1; }
  .next { right: .6rem; }
  .bar { position: absolute; left: 0; bottom: 0; height: 2px; width: 100%; background: var(--tone); transform-origin: left; animation: grow linear forwards; opacity: .7; }
  @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }

  .strip { display: flex; gap: 2px; overflow-x: auto; scrollbar-width: thin; margin-top: 2px; }
  .thumb {
    flex: 0 0 auto; width: 210px; text-align: left; cursor: pointer; padding: .45rem .7rem .5rem;
    background: var(--surface-1); color: var(--text-2); border: 0; border-top: 2px solid transparent;
    display: flex; flex-direction: column; gap: .15rem;
  }
  .thumb:hover { background: var(--surface-2); color: var(--text); }
  .thumb.on { background: var(--surface-2); color: var(--text); border-top-color: var(--tone); }
  .tmeta { font-size: .7rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
  .thumb.on .tmeta { color: var(--tone); }
  .tt { font-size: .84rem; line-height: 1.25; display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }

  @media (max-width: 640px) {
    .slide { padding: 1rem 1rem 1rem 1.1rem; }
    h3 { font-size: 1.35rem; }
    .nav { display: none; }
    .thumb { width: 160px; }
    .all { margin-left: 0; }
  }
  @media (prefers-reduced-motion: reduce) { .slide, .skel { animation: none; } }
</style>
