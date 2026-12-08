<script>
  // Item comparison: remembered items (or ?ids=1,2,3) side by side, tooltip on top, values below with the best per row marked.
  import ItemTooltip from './ItemTooltip.svelte';
  import Icon from './Icon.svelte';
  import Money from './Money.svelte';
  import { detail, meta } from '../lib/data.js';
  import { app, nm, toggleSaved, clearSaved } from '../lib/state.svelte.js';
  import { L, num, tx } from '../lib/i18n.js';
  import { QUALITY } from '../lib/types.js';

  const fromUrl = (app.route.query.get('ids') || '').split(',').map((x) => x.trim()).filter(Boolean);
  const ids = $derived(fromUrl.length ? fromUrl : app.saved.map((x) => String(x.id)));

  let lookups = $state(null);
  let items = $state({});
  meta().then((m) => (lookups = m.lookups));
  $effect(() => {
    for (const id of ids) if (!(id in items)) detail('items', id).then((d) => (items = { ...items, [id]: d }));
  });
  const list = $derived(ids.map((id) => items[id]).filter(Boolean));

  const lk = (table, v) => { const o = lookups?.[table]?.[v]; return o ? nm(o) : null; };
  const attrVal = (d, a) => d.attrs?.find((x) => x.a === a)?.v;
  // attribute rows: every attribute any item has, innate ones first
  const attrIds = $derived.by(() => {
    const seen = new Map();
    // 117 = armor, it has its own row
    for (const d of list) for (const a of d.attrs || []) if (a.a !== 117 && (!seen.has(a.a) || a.innate)) seen.set(a.a, !!a.innate || seen.get(a.a));
    return [...seen.entries()].sort((x, y) => Number(y[1]) - Number(x[1])).map(([a]) => a);
  });

  // [label, value(d), best: 'max' | null, format]
  const ROWS = $derived([
    [{ de: 'Qualität', en: 'Quality', fr: 'Qualité' }, (d) => d.quality, null, (v) => L(QUALITY[v]), (v) => 'q' + v],
    [{ de: 'Typ', en: 'Type', fr: 'Type' }, (d) => lk('item_types', d.item_type_id), null],
    [{ de: 'Platz', en: 'Slot', fr: 'Emplacement' }, (d) => lk('item_slots', d.item_slot_id), null],
    [{ de: 'Gegenstandsstufe', en: 'Item level', fr: 'Niveau d’objet' }, (d) => d.effective_level, 'max'],
    [{ de: 'Benötigte Stufe', en: 'Required level', fr: 'Niveau requis' }, (d) => d.required_level, null],
    [{ de: 'Macht', en: 'Power', fr: 'Puissance' }, (d) => d.power, 'max'],
    [{ de: 'Rüstung', en: 'Armor', fr: 'Armure' }, (d) => d.cached_armor_value, 'max'],
    [{ de: 'Waffenschaden (Ø)', en: 'Weapon damage (avg)', fr: 'Dégâts de l’arme (moy.)' }, (d) => d.weapon_damage_min && (d.weapon_damage_min + d.weapon_damage_max) / 2, 'max'],
    [{ de: 'Angriffskraft', en: 'Assault power', fr: 'Puissance d’attaque' }, (d) => d.weapon_power, 'max'],
    ...attrIds.map((a) => [lookups?.attributes?.[a] ? { de: lookups.attributes[a].nd || lookups.attributes[a].n, en: lookups.attributes[a].n, fr: lookups.attributes[a].nf || lookups.attributes[a].n } : '#' + a, (d) => attrVal(d, a), 'max', (v) => num(Math.floor(v))]),
    [{ de: 'Zufällige Werte', en: 'Random stats', fr: 'Caractéristiques aléatoires' }, (d) => (d.has_random_attribute ? '✓' : null), null],
    [{ de: 'Verkaufswert', en: 'Sell price', fr: 'Prix de vente' }, (d) => d.sold_for_amount, null, 'money'],
  ].filter(([, f]) => list.some((d) => f(d) != null && f(d) !== 0 && f(d) !== '')));

  const best = (f) => {
    const vs = list.map(f).filter((v) => typeof v === 'number');
    return vs.length > 1 && Math.max(...vs) !== Math.min(...vs) ? Math.max(...vs) : null;
  };
  const shareUrl = $derived(`#/compare?ids=${ids.join(',')}`);
</script>

