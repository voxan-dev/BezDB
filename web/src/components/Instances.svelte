<script>
  // Dungeons, adventures, shiphands and raids (#/dungeons, #/adventures, #/shiphands, #/raids and #/<route>/<slug>):
  // the instances of the Bezgelor server with their bosses (linked to the creature pages, which carry the
  // Bezgelor fight overview) and the lore the client places in their zones (datacubes, chronicles, journals).
  // Data: data/encounters/instances.json from pipeline/build_encounters.py.
  import { D } from '../lib/base.js';
  import { app, nm, altName } from '../lib/state.svelte.js';
  import { tx, L, num } from '../lib/i18n.js';
  import { TOOLS, DATACUBE_TYPE } from '../lib/types.js';

  let { route, slug = null } = $props();

  const KIND_OF = { dungeons: 'dungeon', adventures: 'adventure', shiphands: 'expedition', raids: 'raid' };
  const kind = $derived(KIND_OF[route]);

  let all = $state(null);
  let error = $state(null);
  const cache = (globalThis.__bzInst ||= fetch(D + 'data/encounters/instances.json', { cache: 'no-cache' })
    .then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }));
  cache.then((x) => (all = x)).catch((e) => { globalThis.__bzInst = null; error = e.message; });

  // hand-written lore summaries from the web (WildStar wiki, news sites), with sources: public/instance-lore.json
  let web = $state({});
  (globalThis.__bzLore ||= fetch('instance-lore.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : {})).catch(() => ({})))
    .then((x) => (web = x || {}));
  const list = $derived((all || []).filter((x) => x.kind === kind));
  const inst = $derived(slug ? list.find((x) => x.slug === slug) : null);
  const ROLE = { boss: { de: 'Boss', en: 'Boss', fr: 'Boss' }, miniboss: { de: 'Miniboss', en: 'Miniboss', fr: 'Mini-boss' } };
  const INTRO = {
    dungeon: tx('Dungeons für 5 Spieler, jeweils in Normal und Veteran.', 'Five-player dungeons, each in normal and veteran.', 'Donjons à 5 joueurs, en normal et vétéran.'),
    adventure: tx('Abenteuer: Gruppeninhalte für 5 Spieler mit wechselnden Zielen und Entscheidungen.', 'Adventures: five-player group content with changing objectives and choices.', 'Aventures : contenu de groupe à 5 avec objectifs et choix.'),
    expedition: tx('Shiphands: kurze Missionen für 1 bis 5 Spieler an Bord von Raumschiffen und Stationen.', 'Shiphands: short missions for 1 to 5 players aboard ships and stations.', 'Missions de vaisseau pour 1 à 5 joueurs.'),
    raid: tx('Raids für 20 Spieler.', 'Twenty-player raids.', 'Raids à 20 joueurs.'),
  };
  const lvl = (x) => (x.lvl ? x.lvl : '–') + (x.vlvl && x.vlvl !== x.lvl ? ` / ${x.vlvl}` : '');
  const desc = (x) => ({ de: x.dd, fr: x.df }[app.lang] || x.d || '');
  const ex = (r) => (r ? ({ de: r.xd, fr: r.xf }[app.lang] || r.x) : '');
</script>

<div class="page inst">
  <nav class="crumbs"><a href="#/">Datacube</a> / <a href="#/{route}">{L(TOOLS[route])}</a>{#if inst}{' / '}{nm(inst)}{/if}</nav>

  {#if error}
    <p class="muted">{tx('Die Instanzdaten konnten nicht geladen werden', 'The instance data could not be loaded', 'Impossible de charger les données')} ({error}).</p>
  {:else if !all}
    <p class="muted">…</p>
  {:else if slug && !inst}
    <p class="muted">{tx('Nicht gefunden.', 'Not found.', 'Introuvable.')}</p>
  {:else if inst}
    <h1>{nm(inst)}</h1>
    {#if altName(inst)}<p class="alt">{altName(inst)}</p>{/if}
    <ul class="facts">
      <li><b>{lvl(inst)}</b><span>{tx('Stufe', 'Level', 'Niveau')}{inst.vlvl && inst.vlvl !== inst.lvl ? ' ' + tx('(Normal / Veteran)', '(normal / veteran)', '(normal / vétéran)') : ''}</span></li>
      {#if inst.size}<li><b>{inst.size}</b><span>{tx('Spieler', 'players', 'joueurs')}</span></li>{/if}
      {#if inst.min}<li><b>{inst.min} min</b><span>{tx('übliche Dauer', 'usual length', 'durée habituelle')}</span></li>{/if}
      {#if inst.bosses}<li><b>{inst.bosses.filter((b) => b.role === 'boss').length || inst.bosses.length}</b><span>{tx('Bosse', 'bosses', 'boss')}</span></li>{/if}
    </ul>

    {#if desc(inst)}<p class="desc">{desc(inst)}</p>{/if}

    {#if inst.bosses?.length}
      <section class="card">
        <h2>{tx('Bosse und Begegnungen', 'Bosses and encounters', 'Boss et rencontres')} <span class="n">{inst.bosses.length}</span></h2>
        <ol class="bosses">
          {#each inst.bosses as b}
            <li>
              {#if b.ref.id}<a href="#/creatures/{b.ref.id}">{nm(b.ref)}</a>{:else}<a href="#/search?q={encodeURIComponent(b.ref.n)}">{nm(b.ref)}</a>{/if}
              {#if b.role && ROLE[b.role]}<span class="tag">{L(ROLE[b.role])}</span>{/if}
              {#if b.opt}<span class="tag">{tx('optional', 'optional', 'optionnel')}</span>{/if}
              {#if b.fight}<span class="fight">{tx('mit Bezgelor-Kampfübersicht', 'with Bezgelor fight overview', 'avec aperçu du combat Bezgelor')}</span>{/if}
            </li>
          {/each}
        </ol>
      </section>
    {/if}

    {#if web[inst.slug]}
      {@const w = web[inst.slug]}
      <section class="card">
        <h2>{tx('Hintergrund', 'Background', 'Contexte')}</h2>
        <p class="story">{app.lang === 'de' ? w.de : w.en}</p>
        <p class="src">{tx('Zusammengefasst aus', 'Summarised from', 'Résumé d’après')}: {#each w.src as q, i}{#if i}{', '}{/if}<a href={q.u} target="_blank" rel="noopener">{q.t}</a>{/each}</p>
      </section>
    {/if}

    {#if inst.lore?.length || !web[inst.slug]}
    <section class="card">
      <h2>{tx('Lore aus den Datenwürfeln', 'Lore from the datacubes', 'Histoire des datacubes')} {#if inst.lore?.length}<span class="n">{inst.lore.length}</span>{/if}</h2>
      {#if inst.lore?.length}
        <div class="lore">
          {#each inst.lore as r}
            <article>
              <h3>{#if r.id}<a href="#/datacubes/{r.id}">{nm(r)}</a>{:else}{nm(r)}{/if} <span class="tag">{L(DATACUBE_TYPE[r.k]) || ''}</span></h3>
              {#if ex(r)}<p>{ex(r)}</p>{/if}
            </article>
          {/each}
        </div>
      {:else}
        <p class="muted">{tx('Für diese Instanz enthält der Spielclient keine Datenwürfel.', 'The game client has no datacubes for this instance.', 'Le client ne contient pas de datacube pour cette instance.')}</p>
      {/if}
    </section>
    {/if}
  {:else}
    <h1>{L(TOOLS[route])}</h1>
    <p class="lead">{INTRO[kind]} {tx('Bosse und Kampfabläufe so, wie der Bezgelor-Server sie umsetzt; Lore aus den Datenwürfeln des Spiels.', 'Bosses and fights as the Bezgelor server runs them; lore from the game’s datacubes.', 'Boss et combats tels que Bezgelor les joue ; histoire tirée des datacubes du jeu.')}</p>
    <table class="list">
      <thead><tr>
        <th>{tx('Name', 'Name', 'Nom')}</th><th class="r">{tx('Stufe', 'Level', 'Niveau')}</th><th class="r">{tx('Spieler', 'Players', 'Joueurs')}</th>
        <th class="r">{tx('Bosse', 'Bosses', 'Boss')}</th><th class="r">{tx('Lore', 'Lore', 'Histoire')}</th>
      </tr></thead>
      <tbody>
        {#each list as x}
          <tr>
            <td><a href="#/{route}/{x.slug}">{nm(x)}</a>{#if altName(x)}<small>{altName(x)}</small>{/if}</td>
            <td class="r">{lvl(x)}</td>
            <td class="r">{x.size || ''}</td>
            <td class="r">{x.bosses?.length || ''}</td>
            <td class="r">{x.lore?.length || ''}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  {/if}
</div>

<style>
  .inst { padding-top: 1rem; padding-bottom: 2rem; }
  .crumbs { font-size: .85rem; color: var(--muted); margin-bottom: .6rem; }
  .crumbs a { color: var(--text-2); }
  h1 { font-size: 2.2rem; margin: .2rem 0 .1rem; }
  .alt { color: var(--muted); margin: 0 0 .6rem; }
  .story { color: var(--text); max-width: 85ch; line-height: 1.6; margin: .3rem 0; }
  .src { font-size: .78rem; color: var(--muted); margin: .2rem 0 0; }
  .desc { color: var(--text-2); max-width: 85ch; white-space: pre-line; line-height: 1.55; }
  .lead { color: var(--text-2); max-width: 85ch; }
  .facts { display: flex; flex-wrap: wrap; gap: .4rem 2rem; margin: .8rem 0 1rem; padding: 0; list-style: none; }
  .facts b { display: block; font: 600 1.2rem var(--head); }
  .facts span { color: var(--muted); font-size: .8rem; }
  h2 { font-size: 1.2rem; color: var(--text); margin: 1rem 0 .45rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); }
  h2 .n { font-family: system-ui, sans-serif; color: var(--muted); margin-left: .35rem; font-size: .8rem; font-weight: 400; }
  .bosses { margin: 0; padding-left: 1.6rem; columns: 2 280px; }
  .bosses li { padding: .2rem 0; break-inside: avoid; }
  .tag { margin-left: .4rem; padding: 0 .3rem; border: 1px solid var(--line); font-size: .72rem; color: var(--text-2); font-family: system-ui, sans-serif; font-weight: 400; }
  .fight { margin-left: .4rem; font-size: .75rem; color: var(--brand); }
  .lore { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: .4rem 1.6rem; }
  .lore article { border-bottom: 1px solid var(--line-soft); padding: .3rem 0 .6rem; }
  .lore h3 { font-size: 1rem; margin: .2rem 0; }
  .lore p { margin: .2rem 0; color: var(--text-2); font-size: .88rem; line-height: 1.5; white-space: pre-line; }
  table.list { width: 100%; border-collapse: collapse; margin-top: .6rem; }
  table.list th { text-align: left; font-size: .75rem; color: var(--muted); font-weight: 600; padding: .35rem .5rem; border-bottom: 1px solid var(--line); }
  table.list td { padding: .45rem .5rem; border-bottom: 1px solid var(--line-soft); }
  table.list small { display: block; color: var(--muted); font-size: .78rem; }
  .r, table.list th.r { text-align: right; white-space: nowrap; }
  .muted { color: var(--muted); }
</style>
