<script>
  // The item tooltip as the game draws it (UI/ToolTips/ToolTips.lua + ToolTipsForms.xml): frame, quality header and
  // rarity bar come from the client art (ui/tooltip/*.webp, built by pipeline/build_tooltip.py), colours from
  // ApolloColors.xml, helper order and colours from the tooltip addon.
  import Money from './Money.svelte';
  import { app, nm } from '../lib/state.svelte.js';
  import { num, tx } from '../lib/i18n.js';

  let { d, lookups } = $props();
  // the game's headline font, from the client (relative URL so the site works from any folder)
  if (typeof document !== 'undefined' && ![...document.fonts].some((f) => f.family === 'WS Header')) {
    const f = new FontFace('WS Header', `url(${new URL('ui/fonts/CubeOffcCond.ttf', document.baseURI).href})`);
    document.fonts.add(f); f.load().catch(() => {});
  }
  const de = $derived(app.lang === 'de');
  const SPR = ['Silver', 'Silver', 'White', 'Green', 'Blue', 'Purple', 'Orange', 'Pink']; // eQuality 1-7
  const QCOL = ['#7d7d7d', '#7d7d7d', '#ffffff', '#a7e065', '#67a8e1', '#7133ff', '#ffad5c', '#e167a8'];
  const q = $derived(Math.min(7, Math.max(1, d.quality || 1)));
  // absolute URLs: a relative url() inside a CSS variable resolves against the stylesheet (assets/), not the page
  const spr = (k) => `url("${new URL(`ui/tooltip/sprTooltip_${k}.webp`, document.baseURI).href}")`;
  const lk = (table, v) => { const o = lookups?.[table]?.[v]; return o ? nm(o) : null; };
  const n0 = (v) => num(Math.floor(v));
  const attr = (a) => nm(lookups?.attributes?.[a.a]) || '#' + a.a;
  const innate = $derived((d.attrs || []).filter((a) => a.innate));
  const budget = $derived((d.attrs || []).filter((a) => !a.innate));
  const typeName = $derived(lk('item_types', d.item_type_id) || lk('item_categories', d.item_category_id) || '');
  const slot = $derived(lk('item_slots', d.item_slot_id));
  const flavor = $derived(String((de && d.fd) || (app.lang === 'fr' && d.ff) || d.flavor || '').replace(/<[^>]+>/g, '').replace(/\\n/g, '\n').trim());
  const bind = $derived(d.binds_on === 1 ? (tx('Beim Aufheben gebunden', 'Bind on Pickup', 'Lié quand ramassé')) : d.binds_on === 2 ? (tx('Beim Ausrüsten gebunden', 'Bind on Equip', 'Lié quand équipé')) : null);
  const armorInnate = $derived(innate.some((a) => a.a === 117 || /armor|rüstung|armure/i.test(attr(a))));
  const hasInnate = $derived(d.weapon_damage_min || (d.cached_armor_value && !armorInnate) || innate.length);
</script>

