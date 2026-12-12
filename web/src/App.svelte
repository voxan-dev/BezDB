<script>
  import { app, setLang, setSub } from './lib/state.svelte.js';
  import { t, L, tx } from './lib/i18n.js';
  import { TYPES, GROUPS, TOOLS, sections } from './lib/types.js';
  import Search from './components/Search.svelte';
  import Home from './components/Home.svelte';
  import ListPage from './components/ListPage.svelte';
  import DetailPage from './components/DetailPage.svelte';
  import Customizer from './components/Customizer.svelte';
  import MountGallery from './components/MountGallery.svelte';
  import Compare from './components/Compare.svelte';
  import Media from './components/Media.svelte';
  import Credits from './components/Credits.svelte';
  import Legal from './components/Legal.svelte';
  import SearchPage from './components/SearchPage.svelte';
  import Gear from './components/Gear.svelte';
  import Sets from './components/Sets.svelte';
  import Las from './components/Las.svelte';
  import PatchNotes from './components/PatchNotes.svelte';
  import Instances from './components/Instances.svelte';
  import NewsRail from './components/NewsRail.svelte';
  import { meta } from './lib/data.js';
  import { nm } from './lib/state.svelte.js';

  // item menu: family -> category -> slot, from meta.itemTree (counts per family/category/slot)
  let tree = $state(null);
  meta().then((m) => {
    const lk = m.lookups, t = m.itemTree;
    if (!t) return;
    const ok = (o) => o && o.n && !/^Item(Family|Category)-/.test(o.n);
    const strip = (s) => s.replace(/^(Waffe|Weapon|Rüstung|Armor)\s*[–-]\s*/, '');
    // a category's submenu: its types when the category itself has no real name (Gear, Costume), else its slots
    const kids = (fam, c, v) => {
      const named = ok(lk.item_categories[c]);
      const base = named ? `fam=${fam}&cat=${c}` : `fam=${fam}&cat=${c}`;
      const ts = dedupe(Object.entries(v.t || {}).filter(([x]) => ok(lk.item_types[x]) && !/^\?+$|deprecat/i.test(lk.item_types[x].n)), lk.item_types);
      const ss = Object.entries(v.s).filter(([x]) => ok(lk.item_slots[x]) && !/^ItemSlot-/.test(lk.item_slots[x].n));
      const sameAsFamily = lk.item_families[fam]?.n === 'Gear';  // gear kinds (shield, implant …) are item types; its slots are coarse
      if ((!named || sameAsFamily || ss.length < 2) && ts.length > 1) return ts.map(([x, n]) => ({ o: lk.item_types[x], n, q: `${base}&typ=${x}` }));
      return ss.map(([x, n]) => ({ o: lk.item_slots[x], n, q: `${base}&slot=${x}` }));
    };
    tree = Object.entries(t).filter(([f]) => ok(lk.item_families[f])).map(([f, cats]) => ({
      id: f, o: lk.item_families[f], n: Object.values(cats).reduce((a, c) => a + c.n, 0),
      cats: dedupe(Object.entries(cats).map(([c, v]) => [c, v.n, v]), lk.item_categories).filter(([c]) => ok(lk.item_categories[c]) || Object.keys(cats).length === 1).map(([c, , v]) => ({
        id: c, o: lk.item_categories[c], strip, n: v.n, slots: kids(f, c, v).filter((k) => k.n >= 3),
      })),
    })).sort((a, b) => b.n - a.n);
  });
  const catName = (c) => c.strip(nm(c.o));
  // one entry per shown name (several placeholder types end up with the same name): keep the biggest
  function dedupe(entries, table) {
    const best = new Map();
    for (const e of entries) {
      const k = table[e[0]].nd || table[e[0]].n;
      if (!best.has(k) || best.get(k)[1] < e[1]) best.set(k, e);
    }
    return [...best.values()];
  }
  // equipment order as in the game's character sheet; everything else alphabetical after it
  const ORDER = ['Head', 'Shoulder', 'Chest', 'Hands', 'Legs', 'Feet', 'Primary Weapon',
    'Energy Shield', 'Weapon Attachment', 'Support System', 'Implant', 'Gadget', 'Tool', 'Key', 'Augment'];
  const rank = (x) => { const i = ORDER.indexOf(x.o?.n); return i < 0 ? 999 : i; };
  const ordered = (arr) => [...arr].sort((a, b) => rank(a) - rank(b) || nm(a.o).localeCompare(nm(b.o), app.lang));
  const byName = (arr, f) => [...arr].sort((a, b) => f(a).localeCompare(f(b), app.lang));

  const secs = $derived(sections(app.lang));
  const cols = $derived([0, 1, 2].map((c) => secs.filter((x) => x.col === c)));

  const parts = $derived(app.route.parts);
  const type = $derived(parts[0]);
  let menu = $state(null);
  let drawer = $state(false);   // phone menu
  $effect(() => { app.route; drawer = false; });

  $effect(() => {
    const ty = TYPES[type];
    document.title = (ty ? L(ty) + ' · ' : TOOLS[type] ? L(TOOLS[type]) + ' · ' : '') + 'Datacube – ' + tx('WildStar-Datenbank', 'WildStar database', 'Base de données WildStar');
  });