<div class="page wide">
  <nav class="crumbs"><a href="#/">Datacube</a><span>/</span><span>{tx('Vergleich', 'Compare', 'Comparaison')}</span></nav>
  <div class="head">
    <h1>{tx('Gegenstände vergleichen', 'Compare items', 'Comparer des objets')}</h1>
    {#if ids.length}
      <div class="actions">
        <a class="btn" href={shareUrl} title={tx('Link zu genau diesem Vergleich', 'Link to this comparison', 'Lien vers cette comparaison')}>{tx('Link', 'Link', 'Lien')}</a>
        {#if !fromUrl.length}<button class="btn" onclick={clearSaved}>{tx('Merkliste leeren', 'Clear list', 'Vider la liste')}</button>{/if}
      </div>
    {/if}
  </div>

  {#if !ids.length}
    <p class="muted">{tx(
      'Noch nichts gemerkt. Klicke auf einer Gegenstandsseite oder in der Liste auf den Stern, dann erscheinen die Gegenstände hier nebeneinander.',
      'Nothing remembered yet. Click the star on an item page or in the item list and the items show up here side by side.',
      'Rien de mémorisé. Clique sur l’étoile d’une page d’objet ou dans la liste, les objets apparaîtront ici côte à côte.')}</p>
  {:else if lookups}
    <div class="scroll">
      <table style="--cols:{list.length}; --z:{list.length >= 4 ? 0.84 : 1}">
        <thead>
          <tr>
            <th class="lab"></th>
            {#each list as d (d.id)}
              <th>
                <div class="it">
                  <a href="#/items/{d.id}" class={'q' + d.quality}><Icon name={d.i} size={28} q={d.quality} /><span>{nm(d)}</span></a>
                  {#if !fromUrl.length}<button class="x" onclick={() => toggleSaved(d)} title={tx('Entfernen', 'Remove', 'Retirer')}>✕</button>{/if}
                </div>
              </th>
            {/each}
          </tr>
          <tr class="tts">
            <td class="lab"></td>
            {#each list as d (d.id)}<td><ItemTooltip {d} {lookups} /></td>{/each}
          </tr>
        </thead>
        <tbody>
          {#each ROWS as [label, f, mode, fmt, cls]}
            {@const b = mode === 'max' ? best(f) : null}
            <tr>
              <th class="lab" scope="row">{L(label)}</th>
              {#each list as d (d.id)}
                {@const v = f(d)}
                <td class:best={b != null && v === b} class={cls && v != null ? cls(v) : ''}>
                  {#if v == null || v === 0 || v === ''}<span class="muted">–</span>
                  {:else if fmt === 'money'}<Money v={v} cu={d.sold_for_currency} />
                  {:else if fmt}{fmt(v)}
                  {:else if typeof v === 'number'}{num(Math.round(v))}
                  {:else}{v}{/if}
                </td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="muted small">{tx('Grün = höchster Wert der Zeile. Zufällige Werte und Runen sind nicht eingerechnet.', 'Green = highest value in the row. Random stats and runes are not included.', 'Vert = valeur la plus haute de la ligne. Caractéristiques aléatoires et runes non comprises.')}</p>
  {/if}
</div>

<style>
  .wide { max-width: none; }
  .tts td :global(.tt) { zoom: var(--z, 1); }
  .crumbs { display: flex; gap: .45rem; padding: .9rem 0 .4rem; font-size: .82rem; color: var(--muted); }
  .crumbs a { color: var(--text-2); }
  .head { display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; }
  h1 { margin: 0; font-size: 2.2rem; line-height: 1; }
  .actions { margin-left: auto; display: flex; gap: .5rem; }
  .scroll { overflow-x: auto; }
  table { border-collapse: collapse; min-width: 100%; }
  th, td { padding: .3rem .7rem; border-bottom: 1px solid var(--line-soft); text-align: right; font-variant-numeric: tabular-nums; vertical-align: top; font-size: .9rem; }
  thead th { border-bottom: 1px solid var(--line); text-align: left; font-weight: 400; }
  .lab { text-align: left; color: var(--muted); font-weight: 400; white-space: nowrap; position: sticky; left: 0; background: var(--bg); z-index: 1; }
  thead th:not(.lab), .tts td:not(.lab), tbody td { min-width: calc(326px * var(--z, 1)); width: calc((100% - 180px) / var(--cols)); }
  th, td { padding-left: .4rem; padding-right: .4rem; }
  .it { display: flex; align-items: center; gap: .5rem; justify-content: space-between; }
  .it a { display: flex; align-items: center; gap: .5rem; font-family: var(--head); font-size: 1.05rem; min-width: 0; }
  .x { background: none; border: 0; color: var(--muted); cursor: pointer; font-size: .9rem; }
  .x:hover { color: var(--text); }
  .tts td { border-bottom: 0; padding-top: .8rem; padding-bottom: .8rem; text-align: left; }
  td.best { color: var(--q3); font-weight: 600; }
  .small { font-size: .82rem; margin-top: .8rem; }
</style>
