<script>
  // Items side by side: tooltip on top, then every value with its difference to the reference item (first column, or the one picked).
  import ItemTooltip from './ItemTooltip.svelte';
  import Icon from './Icon.svelte';
  import Money from './Money.svelte';
  import { detail, meta } from '../lib/data.js';
  import { nm, toggleSaved, isSaved } from '../lib/state.svelte.js';
  import { L, num, tx } from '../lib/i18n.js';
  import { QUALITY } from '../lib/types.js';

  let { ids, removable = true, compact = false } = $props();

  let lookups = $state(null);
  let items = $state({});
  let refId = $state(null);
  meta().then((m) => (lookups = m.lookups));
  $effect(() => {
    for (const id of ids) if (!(id in items)) detail('items', id).then((d) => (items = { ...items, [id]: d }));
  });
  const list = $derived(ids.map((id) => items[id]).filter(Boolean));
  const ref = $derived(list.find((d) => String(d.id) === String(refId)) || list[0]);

  const lk = (table, v) => { const o = lookups?.[table]?.[v]; return o ? nm(o) : null; };
  const attrVal = (d, a) => d.attrs?.find((x) => x.a === a)?.v;
  const attrIds = $derived.by(() => {
    const seen = new Map();
    // 117 = armor, it has its own row
    for (const d of list) for (const a of d.attrs || []) if (a.a !== 117 && (!seen.has(a.a) || a.innate)) seen.set(a.a, !!a.innate || seen.get(a.a));
    return [...seen.entries()].sort((x, y) => Number(y[1]) - Number(x[1])).map(([a]) => a);
  });
  const attrLabel = (a) => {
    const o = lookups?.attributes?.[a];
    return o ? { de: o.nd || o.n, en: o.n, fr: o.nf || o.n } : '#' + a;
  };

  // [label, value(d), numeric?, format]
  const ROWS = $derived([
    [{ de: 'Qualität', en: 'Quality', fr: 'Qualité' }, (d) => d.quality, false, (v) => L(QUALITY[v]), (v) => 'q' + v],
    [{ de: 'Typ', en: 'Type', fr: 'Type' }, (d) => lk('item_types', d.item_type_id), false],
    [{ de: 'Gegenstandsstufe', en: 'Item level', fr: 'Niveau d’objet' }, (d) => d.effective_level, true],
    [{ de: 'Benötigte Stufe', en: 'Required level', fr: 'Niveau requis' }, (d) => d.required_level, 'lower'],  // lower is better
    [{ de: 'Macht', en: 'Power', fr: 'Puissance' }, (d) => d.power, true],
    [{ de: 'Rüstung', en: 'Armor', fr: 'Armure' }, (d) => d.cached_armor_value, true],
    [{ de: 'Waffenschaden (Ø)', en: 'Weapon damage (avg)', fr: 'Dégâts de l’arme (moy.)' }, (d) => d.weapon_damage_min && (d.weapon_damage_min + d.weapon_damage_max) / 2, true],
    [{ de: 'Angriffskraft', en: 'Assault power', fr: 'Puissance d’attaque' }, (d) => d.weapon_power, true],
    ...attrIds.map((a) => [attrLabel(a), (d) => attrVal(d, a), true, (v) => num(Math.floor(v))]),
    [{ de: 'Zufällige Werte', en: 'Random stats', fr: 'Caractéristiques aléatoires' }, (d) => (d.has_random_attribute ? '✓' : null), false],
    [{ de: 'Verkaufswert', en: 'Sell price', fr: 'Prix de vente' }, (d) => d.sold_for_amount, false, 'money'],
  ].filter(([, f]) => list.some((d) => f(d) != null && f(d) !== 0 && f(d) !== '')));

  const good = (isNum, x) => ((isNum === 'lower' ? -x : x) > 0 ? 'up' : 'down');
  const show = (v) => v != null && v !== 0 && v !== '';
  const diff = (f, d) => {
    if (!ref || d === ref) return null;
    const a = f(d) || 0, b = f(ref) || 0;
    const x = Math.round(a) - Math.round(b);
    return x === 0 ? null : x;
  };
  // short summary per item: what it has more / less than the reference
  const summary = (d) => ROWS.filter(([, f, isNum]) => isNum).map(([label, f, isNum]) => [label, diff(f, d), isNum]).filter(([, x]) => x);
</script>

