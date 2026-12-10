<script>
  // "Neu auf Datacube": the latest site changes (lib/changelog.js). `rail` = fixed in the left margin (wide screens only).
  import { app } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';
  import { CHANGES } from '../lib/changelog.js';
  let { rail = false, max = 12 } = $props();
  const date = (d) => new Date(d + 'T12:00:00').toLocaleDateString({ de: 'de-DE', fr: 'fr-FR' }[app.lang] || 'en-GB', { day: 'numeric', month: 'short' });
  const text = (c) => c[app.lang] || c.en;
</script>

<aside class="news" class:rail aria-label={tx('Neu auf Datacube', 'New on Datacube', 'Nouveau sur Datacube')}>
  <h2>{tx('Neu auf Datacube', 'New on Datacube', 'Nouveau sur Datacube')}</h2>
  <ol>
    {#each CHANGES.slice(0, max) as c}
      <li><time datetime={c.date}>{date(c.date)}</time>
        {#if c.link}<a href={c.link}>{text(c)}</a>{:else}<span>{text(c)}</span>{/if}</li>
    {/each}
  </ol>
</aside>

<style>
  .news h2 { font-size: 1.05rem; margin: 0 0 .5rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); color: var(--brand); }
  ol { list-style: none; margin: 0; padding: 0; display: grid; gap: .55rem; }
  li { display: grid; grid-template-columns: 3.6rem 1fr; gap: .4rem; font-size: .84rem; line-height: 1.35; }
  time { color: var(--muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
  li a { color: var(--text-2); } li a:hover { color: var(--accent); }
  li span { color: var(--text-2); }
  /* fixed in the empty left margin; only where the margin is wide enough */
  .rail { display: none; }
  @media (min-width: 1920px) {
    .rail { display: block; position: fixed; top: 84px; width: 250px; max-height: calc(100vh - 110px); overflow-y: auto;
      left: max(16px, calc((100vw - var(--maxw)) / 2 - 290px)); z-index: 5; }
  }
</style>
