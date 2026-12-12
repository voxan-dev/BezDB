<script>
  // Loads the 3D viewer (three.js, ~600 kB) only when it is needed. On phones and other weak devices
  // the model is not loaded by itself: a button shows that there is one, a tap loads it.
  import { D } from '../lib/base.js';
  import { tx } from '../lib/i18n.js';
  import { light3D } from '../lib/device.js';
  let { kind, id, auto = false, ...rest } = $props();

  let want = $state(auto || !light3D());
  let has = $state(null);   // phones: is there a model at all? (objects/index.json)
  $effect(() => {
    if (want) return;
    const k = kind, i = id;
    objIndex().then((idx) => { if (k === kind && i === id) has = !!idx?.[k]?.[i]; });
  });
</script>

<script module>
  let idxP = null;
  const objIndex = () => (idxP ||= fetch(D + 'objects/index.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
</script>

{#if want}
  {#await import('./ModelView.svelte') then M}<M.default {kind} {id} {...rest} />{/await}
{:else if has}
  <button class="load ghost" onclick={() => (want = true)}>
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2 21 7v10l-9 5-9-5V7z" /><path d="M3 7l9 5 9-5M12 12v10" /></svg>
    {tx('3D-Modell anzeigen', 'Show 3D model', 'Afficher le modèle 3D')}
  </button>
{/if}

<style>
  .load { display: flex; align-items: center; gap: .5rem; margin: .8rem 0; padding: .55rem .9rem; }
  .load svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round; }
</style>
