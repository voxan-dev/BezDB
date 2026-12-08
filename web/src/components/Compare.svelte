<script>
  // Comparison page: remembered items (or ?ids=1,2,3).
  import CompareView from './CompareView.svelte';
  import { app, clearSaved } from '../lib/state.svelte.js';
  import { tx } from '../lib/i18n.js';

  const fromUrl = (app.route.query.get('ids') || '').split(',').map((x) => x.trim()).filter(Boolean);
  const ids = $derived(fromUrl.length ? fromUrl : app.saved.map((x) => String(x.id)));
</script>

<div class="page">
  <nav class="crumbs"><a href="#/">Datacube</a><span>/</span><span>{tx('Vergleich', 'Compare', 'Comparaison')}</span></nav>
  <div class="head">
    <h1>{tx('Gegenstände vergleichen', 'Compare items', 'Comparer des objets')}</h1>
    {#if ids.length}
      <div class="actions">
        <a class="btn" href="#/compare?ids={ids.join(',')}">{tx('Link', 'Link', 'Lien')}</a>
        {#if !fromUrl.length}<button class="btn" onclick={clearSaved}>{tx('Merkliste leeren', 'Clear list', 'Vider la liste')}</button>{/if}
      </div>
    {/if}
  </div>
  {#if !ids.length}
    <p class="muted">{tx(
      'Noch nichts gemerkt. Klicke auf einer Gegenstandsseite oder in der Liste auf den Stern, dann erscheinen die Gegenstände hier nebeneinander.',
      'Nothing remembered yet. Click the star on an item page or in the item list and the items show up here side by side.',
      'Rien de mémorisé. Clique sur l’étoile d’une page d’objet ou dans la liste, les objets apparaîtront ici côte à côte.')}</p>
  {:else}
    <CompareView {ids} removable={!fromUrl.length} />
  {/if}
</div>

<style>
  .crumbs { display: flex; gap: .45rem; padding: .9rem 0 .4rem; font-size: .82rem; color: var(--muted); }
  .crumbs a { color: var(--text-2); }
  .head { display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; }
  h1 { margin: 0; font-size: 2.2rem; line-height: 1; }
  .actions { margin-left: auto; display: flex; gap: .5rem; }
</style>