{#if lookups && list.length}
  <div class="scroll">
    <table class:compact style="--cols:{list.length}">
      <thead>
        <tr>
          <th class="lab"></th>
          {#each list as d (d.id)}
            <th class="col" class:isref={d === ref}>
              <div class="it">
                <a href="#/items/{d.id}" class={'q' + d.quality}><Icon name={d.i} size={24} q={d.quality} /><span>{nm(d)}</span></a>
                {#if removable && isSaved(d.id)}<button class="x" onclick={() => toggleSaved(d)} title={tx('Entfernen', 'Remove', 'Retirer')}>✕</button>{/if}
              </div>
              {#if list.length > 1}
                {#if d === ref}<span class="reftag">{tx('Referenz', 'Reference', 'Référence')}</span>
                {:else}<button class="mkref" onclick={() => (refId = d.id)}>{tx('Als Referenz', 'Use as reference', 'Comme référence')}</button>{/if}
              {/if}
            </th>
          {/each}
        </tr>
        <tr class="tts">
          <td class="lab"></td>
          {#each list as d (d.id)}<td class="col"><ItemTooltip {d} {lookups} /></td>{/each}
        </tr>
        {#if list.length > 1}
          <tr class="sum">
            <th class="lab">{tx('Unterschied zur Referenz', 'Difference to reference', 'Différence avec la référence')}</th>
            {#each list as d (d.id)}
              <td class="col">
                {#if d === ref}<span class="muted">—</span>
                {:else}
                  {@const s = summary(d)}
                  {#if !s.length}<span class="muted">{tx('gleiche Werte', 'same values', 'mêmes valeurs')}</span>{/if}
                  {#each s as [label, x, isNum]}<div class={good(isNum, x)}>{x > 0 ? '+' : '−'}{num(Math.abs(x))} {L(label)}</div>{/each}
                {/if}
              </td>
            {/each}
          </tr>
        {/if}
      </thead>
      <tbody>
        {#each ROWS as [label, f, isNum, fmt, cls]}
          {@const same = list.every((d) => String(f(d) ?? '') === String(f(list[0]) ?? ''))}
          <tr class:same>
            <th class="lab" scope="row">{L(label)}</th>
            {#each list as d (d.id)}
              {@const v = f(d)}
              {@const x = isNum ? diff(f, d) : null}
              <td class="col {cls && v != null ? cls(v) : ''}">
                {#if !show(v)}<span class="muted">–</span>
                {:else if fmt === 'money'}<Money v={v} cu={d.sold_for_currency} />
                {:else if fmt}{fmt(v)}
                {:else if typeof v === 'number'}{num(Math.round(v))}
                {:else}{v}{/if}
                {#if x}<span class="d {good(isNum, x)}">{x > 0 ? '+' : '−'}{num(Math.abs(x))}</span>{/if}
              </td>
            {/each}
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
  <p class="muted small">{tx('Grün/rot = mehr/weniger als die Referenz. Grau = bei allen gleich. Zufällige Werte und Runen sind nicht eingerechnet.',
    'Green/red = more/less than the reference. Grey = the same for all. Random stats and runes are not included.',
    'Vert/rouge = plus/moins que la référence. Gris = identique pour tous. Caractéristiques aléatoires et runes non comprises.')}</p>
{/if}

<style>
  .scroll { overflow-x: auto; }
  table { border-collapse: collapse; width: auto; }
  th, td { padding: .25rem .5rem; border-bottom: 1px solid var(--line-soft); text-align: left; font-variant-numeric: tabular-nums; vertical-align: top; font-size: .88rem; }
  .col { width: 300px; min-width: 300px; max-width: 300px; }
  .lab { text-align: left; color: var(--muted); font-weight: 400; white-space: nowrap; position: sticky; left: 0; background: var(--bg); z-index: 1; padding-right: 1rem; }
  thead th { border-bottom: 1px solid var(--line); font-weight: 400; }
  thead th.col.isref { box-shadow: inset 0 2px 0 var(--brand); }
  .it { display: flex; align-items: center; gap: .4rem; justify-content: space-between; }
  .it a { display: flex; align-items: center; gap: .45rem; font-family: var(--head); font-size: 1rem; min-width: 0; }
  .it a span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .x { background: none; border: 0; color: var(--muted); cursor: pointer; }
  .x:hover { color: var(--text); }
  .reftag { font-size: .72rem; color: var(--brand); }
  .mkref { background: none; border: 0; padding: 0; font: inherit; font-size: .72rem; color: var(--muted); cursor: pointer; text-decoration: underline dotted; }
  .mkref:hover { color: var(--text); }
  .tts td { border-bottom: 0; padding-top: .6rem; padding-bottom: .4rem; }
  .tts td :global(.tt) { zoom: .9; }
  .sum td, .sum th { border-bottom: 1px solid var(--line); padding-bottom: .6rem; font-size: .84rem; }
  .sum th { white-space: normal; max-width: 150px; }
  tr.same td { color: var(--muted); }
  .d { margin-left: .45rem; font-size: .8rem; }
  .up { color: var(--q3); } .down { color: #e0675c; }
  .small { font-size: .8rem; margin-top: .6rem; }
  .compact .tts td :global(.tt) { zoom: .82; }
</style>
