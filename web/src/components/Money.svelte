<script>
  import { money, num, L } from '../lib/i18n.js';
  import { CURRENCY } from '../lib/types.js';
  let { v, cu = 1 } = $props();
</script>

{#if v != null}
  {#if cu === 1 || cu == null}
    <span class="money">{#each money(v) as p}<span class="m {p.u}">{p.k}<i>{p.u}</i></span>{/each}</span>
  {:else}
    <span class="money">{num(v)} <small>{L(CURRENCY[cu]) || '#' + cu}</small></span>
  {/if}
{/if}

<style>
  .money { display: inline-flex; gap: .35rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .m i { font-style: normal; font-size: .75em; margin-left: 1px; opacity: .8; }
  .p { color: #c9d6ff; } .g { color: #f2c94c; } .s { color: #c0c8d4; } .c { color: #d08a52; }
  small { color: var(--muted); }
</style>
