<script>
  import Search from './Search.svelte';
  import { meta } from '../lib/data.js';
  import { t, L, num } from '../lib/i18n.js';
  import { TYPES, GROUPS, TOOLS } from '../lib/types.js';
  import { app } from '../lib/state.svelte.js';

  let counts = $state({});
  meta().then((m) => { counts = Object.fromEntries(Object.entries(m.types).map(([k, v]) => [k, v.count])); });

  const GLYPH = {
    items: 'M4 7h16v12H4zM8 7V5h8v2', creatures: 'M12 3c4 0 7 3 7 7 0 5-3 9-7 11-4-2-7-6-7-11 0-4 3-7 7-7z', quests: 'M6 3h9l3 3v15H6zM9 9h6M9 13h6M9 17h4',
    contracts: 'M5 4h14v16H5zM8 8h8M8 12h8M8 16h5', challenges: 'M12 2l3 7h7l-5.5 4.5L18 21l-6-4-6 4 1.5-7.5L2 9h7z', events: 'M12 2v4M12 18v4M2 12h4M18 12h4M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
    episodes: 'M4 19 10 5l4 9 2-4 4 9z', missions: 'M12 2a7 7 0 0 1 7 7c0 5-7 13-7 13S5 14 5 9a7 7 0 0 1 7-7zM12 6a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
    spells: 'M13 2 4 14h7l-1 8 9-12h-7z', schematics: 'M4 4h16v16H4zM4 10h16M10 4v16', achievements: 'M7 4h10v5a5 5 0 0 1-10 0zM12 14v4M8 21h8M4 5h3M17 5h3',
    datacubes: 'M12 2 21 7v10l-9 5-9-5V7zM12 12l9-5M12 12v10M12 12 3 7', titles: 'M4 6h16M4 12h10M4 18h13', dyes: 'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11z',
    factions: 'M5 3v18M5 4h12l-3 4 3 4H5', currencies: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9 9h5a2 2 0 0 1 0 4h-4a2 2 0 0 0 0 4h5M12 6v12', zones: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z M9 3v15M15 6v15',
    pets: 'M5 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM19 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM9 6a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM15 6a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM12 10c3 0 6 5 6 8 0 2-2 3-6 3s-6-1-6-3c0-3 3-8 6-8z',
    mounts: 'M3 16h18l-3-6H9L7 6H4zM6 19a2 2 0 1 0 0-1M18 19a2 2 0 1 0 0-1', flairs: 'M12 2l2.5 6.5L21 9l-5 4.5 1.5 6.5-5.5-3.5L6.5 20 8 13.5 3 9l6.5-.5z',
    decor: 'M4 20V10l8-6 8 6v10zM9 20v-6h6v6', enhancements: 'M3 20h18M5 20V9l7-5 7 5v11M12 9v6M9 12h6', skies: 'M6 18a4 4 0 0 1 0-8 6 6 0 0 1 11.6-1.5A4.5 4.5 0 0 1 18 18z',
    customizer: 'M12 2a5 5 0 1 1 0 10 5 5 0 0 1 0-10zM3 22c0-5 4-8 9-8s9 3 9 8',
    allmounts: 'M3 16h18l-3-6H9L7 6H4zM6 19a2 2 0 1 0 0-1M18 19a2 2 0 1 0 0-1',
  };
  const entries = (g) => [...Object.entries(TYPES), ...Object.entries(TOOLS)].filter(([, v]) => v.group === g);
</script>

<section class="hero">
  <div class="glowbox" aria-hidden="true"><div class="glow"></div></div>
  <h1>Data<span>cube</span></h1>
  <p class="tag">{t('tagline')}</p>
  <Search big />
  <p class="hint">{app.lang === 'de' ? 'z. B. „Augmentors“, „Klinge“, „Datenwürfel“' : 'e.g. “Augmentors”, “Blade”, “Datacube”'}</p>
</section>

<section class="groups">
  {#each GROUPS as g}
    <div class="group {g.key}">
      <h2>{L(g)}</h2>
      <div class="tiles">
        {#each entries(g.key) as [k, v]}
          <a class="tile" href="#/{k}">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d={GLYPH[k] || GLYPH.items} /></svg>
            <span class="label">{L(v)}</span>
            {#if counts[k]}<span class="count">{num(counts[k])}</span>{/if}
          </a>
        {/each}
      </div>
    </div>
  {/each}
</section>

<style>
  .hero { position: relative; display: flex; flex-direction: column; align-items: center; text-align: center; padding: 5.5rem 1.25rem 3.5rem; z-index: 2; }
  .glowbox { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }
  .glow { position: absolute; inset: -40% -10% auto; height: 520px; pointer-events: none;
    background: radial-gradient(closest-side, rgba(34, 211, 197, .18), transparent 70%), radial-gradient(closest-side at 70% 40%, rgba(124, 92, 255, .14), transparent 70%); }
  h1 { position: relative; font-size: clamp(2.6rem, 6vw, 4rem); margin: 0; letter-spacing: -.02em; font-weight: 800; }
  h1 span { color: var(--accent); }
  .tag { position: relative; color: var(--text-2); margin: .4rem 0 2rem; font-size: 1.1rem; }
  .hint { position: relative; color: var(--muted); font-size: .85rem; margin-top: .9rem; }
  .groups { position: relative; z-index: 1; max-width: var(--maxw); margin: 0 auto; padding: 0 1.25rem; display: grid; grid-template-columns: 2fr 1fr; gap: 2rem 2.5rem; }
  .group.database { grid-row: span 2; }
  h2 { font-size: .8rem; text-transform: uppercase; letter-spacing: .14em; color: var(--muted); margin: 0 0 .9rem; font-weight: 600; }
  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: .6rem; }
  .tile { position: relative; display: grid; grid-template-columns: 36px 1fr auto; align-items: center; gap: .2rem .8rem; padding: .8rem .95rem;
    background: var(--surface-1); border: 1px solid var(--line); border-radius: 14px; color: var(--text); transition: border-color .15s, transform .15s, background .15s; }
  .tile:hover { text-decoration: none; border-color: color-mix(in srgb, var(--accent) 55%, var(--line)); background: var(--surface-2); transform: translateY(-1px); }
  .tile svg { grid-row: span 2; width: 36px; height: 36px; padding: 7px; border-radius: 10px; background: var(--accent-soft); fill: none; stroke: var(--accent); stroke-width: 1.7; stroke-linejoin: round; stroke-linecap: round; }
  .housing .tile svg { background: rgba(246, 173, 85, .12); stroke: var(--warm); }
  .tools .tile svg { background: rgba(124, 92, 255, .14); stroke: var(--violet); }
  .label { font-weight: 600; }
  .count { font-size: .78rem; color: var(--muted); font-variant-numeric: tabular-nums; }
  @media (max-width: 860px) { .groups { grid-template-columns: 1fr; } .group.database { grid-row: auto; } }
</style>
