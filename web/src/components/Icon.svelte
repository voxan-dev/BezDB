<script>
  import { iconUrl } from '../lib/data.js';
  let { name, size = 32, q = null } = $props();
  let failed = $state(false);
  $effect(() => { name; failed = false; });
</script>

<span class="icon {q ? 'qb' + q : ''}" style="--s:{size}px">
  {#if name && !failed}
    <img src={iconUrl(name)} alt="" loading="lazy" width={size} height={size} onerror={() => (failed = true)} />
  {:else}
    <span class="ph"></span>
  {/if}
</span>

<style>
  .icon { width: var(--s); height: var(--s); flex: none; border-radius: 3px; overflow: hidden; display: inline-grid;
    background: var(--surface-3); box-shadow: inset 0 0 0 1px var(--line); }
  .icon img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .ph { background: radial-gradient(circle at 50% 40%, var(--surface-2), var(--surface-3)); }
  .qb3 { box-shadow: inset 0 0 0 1px var(--q3); } .qb4 { box-shadow: inset 0 0 0 1px var(--q4); }
  .qb5 { box-shadow: inset 0 0 0 1px var(--q5); } .qb6 { box-shadow: inset 0 0 0 1px var(--q6); }
  .qb7 { box-shadow: inset 0 0 0 1px var(--q7); }
</style>
