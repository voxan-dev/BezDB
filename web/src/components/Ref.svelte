<script>
  import Icon from './Icon.svelte';
  import { nm } from '../lib/state.svelte.js';
  import { TYPES } from '../lib/types.js';
  let { r, icon = true, size = 24 } = $props();
  const showIcon = $derived(icon && (r.i || TYPES[r.t]?.icon));
</script>

<a class="ref {r.q ? 'q' + r.q : ''}" href="#/{r.t}/{r.id}">
  {#if showIcon}<Icon name={r.i} {size} q={r.q} />{/if}
  <span class="n">{nm(r)}</span>
</a>

<style>
  .ref { display: inline-flex; align-items: center; gap: .55rem; min-width: 0; }
  .n { overflow: hidden; text-overflow: ellipsis; }
</style>
