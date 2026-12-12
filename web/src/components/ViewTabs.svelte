<script>
  // Switches between pages that share one menu entry (Path missions / episodes, Mounts list / 3D), see VIEW_TABS.
  import { L } from '../lib/i18n.js';
  import { VIEW_TABS } from '../lib/types.js';
  let { cur } = $props();
  const tabs = $derived(VIEW_TABS[cur] || []);
</script>

{#if tabs.length}
  <nav class="vtabs" role="tablist">
    {#each tabs as tb}
      <a href="#/{tb.k}" role="tab" aria-selected={tb.k === cur} class:on={tb.k === cur}>{L(tb)}</a>
    {/each}
  </nav>
{/if}

<style>
  .vtabs { display: inline-flex; gap: 2px; background: var(--surface-2); border: 1px solid var(--line); border-radius: var(--r); padding: 3px; }
  .vtabs a { padding: .3rem .8rem; border-radius: 3px; color: var(--text-2); font-size: .88rem; font-weight: 600; white-space: nowrap; }
  .vtabs a:hover { color: var(--text); text-decoration: none; }
  .vtabs a.on { background: var(--surface-3); color: var(--text); }
</style>
