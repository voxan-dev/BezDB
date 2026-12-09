<script>
  // Creature page: base values of its abilities at the creature's own level and recorded Assault Power.
  import { loadConsts, caster, value, ticks, KIND, DTYPE, TARGET, isHeal } from '../lib/dmg.js';
  import { tx, L, num } from '../lib/i18n.js';
  import Ref from './Ref.svelte';

  let { d } = $props();
  let C = $state(null);
  loadConsts().then((x) => (C = x));
  const spells = $derived((d.spells || []).filter((s) => s.fx?.length));
  const lv = $derived(d.level_max || d.level_min || 1);
  const c = $derived(C ? caster(C, lv, { lv, ap: d.assault_power, spw: d.support_power, hp: d.health_max }) : null);
  const fmt = (v) => num(Math.round(v));
  const pctText = (r) => r.pct.map(([t, s]) => `${+(s * 100).toFixed(1)} % ${L(TARGET[t])}`).join(' + ');
</script>

{#if spells.length && C}
  <section class="card">
    <h2>{tx('Schaden der Fähigkeiten', 'Ability damage', 'Dégâts des capacités')} <span class="n">{tx('Stufe', 'level', 'niveau')} {lv} · {tx('Angriffskraft', 'Assault Power', 'Puissance d’attaque')} {fmt(c.ap)}</span></h2>
    <table>
      <tbody>
        {#each spells as s}
          <tr>
            <td class="r"><Ref r={s} /></td>
            <td class="vals">
              {#each s.fx as e}
                {@const r = value(C, e, c)}
                {@const n = ticks(e)}
                <span class="v">
                  {#if r.v >= 0.5 || !r.pct.length}<b class:heal={isHeal(e)}>{fmt(r.v)}</b>{#if n}<span class="muted"> ×{n}</span>{:else if e.tk}<span class="muted">/{e.tk / 1000} s</span>{/if}{/if}
                  {#if r.pct.length}<span class="pct">{r.v >= 0.5 ? '+ ' : ''}{pctText(r)}</span>{/if}
                  <span class="muted">{isHeal(e) ? L(KIND[e.k]) : L(DTYPE[e.dt]) || L(KIND[e.k])}</span>{#if e.df}<span class="tag">{e.df}</span>{/if}
                </span>
              {/each}
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
    <p class="note">{tx(
      'Grundwerte je Treffer (×n = Ticks) aus den Zaubereffekten des Clients und der erfassten Angriffskraft, vor Varianz, Rüstung, Krit und der Schadensskalierung des Servers. N/V = nur im Normal- bzw. Veteranenmodus. Stufenregler auf der Seite des Zaubers.',
      'Base values per hit (×n = ticks) from the client’s spell effects and the recorded Assault Power, before variance, armor, crits and the server’s damage scaling. N/V = normal / veteran mode only. Level slider on the spell’s page.',
      'Valeurs de base par coup (×n = ticks) d’après les effets du client et la puissance d’attaque relevée, avant variance, armure, critiques et mise à l’échelle du serveur. N/V = normal / vétéran uniquement.')}</p>
  </section>
{/if}

<style>
  table { width: 100%; border-collapse: collapse; }
  td { padding: .3rem .4rem; font-size: .9rem; border-bottom: 1px solid var(--line-soft); vertical-align: top; }
  tr:last-child td { border-bottom: 0; }
  .r { width: 40%; max-width: 0; }
  .vals { display: flex; flex-wrap: wrap; gap: .2rem 1.1rem; justify-content: flex-end; font-variant-numeric: tabular-nums; }
  .v { white-space: nowrap; }
  .heal { color: #7fd47f; }
  .pct { color: var(--brand); }
  .tag { margin-left: .3rem; padding: 0 .25rem; border: 1px solid var(--line); font-size: .7rem; color: var(--text-2); }
  h2 .n { font-family: system-ui, sans-serif; color: var(--muted); margin-left: .35rem; font-size: .8rem; font-weight: 400; }
  h2 { font-size: 1.2rem; color: var(--text); margin: 0 0 .45rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); }
  .note { margin: .7rem 0 0; font-size: .8rem; color: var(--muted); line-height: 1.5; }
</style>