</script>

<svelte:window onclick={(e) => { if (!e.target.closest?.('.nav')) menu = null; }} />

{#snippet entry(k, v)}
  {#if k === 'items' && tree}
    <div class="fly">
      <a href="#/items" onclick={() => (menu = null)}>{L(v)}<span class="arr">▸</span></a>
      <div class="subm">
        <div class="sh">{tx('Kategorien', 'Categories', 'Catégories')}</div>
        {#each tree as f}
          {@const one = f.cats.length === 1 ? f.cats[0] : null}
          <div class="fly">
            <a href="#/items?fam={f.id}" onclick={() => (menu = null)}>{nm(f.o)}{#if f.cats.length > 1 || one?.slots.length > 1}<span class="arr">▸</span>{/if}</a>
            {#if f.cats.length > 1}
              <div class="subm">
                {#each byName(f.cats, catName) as c}
                  <div class="fly">
                    <a href="#/items?fam={f.id}&cat={c.id}" onclick={() => (menu = null)}>{catName(c)}{#if c.slots.length > 1}<span class="arr">▸</span>{/if}</a>
                    {#if c.slots.length > 1}
                      <div class="subm">
                        {#each ordered(c.slots) as sl}<a href="#/items?{sl.q}" onclick={() => (menu = null)}>{nm(sl.o)}</a>{/each}
                      </div>
                    {/if}
                  </div>
                {/each}
              </div>
            {:else if one?.slots.length > 1}
              <div class="subm">
                {#each ordered(one.slots) as sl}<a href="#/items?{sl.q}" onclick={() => (menu = null)}>{nm(sl.o)}</a>{/each}
              </div>
            {/if}
          </div>
        {/each}
      </div>
    </div>
  {:else}
    <a href="#/{k}" onclick={() => (menu = null)}>{L(v)}</a>
  {/if}
{/snippet}

{#snippet dentry(k, v)}
  {#if k === 'items' && tree}
    <details>
      <summary>{L(v)}</summary>
      <a class="all" href="#/items">{tx('Alle Gegenstände', 'All items', 'Tous les objets')}</a>
      {#each tree as f}
        {@const one = f.cats.length === 1 ? f.cats[0] : null}
        {#if f.cats.length > 1 || one?.slots.length > 1}
          <details class="in">
            <summary>{nm(f.o)}</summary>
            <a class="all" href="#/items?fam={f.id}">{tx('Alle', 'All', 'Tous')}: {nm(f.o)}</a>
            {#if f.cats.length > 1}
              {#each byName(f.cats, catName) as c}
                {#if c.slots.length > 1}
                  <details class="in">
                    <summary>{catName(c)}</summary>
                    <a class="all" href="#/items?fam={f.id}&cat={c.id}">{tx('Alle', 'All', 'Tous')}: {catName(c)}</a>
                    {#each ordered(c.slots) as sl}<a href="#/items?{sl.q}">{nm(sl.o)}</a>{/each}
                  </details>
                {:else}
                  <a href="#/items?fam={f.id}&cat={c.id}">{catName(c)}</a>
                {/if}
              {/each}
            {:else}
              {#each ordered(one.slots) as sl}<a href="#/items?{sl.q}">{nm(sl.o)}</a>{/each}
            {/if}
          </details>
        {:else}
          <a href="#/items?fam={f.id}">{nm(f.o)}</a>
        {/if}
      {/each}
    </details>
  {:else}
    <a href="#/{k}">{L(v)}</a>
  {/if}
{/snippet}

<header class="top">
  <div class="bar">
    <a class="logo" href="#/" aria-label="Datacube">
      <svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 2 29 9.5v13L16 30 3 22.5v-13z" /><path class="in" d="M16 8 23 12v8l-7 4-7-4v-8z" /></svg>
      <span class="lt"><span>Data<b>cube</b></span><small>{tx('WildStar-Datenbank', 'WildStar database', 'Base de données WildStar')}</small></span>
    </a>
    <nav class="nav">
      {#each GROUPS as g}
        <div class="nav-item">
          <button class:on={menu === g.key} onclick={() => (menu = menu === g.key ? null : g.key)}>{L(g)}<span class="car">▾</span></button>
          {#if menu === g.key}
            {#if g.key === 'database'}
              <div class="menu db">
                {#each cols as col}
                  <div class="mcol">
                    {#each col as sec}
                      <div class="sh">{L(sec)}</div>
                      {#each sec.entries as [k, v]}{@render entry(k, v)}{/each}
                    {/each}
                  </div>
                {/each}
              </div>
            {:else}
            <div class="menu">
              {#each Object.entries(TYPES).filter(([, v]) => v.group === g.key) as [k, v]}{@render entry(k, v)}{/each}
              {#each Object.entries(TOOLS).filter(([, v]) => v.group === g.key) as [k, v]}
                <a href="#/{k}" onclick={() => (menu = null)}>{L(v)}</a>
              {/each}
            </div>
            {/if}
          {/if}
        </div>
      {/each}
    </nav>
    {#if parts.length}<Search />{:else}<div class="grow"></div>{/if}
    <a class="saved" href="#/compare" title={tx('Merkliste vergleichen', 'Compare watch list', 'Comparer la liste')}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" /></svg>
      {#if app.saved.length}<b>{app.saved.length}</b>{/if}
    </a>
    <label class="sub" title={tx('Zweitsprache unter den Namen', 'Second language under names', 'Seconde langue sous les noms')}>
      <span>{tx('Untertitel', 'Subtitles', 'Sous-titres')}</span>
      <select value={app.sub} onchange={(e) => setSub(e.currentTarget.value)}>
        <option value="auto">{tx('Automatisch', 'Automatic', 'Automatique')}</option>
        <option value="de">Deutsch</option><option value="en">English</option><option value="fr">Français</option>
        <option value="off">{tx('Aus', 'Off', 'Aucun')}</option>
      </select>
    </label>
    <div class="lang" role="group" aria-label="Sprache / Language">
      <button class:on={app.lang === 'de'} onclick={() => setLang('de')}>DE</button>
      <button class:on={app.lang === 'en'} onclick={() => setLang('en')}>EN</button>
      <button class:on={app.lang === 'fr'} onclick={() => setLang('fr')}>FR</button>
    </div>
    <button class="burger" aria-label={tx('Menü', 'Menu', 'Menu')} aria-expanded={drawer} onclick={() => (drawer = !drawer)}>
      <svg viewBox="0 0 24 24" aria-hidden="true">{#if drawer}<path d="M6 6l12 12M18 6 6 18" />{:else}<path d="M4 7h16M4 12h16M4 17h16" />{/if}</svg>
    </button>
  </div>
  {#if drawer}
    <div class="drawer">
      {#each GROUPS as g}
        <section>
          <h2>{L(g)}</h2>
          {#if g.key === 'database'}
            {#each secs as sec}
              <h3>{L(sec)}</h3>
              {#each sec.entries as [k, v]}{@render dentry(k, v)}{/each}
            {/each}
          {:else}
            {#each Object.entries(TYPES).filter(([, v]) => v.group === g.key) as [k, v]}{@render dentry(k, v)}{/each}
          {#each Object.entries(TOOLS).filter(([, v]) => v.group === g.key) as [k, v]}
            <a href="#/{k}">{L(v)}</a>
          {/each}
          {/if}
        </section>
      {/each}
      <section class="opts">
        <h2>{tx('Einstellungen', 'Settings', 'Réglages')}</h2>
        <div class="lang" role="group" aria-label="Sprache / Language">
          <button class:on={app.lang === 'de'} onclick={() => setLang('de')}>DE</button>
          <button class:on={app.lang === 'en'} onclick={() => setLang('en')}>EN</button>
          <button class:on={app.lang === 'fr'} onclick={() => setLang('fr')}>FR</button>
        </div>
        <label>{tx('Untertitel', 'Subtitles', 'Sous-titres')}
          <select value={app.sub} onchange={(e) => setSub(e.currentTarget.value)}>
            <option value="auto">{tx('Automatisch', 'Automatic', 'Automatique')}</option>
            <option value="de">Deutsch</option><option value="en">English</option><option value="fr">Français</option>
            <option value="off">{tx('Aus', 'Off', 'Aucun')}</option>
          </select>
        </label>
      </section>
    </div>
  {/if}
</header>

<NewsRail rail />
<main>
  {#if !parts.length}
    <Home />
  {:else if type === 'customizer'}
    <Customizer />
  {:else if type === 'compare'}
    {#key app.route.query.toString()}<Compare />{/key}
  {:else if type === 'gear'}
    {#key app.route.query.get('b')}<Gear />{/key}
  {:else if type === 'sets'}
    <Sets />
  {:else if type === 'las'}
    <Las />
  {:else if type === 'search'}
    {#key app.route.query.get('q')}<SearchPage />{/key}
  {:else if type === 'dungeons' || type === 'adventures' || type === 'shiphands' || type === 'raids'}
    {#key type + (parts[1] || '')}<Instances route={type} slug={parts[1] || null} />{/key}
  {:else if type === 'patchnotes'}
    <PatchNotes />
  {:else if type === 'media'}
    <Media />
  {:else if type === 'credits'}
    <Credits />
  {:else if type === 'impressum' || type === 'datenschutz'}
    <Legal page={type} />
  {:else if type === 'allmounts'}
    <MountGallery />
  {:else if TYPES[type] && parts[1]}
    {#key type + parts[1]}<DetailPage {type} id={parts[1]} />{/key}
  {:else if TYPES[type]}
    {#key type + '?' + app.route.query.toString()}<ListPage {type} />{/key}
  {:else}
    <p class="page">{t('notFound')}</p>
  {/if}
</main>

<footer class="foot">
  <p>{t('footer')}</p>
  <p class="muted">{t('dataNote')}</p>
  <p class="legal-links"><a href="#/impressum">{import.meta.env.VITE_IMPRINT_NAME ? 'Impressum' : tx('Rechtliche Hinweise', 'Legal notes', 'Mentions légales')}</a> · <a href="#/datenschutz">{tx('Datenschutz', 'Privacy', 'Confidentialité')}</a></p>
</footer>

<style>
  .top { position: sticky; top: 0; z-index: 40; background: #0c0b0a; border-bottom: 1px solid var(--line); box-shadow: 0 1px 0 rgba(0,0,0,.6); }
  .bar { max-width: var(--maxw); margin: 0 auto; display: flex; align-items: center; gap: 1.4rem; padding: .45rem 1.25rem; min-height: 56px; }
  .logo { display: flex; align-items: center; gap: .5rem; color: var(--brand); font-family: var(--head); font-weight: 600; font-size: 1.45rem; }
  .logo:hover { text-decoration: none; }
  .logo svg { width: 24px; height: 24px; } .logo path { fill: var(--brand); } .logo .in { fill: #0c0b0a; }
  .logo b { font-weight: inherit; }
  .lt { display: grid; line-height: 1; }
  .lt small { font-family: system-ui, sans-serif; font-size: .68rem; font-weight: 400; color: var(--muted); margin-top: .2rem; white-space: nowrap; }
  .nav { display: flex; gap: .2rem; }
  .nav-item { position: relative; }
  .nav button { background: none; border: 0; border-bottom: 2px solid transparent; color: var(--text-2); font: inherit; font-family: var(--head); font-size: 1.08rem; font-weight: 600; padding: .85rem .7rem calc(.85rem - 2px); cursor: pointer; }
  .nav button:hover, .nav button.on { color: var(--text); border-bottom-color: var(--brand); }
  .car { font-size: .7em; margin-left: .35rem; opacity: .6; }
  .menu { position: absolute; top: calc(100% + 1px); left: 0; min-width: 220px; background: var(--surface-1); border: 1px solid var(--line);
    border-radius: var(--r); padding: .4rem; box-shadow: var(--shadow); display: grid; z-index: 60; }
  .menu.db { grid-template-columns: repeat(3, minmax(max-content, 1fr)); gap: 0 .8rem; min-width: 660px; padding: .5rem .5rem .7rem; }
  .mcol { display: grid; align-content: start; }
  .mcol > .sh { white-space: nowrap; font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; color: var(--brand); padding: .7rem .7rem .3rem; }
  .mcol > .sh:first-child { padding-top: .35rem; }
  .menu a { padding: .5rem .7rem; border-radius: 3px; color: var(--text-2); }
  .menu a:hover { background: var(--surface-3); color: var(--text); text-decoration: none; }
  .fly { position: relative; display: grid; }
  .fly > a { display: flex; justify-content: space-between; gap: 1rem; }
  .arr { opacity: .55; font-size: .8em; }
  /* submenus stay open a moment after the pointer leaves (diagonal moves cut corners), the one under the pointer wins */
  .subm { display: grid; align-content: start; visibility: hidden; opacity: 0; transition: visibility 0s .4s, opacity .12s .3s;
    position: absolute; left: 100%; top: -.4rem; min-width: 230px; margin-left: 1px;
    background: var(--surface-1); border: 1px solid var(--line); border-radius: var(--r); padding: .4rem; box-shadow: var(--shadow); z-index: 70; }
  .subm::before { content: ''; position: absolute; left: -12px; top: 0; bottom: 0; width: 12px; }  /* bridge over the gap */
  .fly:hover > .subm, .fly:focus-within > .subm { visibility: visible; opacity: 1; transition: visibility 0s .15s, opacity .1s .15s; z-index: 80; }
  .fly:hover > a { background: var(--surface-3); color: var(--text); }
  .sh { font-family: var(--head); font-weight: 600; font-size: .95rem; color: var(--muted); padding: .35rem .7rem .3rem; }
  .menu .subm a { padding: .45rem .7rem; border-radius: 3px; color: var(--text-2); white-space: nowrap; }
  .menu .subm a:hover { background: var(--surface-3); color: var(--text); text-decoration: none; }
  .grow { flex: 1; }
  .saved { display: flex; align-items: center; gap: .25rem; color: var(--muted); }
  .saved:hover { color: var(--text); text-decoration: none; }
  .saved svg { width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round; }
  .saved b { color: var(--brand); font-size: .85rem; }
  .saved:has(b) svg { fill: var(--brand); stroke: var(--brand); }
  .sub { display: flex; align-items: center; gap: .4rem; font-size: .75rem; color: var(--muted); }
  .sub select { padding: .25rem .4rem; font-size: .8rem; }
  @media (max-width: 1200px) { .sub span { display: none; } }
  .lang { display: flex; background: var(--surface-2); border-radius: var(--r); padding: 3px; border: 1px solid var(--line); }
  .lang button { background: none; border: 0; color: var(--muted); font: inherit; font-size: .8rem; font-weight: 600; padding: .3rem .55rem; border-radius: 3px; cursor: pointer; }
  .lang button.on { background: var(--surface-3); color: var(--text); }
  main { min-height: calc(100vh - 200px); }
  .foot { margin-top: 4rem; padding: 2rem max(1.25rem, calc((100% - var(--maxw)) / 2 + 1.25rem)) 3rem; background: #0c0b0a; border-top: 1px solid var(--line); font-size: .82rem; color: var(--text-2); }
  .foot p { margin: .3rem 0; }
  .burger { display: none; background: none; border: 0; color: var(--text-2); padding: .35rem; cursor: pointer; }
  .burger svg { width: 26px; height: 26px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }
  .drawer { border-top: 1px solid var(--line); max-height: calc(100dvh - 57px); overflow-y: auto; padding: .4rem 1rem 1.5rem; background: #0c0b0a; }
  .drawer section { padding: .6rem 0; border-bottom: 1px solid var(--line); }
  .drawer h3 { font-size: .78rem; color: var(--brand); margin: .8rem 0 0; font-weight: 600; }
  .drawer h2 { font-size: .8rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: .2rem 0 .3rem; }
  .drawer a, .drawer summary { display: block; padding: .6rem .2rem; color: var(--text); font-size: 1rem; cursor: pointer; }
  .drawer a:hover { text-decoration: none; color: var(--brand); }
  .drawer summary { list-style: none; display: flex; justify-content: space-between; }
  .drawer summary::-webkit-details-marker { display: none; }
  .drawer summary::after { content: '▸'; color: var(--muted); transition: transform .15s; }
  .drawer details[open] > summary::after { transform: rotate(90deg); }
  .drawer details > :not(summary) { margin-left: .9rem; }
  .drawer .all { color: var(--accent); }
  .drawer .opts { display: grid; gap: .7rem; border-bottom: 0; }
  .drawer .opts label { display: flex; align-items: center; justify-content: space-between; color: var(--text-2); }
  .drawer .lang { justify-self: start; }
  @media (max-width: 860px) {
    .nav, .bar > .sub, .bar > .lang { display: none; }
    .burger { display: block; }
    .bar { gap: .6rem; padding: .4rem .8rem; }
  }
  @media (max-width: 420px) { .lt small { display: none; } .logo { font-size: 1.3rem; } }
</style>
