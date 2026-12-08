<script>
  import Ref from './Ref.svelte';
  import Money from './Money.svelte';
  import { app, nm } from '../lib/state.svelte.js';
  import { t, L, num, tx } from '../lib/i18n.js';

  let { items, kind, lookups } = $props();
  const plain = $derived(items.length && !items[0].t); // objectives, effects, classes
  const maxC = $derived(Math.max(1, ...items.map((x) => x.c || 0)));
  const has = (k) => items.some((x) => x[k] != null && x[k] !== 0);
  const EFFECT = { equip: { de: 'Beim Ausrüsten', en: 'On equip', fr: 'Quand équipé' }, use: { de: 'Benutzen', en: 'On use', fr: 'Utilisation' }, proc: { de: 'Auslöser', en: 'On proc', fr: 'Au déclenchement' } };
</script>

{#if plain}
  <ul class="plain">
    {#each items as x}
      <li>
        {#if x.s}<Ref r={x.s} />{:else if x.money != null}<Money v={x.money} />{:else}{nm(x) || x.text || JSON.stringify(x)}{/if}
        {#if x.k}<span class="muted">· {L(EFFECT[x.k])}</span>{/if}
        {#if x.a}<span class="muted">× {num(x.a)}</span>{/if}
      </li>
    {/each}
  </ul>
{:else}
  <table>
    <tbody>
      {#each items as x}
        <tr>
          <td class="r"><Ref r={x} /></td>
          {#if has('by')}<td class="sm">{#if x.by}<Ref r={x.by} icon={false} />{/if}</td>{/if}
          {#if has('a')}<td class="num">× {num(x.a)}</td>{/if}
          {#if has('tier')}<td class="num muted">{tx('Stufe', 'Tier', 'Palier')} {x.tier}</td>{/if}
          {#if has('rep')}<td class="num muted">{num(x.rep)}</td>{/if}
          {#if has('p')}<td class="num">{#if x.p}<Money v={x.p} cu={x.cu} />{/if}{#if x.ap}<span class="muted"> + </span><Money v={x.ap} cu={x.acu} />{/if}</td>{/if}
          {#if has('c')}
            <td class="bar"><span style="width:{Math.max(3, (100 * (x.c || 0)) / maxC)}%"></span></td>
            <td class="num muted">{num(x.c)}×</td>
          {/if}
        </tr>
      {/each}
    </tbody>
  </table>
{/if}

<style>
  table { width: 100%; border-collapse: collapse; }
  td { padding: .35rem .4rem; border-bottom: 1px solid var(--line-soft); vertical-align: middle; }
  tr:last-child td { border-bottom: 0; }
  .r { max-width: 0; width: 60%; }
  .num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
  .sm { font-size: .85rem; }
  .bar { width: 22%; min-width: 60px; }
  .bar span { display: block; height: 6px; border-radius: 3px; background: linear-gradient(90deg, var(--accent), color-mix(in srgb, var(--accent) 40%, transparent)); }
  .plain { margin: 0; padding-left: 1.1rem; display: grid; gap: .45rem; line-height: 1.45; }
</style>
