<script>
  // An item tooltip laid out like the one in the game: name, type line, primary values, stats, binding, requirements, price.
  import Icon from './Icon.svelte';
  import Money from './Money.svelte';
  import { app, nm } from '../lib/state.svelte.js';
  import { num, L } from '../lib/i18n.js';
  import { QUALITY } from '../lib/types.js';

  let { d, lookups } = $props();
  const de = $derived(app.lang === 'de');
  const lk = (table, v) => { const o = lookups?.[table]?.[v]; return o ? nm(o) : null; };
  const n0 = (v) => num(Math.floor(v)); // the game shows whole numbers
  const attr = (a) => nm(lookups?.attributes?.[a.a]) || '#' + a.a;
  const primary = $derived((d.attrs || []).filter((a) => a.innate));
  const secondary = $derived((d.attrs || []).filter((a) => !a.innate));
  const typeLine = $derived(lk('item_types', d.item_type_id) || lk('item_categories', d.item_category_id));
  const slot = $derived(lk('item_slots', d.item_slot_id));
  const flavor = $derived(String((de && d.fd) || d.flavor || '').replace(/<[^>]+>/g, '').replace(/\\n/g, '\n').trim());
  const bind = $derived(d.binds_on === 1 ? (de ? 'Beim Aufheben gebunden' : 'Bind on pickup') : d.binds_on === 2 ? (de ? 'Beim Ausrüsten gebunden' : 'Bind on equip') : null);
  const hasBody = $derived(d.weapon_damage_min || d.cached_armor_value || d.weapon_power || primary.length || secondary.length);
</script>

<div class="tt q{d.quality || 1}">
  <div class="top">
    <Icon name={d.i} size={52} q={d.quality} />
    <div class="tn">
      <div class="name">{nm(d)}</div>
      <div class="kind">
        {#if d.quality && QUALITY[d.quality]}<span class="ql">{L(QUALITY[d.quality])}</span>{/if}
        {#if typeLine}<span>{typeLine}</span>{/if}
      </div>
    </div>
  </div>

  {#if slot || d.effective_level || d.power}
    <div class="row meta">
      <span>{slot || ''}</span>
      <span>
        {#if d.effective_level}{de ? 'Gegenstandsstufe' : 'Item level'} <b>{d.effective_level}</b>{/if}
        {#if d.power}<span class="pw">{de ? 'Macht' : 'Power'} <b>{num(d.power)}</b></span>{/if}
      </span>
    </div>
  {/if}

  {#if hasBody}
    <div class="sep"></div>
    {#if d.weapon_damage_min}
      <div class="big"><b>{num(d.weapon_damage_min)} – {num(d.weapon_damage_max)}</b> {de ? 'Waffenschaden' : 'Weapon damage'}</div>
    {/if}
    {#if d.cached_armor_value && !primary.some((a) => /armor|rüstung/i.test(attr(a)))}
      <div class="big"><b>{num(d.cached_armor_value)}</b> {de ? 'Rüstung' : 'Armor'}</div>
    {/if}
    {#if d.weapon_power}
      <div class="big"><b>{num(d.weapon_power)}</b> {de ? 'Angriffskraft' : 'Assault power'}</div>
    {/if}
    {#each primary as a}<div class="big"><b>{n0(a.v)}</b> {attr(a)}</div>{/each}
    {#if secondary.length}
      <div class="stats">
        {#each secondary as a}<div class="st"><span class="plus">+{n0(a.v)}</span> {attr(a)}</div>{/each}
      </div>
    {/if}
    {#if d.has_random_attribute}<div class="note">{de ? 'Zusätzliche Werte werden beim Erhalt zufällig bestimmt.' : 'Additional stats are rolled when obtained.'}</div>{/if}
  {/if}

  {#if bind || d.is_unique || d.classes?.length || d.required_level || d.durability}
    <div class="sep"></div>
    {#if bind}<div class="line">{bind}</div>{/if}
    {#if d.is_unique}<div class="line">{de ? 'Einzigartig' : 'Unique'}</div>{/if}
    {#if d.classes?.length}<div class="line">{de ? 'Klassen' : 'Classes'}: {d.classes.map(nm).join(', ')}</div>{/if}
    {#if d.required_level}<div class="line">{de ? 'Benötigt Stufe' : 'Requires level'} {d.required_level}</div>{/if}
    {#if d.durability}<div class="line dim">{de ? 'Haltbarkeit' : 'Durability'} {d.durability} / {d.durability}</div>{/if}
  {/if}

  {#if flavor}<div class="sep"></div><p class="flavor">„{flavor}“</p>{/if}

  {#if d.sold_for_amount}
    <div class="sep"></div>
    <div class="row sell"><span>{de ? 'Verkaufswert' : 'Sell price'}</span><Money v={d.sold_for_amount} cu={d.sold_for_currency} /></div>
  {/if}
</div>

<style>
  .tt { --qc: var(--q1); position: relative; width: 100%; max-width: 420px; margin-top: 1rem; padding: .9rem 1rem 1rem; font-size: .92rem; line-height: 1.45;
    background: linear-gradient(180deg, #121c26, #0b1118 60%); border: 1px solid color-mix(in srgb, var(--qc) 70%, #000);
    box-shadow: 0 0 0 1px rgba(0, 0, 0, .7), 0 0 24px -6px color-mix(in srgb, var(--qc) 45%, transparent), var(--shadow); border-radius: 3px; }
  .tt::before { content: ''; position: absolute; inset: 0 0 auto; height: 2px; background: var(--qc); }
  .q2 { --qc: var(--q2); } .q3 { --qc: var(--q3); } .q4 { --qc: var(--q4); } .q5 { --qc: var(--q5); } .q6 { --qc: var(--q6); } .q7 { --qc: var(--q7); }
  .top { display: flex; gap: .8rem; align-items: center; }
  .tn { min-width: 0; }
  .name { color: var(--qc); font-weight: 700; font-size: 1.12rem; line-height: 1.2; }
  .kind { display: flex; flex-wrap: wrap; gap: .1rem .6rem; color: #9fb1c4; font-size: .82rem; margin-top: .15rem; }
  .ql { color: var(--qc); }
  .row { display: flex; justify-content: space-between; gap: 1rem; }
  .meta { margin-top: .6rem; color: #9fb1c4; font-size: .82rem; }
  .meta b { color: #e8eef5; font-weight: 600; }
  .pw { margin-left: .8rem; }
  .sep { height: 1px; margin: .6rem 0; background: linear-gradient(90deg, transparent, #2a3a4c 15%, #2a3a4c 85%, transparent); }
  .big { color: #c9d6e3; font-size: 1rem; }
  .big b { color: #fff; font-size: 1.15rem; font-weight: 700; font-variant-numeric: tabular-nums; margin-right: .25rem; }
  .stats { margin-top: .35rem; display: grid; gap: .1rem; }
  .st { color: #d8e2ec; }
  .plus { color: #6fe08a; font-weight: 600; font-variant-numeric: tabular-nums; }
  .note { margin-top: .35rem; color: #7f93a8; font-size: .8rem; font-style: italic; }
  .line { color: #d8e2ec; }
  .dim { color: #8ea2b6; }
  .flavor { margin: 0; color: #e6c56e; font-style: italic; white-space: pre-line; }
  .sell { color: #9fb1c4; font-size: .85rem; align-items: center; }
</style>
