<script>
  // Star toggle for the item watch list.
  import { isSaved, toggleSaved } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';
  let { item, label = false } = $props();
  const on = $derived(isSaved(item.id));
</script>

<button class="star" class:on class:label onclick={(e) => { e.preventDefault(); e.stopPropagation(); toggleSaved(item); }}
  title={on ? tx('Von der Merkliste nehmen', 'Remove from watch list', 'Retirer de la liste') : tx('Merken (zum Vergleichen)', 'Remember (to compare)', 'Mémoriser (pour comparer)')}
  aria-pressed={on}>
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" /></svg>
  {#if label}<span>{on ? tx('Gemerkt', 'Remembered', 'Mémorisé') : tx('Merken', 'Remember', 'Mémoriser')}</span>{/if}
</button>

<style>
  .star { display: inline-flex; align-items: center; gap: .4rem; background: none; border: 0; padding: .15rem; cursor: pointer; color: var(--muted); font: inherit; font-size: .88rem; }
  .star svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.6; stroke-linejoin: round; }
  .star:hover { color: var(--text); }
  .star.on { color: var(--brand); } .star.on svg { fill: currentColor; }
  .star.label { border: 1px solid var(--line); padding: .3rem .65rem; border-radius: var(--r); }
  .star.label.on { border-color: var(--brand); }
</style>
