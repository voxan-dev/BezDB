<script>
  // Spell page: what the spell's damage/heal effects do at a chosen level, for a chosen caster.
  import { loadConsts, caster, value, ticks, coeffText, shapeText, KIND, DTYPE, TARGET, isHeal } from '../lib/dmg.js';
  import { tx, L, num } from '../lib/i18n.js';
  import { nm } from '../lib/state.svelte.js';

  let { fx, casters = [] } = $props();
  let C = $state(null);
  loadConsts().then((x) => (C = x));

  // creatures that cast the spell with recorded stats; '' = a default creature of the level
  const known = $derived(casters.filter((c) => c.ap));
  let who = $state(known[0] ? String(known[0].id) : '');
  const rec = $derived(known.find((c) => String(c.id) === who) || null);
  let level = $state(known[0]?.lv || 50);
  const maxLv = $derived(C ? Math.min(50, C.levels[C.levels.length - 1]) : 50);
  const effects = $derived(fx?.e || []);
  const c = $derived(C ? caster(C, level, rec) : null);
  const rows = $derived(C && c ? effects.map((e) => ({ e, r: value(C, e, c), n: ticks(e) })) : []);
  const STEPS = $derived([...new Set([1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, level])].filter((l) => l <= maxLv).sort((a, b) => a - b));
  const tableFx = $derived(effects.filter((e) => e.p.some(([t]) => !(t in TARGET))).slice(0, 6));
  const fmt = (v) => num(Math.round(v));
  const pctText = (r) => r.pct.map(([t, s]) => `${+(s * 100).toFixed(1)} % ${L(TARGET[t])}`).join(' + ');
  const pickWho = (v) => { who = v; const k = known.find((x) => String(x.id) === v); if (k?.lv) level = k.lv; };
</script>

