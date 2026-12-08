<script>
  // Popup comparison, opened from an item page: that item as reference plus the watch list.
  import CompareView from './CompareView.svelte';
  import { app } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';
  let { id, onclose } = $props();
  const ids = $derived([String(id), ...app.saved.map((x) => String(x.id)).filter((x) => x !== String(id))]);
</script>

<svelte:window onkeydown={(e) => e.key === 'Escape' && onclose()} />
<div class="back" role="presentation" onclick={(e) => e.target === e.currentTarget && onclose()}>
  <div class="box" role="dialog" aria-modal="true" aria-label={tx('Vergleich', 'Compare', 'Comparaison')}>
    <div class="bar">
      <h2>{tx('Vergleich mit der Merkliste', 'Compare with watch list', 'Comparer avec la liste')}</h2>
      <a href="#/compare?ids={ids.join(',')}" onclick={onclose}>{tx('Als Seite öffnen', 'Open as page', 'Ouvrir en page')}</a>
      <button class="x" onclick={onclose} aria-label={tx('Schließen', 'Close', 'Fermer')}>✕</button>
    </div>
    {#if ids.length < 2}
      <p class="muted">{tx('Merke dir weitere Gegenstände mit dem Stern, dann stehen sie hier neben diesem.', 'Remember more items with the star and they appear here next to this one.', 'Mémorise d’autres objets avec l’étoile pour les voir ici à côté de celui-ci.')}</p>
    {/if}
    <CompareView {ids} compact />
  </div>
</div>

<style>
  .back { position: fixed; inset: 0; z-index: 100; background: rgba(0, 0, 0, .7); display: flex; align-items: flex-start; justify-content: center; padding: 3vh 1rem; overflow: auto; }
  .box { background: var(--bg); border: 1px solid var(--line); box-shadow: var(--shadow); padding: .8rem 1rem 1rem; max-width: 100%; }
  .bar { display: flex; align-items: center; gap: 1rem; margin-bottom: .6rem; }
  h2 { margin: 0; font-size: 1.3rem; flex: 1; }
  .bar a { font-size: .85rem; }
  .x { background: none; border: 0; color: var(--muted); font-size: 1.1rem; cursor: pointer; }
  .x:hover { color: var(--text); }
</style>
