<script>
  import { app, setLang } from './lib/state.svelte.js';
  import { t, L } from './lib/i18n.js';
  import { TYPES, GROUPS, TOOLS } from './lib/types.js';
  import Search from './components/Search.svelte';
  import Home from './components/Home.svelte';
  import ListPage from './components/ListPage.svelte';
  import DetailPage from './components/DetailPage.svelte';
  import Customizer from './components/Customizer.svelte';
  import MountGallery from './components/MountGallery.svelte';

  const parts = $derived(app.route.parts);
  const type = $derived(parts[0]);
  let menu = $state(null);

  $effect(() => {
    const ty = TYPES[type];
    document.title = (ty ? L(ty) + ' · ' : TOOLS[type] ? L(TOOLS[type]) + ' · ' : '') + 'Datacube';
  });
</script>

<svelte:window onclick={(e) => { if (!e.target.closest?.('.nav')) menu = null; }} />

<header class="top">
  <div class="bar">
    <a class="logo" href="#/" aria-label="Datacube">
      <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 2 29 9.5v13L16 30 3 22.5v-13z" /><path class="in" d="M16 8 23 12v8l-7 4-7-4v-8z" /></svg>
      <span>Data<b>cube</b></span>
    </a>
    <nav class="nav">
      {#each GROUPS as g}
        <div class="nav-item">
          <button class:on={menu === g.key} onclick={() => (menu = menu === g.key ? null : g.key)}>{L(g)}<span class="car">▾</span></button>
          {#if menu === g.key}
            <div class="menu" class:wide={g.key === 'database'}>
              {#each Object.entries(TYPES).filter(([, v]) => v.group === g.key) as [k, v]}
                <a href="#/{k}" onclick={() => (menu = null)}>{L(v)}</a>
              {/each}
              {#each Object.entries(TOOLS).filter(([, v]) => v.group === g.key) as [k, v]}
                <a href="#/{k}" onclick={() => (menu = null)}>{L(v)}</a>
              {/each}
            </div>
          {/if}
        </div>
      {/each}
    </nav>
    {#if parts.length}<Search />{:else}<div class="grow"></div>{/if}
    <div class="lang" role="group" aria-label="Sprache / Language">
      <button class:on={app.lang === 'de'} onclick={() => setLang('de')}>DE</button>
      <button class:on={app.lang === 'en'} onclick={() => setLang('en')}>EN</button>
    </div>
  </div>
</header>

<main>
  {#if !parts.length}
    <Home />
  {:else if type === 'customizer'}
    <Customizer />
  {:else if type === 'allmounts'}
    <MountGallery />
  {:else if TYPES[type] && parts[1]}
    {#key type + parts[1]}<DetailPage {type} id={parts[1]} />{/key}
  {:else if TYPES[type]}
    {#key type}<ListPage {type} />{/key}
  {:else}
    <p class="page">{t('notFound')}</p>
  {/if}
</main>

<footer class="foot">
  <p>{t('footer')}</p>
  <p class="muted">{t('dataNote')}</p>
</footer>

<style>
  .top { position: sticky; top: 0; z-index: 40; background: #08090a; border-bottom: 1px solid var(--line); box-shadow: 0 1px 0 rgba(0,0,0,.6); }
  .bar { max-width: var(--maxw); margin: 0 auto; display: flex; align-items: center; gap: 1.4rem; padding: .45rem 1.25rem; min-height: 56px; }
  .logo { display: flex; align-items: center; gap: .55rem; color: var(--text); font-family: var(--head); font-weight: 700; font-size: 1.25rem; letter-spacing: .06em; text-transform: uppercase; }
  .logo:hover { text-decoration: none; }
  .logo svg { width: 28px; height: 28px; } .logo path { fill: var(--accent); } .logo .in { fill: var(--bg); }
  .logo b { color: var(--accent); font-weight: 800; }
  .nav { display: flex; gap: .2rem; }
  .nav-item { position: relative; }
  .nav button { background: none; border: 0; border-bottom: 2px solid transparent; color: var(--text-2); font: inherit; font-family: var(--head); font-size: .9rem; font-weight: 600; text-transform: uppercase; letter-spacing: .08em; padding: .9rem .8rem calc(.9rem - 2px); cursor: pointer; }
  .nav button:hover, .nav button.on { color: var(--text); border-bottom-color: var(--accent); }
  .car { font-size: .7em; margin-left: .35rem; opacity: .6; }
  .menu { position: absolute; top: calc(100% + 1px); left: 0; min-width: 220px; background: var(--surface-1); border: 1px solid var(--line);
    border-radius: var(--r); padding: .4rem; box-shadow: var(--shadow); display: grid; z-index: 60; }
  .menu.wide { grid-template-columns: 1fr 1fr; min-width: 440px; }
  .menu a { padding: .5rem .7rem; border-radius: 3px; color: var(--text-2); }
  .menu a:hover { background: var(--surface-3); color: var(--text); text-decoration: none; }
  .grow { flex: 1; }
  .lang { display: flex; background: var(--surface-2); border-radius: var(--r); padding: 3px; border: 1px solid var(--line); }
  .lang button { background: none; border: 0; color: var(--muted); font: inherit; font-size: .8rem; font-weight: 600; padding: .3rem .55rem; border-radius: 3px; cursor: pointer; }
  .lang button.on { background: var(--surface-3); color: var(--text); }
  main { min-height: calc(100vh - 200px); }
  .foot { margin-top: 4rem; padding: 2rem max(1.25rem, calc((100% - var(--maxw)) / 2 + 1.25rem)) 3rem; background: #08090a; border-top: 1px solid var(--line); font-size: .85rem; color: var(--text-2); }
  .foot p { margin: .3rem 0; }
  @media (max-width: 860px) { .nav { display: none; } .bar { gap: .7rem; } }
</style>