{#if effects.length || fx?.tg?.length}
  <section class="card dmg">
    <h2>{tx('Schaden und Heilung', 'Damage and healing', 'Dégâts et soins')}</h2>
    {#if effects.length && C}
      <div class="ctl">
        <label>{tx('Wirker', 'Caster', 'Lanceur')}
          <select value={who} onchange={(ev) => pickWho(ev.currentTarget.value)}>
            {#each known as k}<option value={String(k.id)}>{nm(k)}{k.lv ? ` (${tx('Stufe', 'level', 'niveau')} ${k.lv})` : ''}</option>{/each}
            <option value="">{tx('Standardkreatur der Stufe', 'Default creature of the level', 'Créature standard du niveau')}</option>
          </select>
        </label>
        <label class="lv">{tx('Stufe', 'Level', 'Niveau')} <b>{level}</b>
          <input type="range" min="1" max={maxLv} bind:value={level} />
        </label>
        <span class="muted ap">{tx('Angriffskraft', 'Assault Power', 'Puissance d’attaque')} {fmt(c.ap)}</span>
      </div>
      <table>
        <thead><tr><th>{tx('Effekt', 'Effect', 'Effet')}</th><th>{tx('Koeffizient', 'Coefficient', 'Coefficient')}</th><th class="num">{tx('Grundwert', 'Base value', 'Valeur de base')}</th></tr></thead>
        <tbody>
          {#each rows as { e, r, n }}
            <tr>
              <td>
                <span class:heal={isHeal(e)}>{L(KIND[e.k])}</span>{#if DTYPE[e.dt] && !isHeal(e)}<span class="muted">&nbsp;· {L(DTYPE[e.dt])}</span>{/if}
                {#if e.df}<span class="tag" title={e.df === 'V' ? tx('nur Veteran', 'veteran only', 'vétéran uniquement') : tx('nur Normal', 'normal only', 'normal uniquement')}>{e.df}</span>{/if}
                {#if e.tk}<span class="muted"> · {tx('pro Tick alle', 'per tick every', 'par tick toutes les')} {e.tk / 1000} s</span>{/if}
                {#if e.via}<span class="muted sm" title={tx('ausgelöster Unterzauber', 'triggered sub-spell', 'sous-sort déclenché')}> · via Spell4 {e.via}</span>{/if}
              </td>
              <td class="sm muted">{coeffText(e, L)}</td>
              <td class="num">
                {#if r.v >= 0.5 || !r.pct.length}<b>{fmt(r.v)}</b>{#if n}<span class="muted"> × {n} = {fmt(r.v * n)}</span>{/if}{/if}
                {#if r.pct.length}<span class="pct">{r.v >= 0.5 ? ' + ' : ''}{pctText(r)}</span>{/if}
                {#if r.capped}<span class="cap" title={tx('Über dem Deckel aus GameFormula 712: flacht ab', 'Above the GameFormula 712 cap: flattens out', 'Au-dessus du plafond de GameFormula 712')}>⌃</span>{/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
      {#if tableFx.length}
        <details class="all">
          <summary>{tx('Alle Stufen', 'All levels', 'Tous les niveaux')}</summary>
          <table>
            <thead><tr><th>{tx('Stufe', 'Level', 'Niveau')}</th>{#each tableFx as e, i}<th class="num">{i + 1}. {L(KIND[e.k])}{e.df ? ` (${e.df})` : ''}</th>{/each}</tr></thead>
            <tbody>
              {#each STEPS as l}
                {@const cc = caster(C, l, rec)}
                <tr class:cur={l === level}><td>{l}</td>{#each tableFx as e}{@const r = value(C, e, cc)}<td class="num">{fmt(r.v)}{#if ticks(e)}<span class="muted"> ×{ticks(e)}</span>{/if}</td>{/each}</tr>
              {/each}
            </tbody>
          </table>
        </details>
      {/if}
      <p class="note">{tx(
        'Grundwert je Treffer: Koeffizient × Werte des Wirkers auf dieser Stufe, für Kreaturen gedeckelt nach GameFormula 712. Vor Varianz (95–102 %), Rüstung, Krit, Streifschuss und der Schadensskalierung des Servers. Bei einer gewählten Kreatur wird ihre erfasste Angriffskraft entlang der Stufentabelle umgerechnet; Veteranen-Varianten haben eigene, höhere Werte.',
        'Base value per hit: coefficient × the caster’s stats at this level, capped for creatures by GameFormula 712. Before variance (95–102 %), armor, crits, glancing blows and the server’s damage scaling. For a chosen creature its recorded Assault Power is scaled along the level table; veteran variants have their own, higher stats.',
        'Valeur de base par coup : coefficient × caractéristiques du lanceur à ce niveau, plafonnée pour les créatures par GameFormula 712. Avant variance (95–102 %), armure, critiques, coups érafleurs et la mise à l’échelle du serveur.')}</p>
    {/if}
    {#if fx?.tg?.length}
      <h3>{tx('Telegrafen', 'Telegraphs', 'Télégraphes')}</h3>
      <ul class="tg">{#each fx.tg as t}<li>{shapeText(t)}</li>{/each}</ul>
    {/if}
  </section>
{/if}

<style>
  .ctl { display: flex; flex-wrap: wrap; gap: .6rem 1.4rem; align-items: center; margin: .3rem 0 .7rem; font-size: .88rem; }
  .ctl label { display: flex; align-items: center; gap: .5rem; color: var(--text-2); }
  .ctl select { background: var(--surface-2, #222); color: var(--text); border: 1px solid var(--line); font: inherit; padding: .2rem .4rem; max-width: 22rem; }
  .lv input { width: 12rem; accent-color: var(--brand); }
  .lv b { min-width: 1.6rem; display: inline-block; text-align: right; color: var(--text); }
  table { width: 100%; border-collapse: collapse; }
  th { text-align: left; font-weight: 400; color: var(--muted); font-size: .8rem; padding: .2rem .4rem; border-bottom: 1px solid var(--line); }
  td { padding: .3rem .4rem; font-size: .9rem; border-bottom: 1px solid var(--line-soft); vertical-align: top; }
  .num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
  .sm { font-size: .8rem; }
  .heal { color: #7fd47f; }
  .tag { display: inline-block; margin-left: .4rem; padding: 0 .3rem; border: 1px solid var(--line); font-size: .72rem; color: var(--text-2); }
  .pct { color: var(--brand); white-space: normal; }
  .cap { margin-left: .25rem; color: var(--muted); cursor: help; }
  .all { margin-top: .8rem; font-size: .88rem; }
  .all summary { cursor: pointer; color: var(--text-2); }
  .all table { margin-top: .5rem; }
  tr.cur td { background: var(--surface-3); }
  .note { margin: .7rem 0 0; font-size: .8rem; color: var(--muted); line-height: 1.5; }
  h2 { font-size: 1.2rem; color: var(--text); margin: 0 0 .45rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); }
  h3 { font-size: 1rem; margin: 1rem 0 .3rem; color: var(--text-2); }
  .tg { margin: 0; padding-left: 1.1rem; font-size: .88rem; display: grid; gap: .2rem; }
</style>