<div class="tt" style="--qc:{QCOL[q]}; --bg:{spr('Base')}; --frame:{spr('SquareFrame_' + SPR[q])}; --head:{spr('Header_' + SPR[q])}; --bar:{spr('RarityBar_' + SPR[q])}; --line:{spr('HorzDividerLine')}">
  <div class="frame" aria-hidden="true"></div>
  <div class="items">
    <div class="header">
      <div class="name">{nm(d)}</div>
      {#if typeName}<div class="types">{typeName}</div>{/if}
      <div class="bar" aria-hidden="true"></div>
    </div>

    <div class="basic">
      {#if d.effective_level}<div>{tx('Gegenstandsstufe', 'Item Level', 'Niveau d’objet')} {d.effective_level}</div>{/if}
      {#if bind}<div>{bind}</div>{/if}
      {#if d.is_unique}<div>{tx('Einzigartig', 'Unique', 'Unique')}</div>{/if}
      {#if d.required_level}<div>{tx('Benötigt Stufe', 'Requires Level', 'Niveau requis')} {d.required_level}</div>{/if}
      {#if d.stacks > 1}<div>{tx('Stapel', 'Stack', 'Pile')}: {d.stacks}</div>{/if}
      {#if slot}<div>{tx('Platz', 'Slot', 'Emplacement')}: {slot}</div>{/if}
    </div>
    {#if d.classes?.length}<div class="green">{tx('Klassen', 'Classes', 'Classes')}: {d.classes.map(nm).join(', ')}</div>{/if}

    {#if hasInnate}
      <div class="sep" aria-hidden="true"></div>
      {#if d.weapon_damage_min}<div class="innate">{num(d.weapon_damage_min)} – {num(d.weapon_damage_max)} {tx('Waffenschaden', 'Weapon Damage', 'Dégâts de l’arme')}</div>{/if}
      {#if d.cached_armor_value && !armorInnate}<div class="innate">{num(d.cached_armor_value)} {tx('Rüstung', 'Armor', 'Armure')}</div>{/if}
      {#each innate as a}<div class="innate">{n0(a.v)} {attr(a)}</div>{/each}
    {/if}
    {#each budget as a}<div class="budget">{n0(a.v)} {attr(a)}</div>{/each}
    {#if d.has_random_attribute}<div class="budget dim">{tx('+ zufällige Werte', '+ random stats', '+ caractéristiques aléatoires')}</div>{/if}
    {#if d.power}<div class="budget dim">{tx('Macht', 'Power', 'Puissance')} {num(d.power)}</div>{/if}

    {#if flavor}<div class="flavor">{flavor}</div>{/if}

    {#if d.durability || d.sold_for_amount}
      <div class="mon">
        {#if d.durability}<div class="cyan">{tx('Haltbarkeit', 'Durability', 'Durabilité')}: {d.durability}/{d.durability}</div>{/if}
        {#if d.sold_for_amount}<div class="sell"><span>{tx('Verkaufspreis', 'Sell Price', 'Prix de vente')}</span><Money v={d.sold_for_amount} cu={d.sold_for_currency} /></div>{/if}
      </div>
    {/if}
  </div>
</div>

<style>
  .tt { position: relative; width: 320px; max-width: 100%; margin-top: 1rem; padding: 6px 2px 16px;
    font: 13px/1.35 "Segoe UI", system-ui, sans-serif; color: #39b5d4;
    border: 12px solid transparent; border-image: var(--bg) 12 fill / 12px stretch; }
  .frame { position: absolute; inset: -8px; pointer-events: none; border: 15px solid transparent; border-image: var(--frame) 15 / 15px stretch; }
  .items { position: relative; }
  .header { position: relative; margin: -14px -14px 6px; padding: 22px 26px 18px; text-align: left;
    border: 30px solid transparent; border-width: 30px 50px; border-image: var(--head) 30 50 fill / 30px 50px stretch; padding: 0; min-height: 74px;
    display: flex; flex-direction: column; justify-content: center; }
  .name { font: 600 19px/1.1 'WS Header', 'Bahnschrift', 'Arial Narrow', sans-serif; color: var(--qc); margin: -14px -22px 0; }
  .types { color: var(--qc); font-size: 12px; margin: 4px -22px 0; opacity: .95; }
  .bar { height: 8px; margin: 5px -18px -12px; background: var(--bar) center / 100% 100% no-repeat; }
  .basic { padding: 2px 12px 0; }
  .green { color: #42da00; padding: 0 12px; }
  .sep { height: 2px; margin: 9px 9px; background: var(--line) center / 100% 100% no-repeat; }
  .innate { font: 600 15px/1.35 'WS Header', 'Bahnschrift', 'Arial Narrow', sans-serif; color: #31fcf6; padding: 0 12px; font-variant-numeric: tabular-nums; }
  .budget { color: #39b5d4; padding: 0 12px; font-variant-numeric: tabular-nums; }
  .dim { opacity: .75; }
  .flavor { color: #9aaea3; padding: 10px 17px 0; white-space: pre-line; }
  .mon { padding: 10px 12px 0; }
  .cyan { color: #418c80; }
  .sell { display: flex; justify-content: space-between; align-items: center; color: #39b5d4; margin-top: 2px; }
</style>
