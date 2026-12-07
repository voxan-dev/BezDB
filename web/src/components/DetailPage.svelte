<script>
  import { detail, meta } from '../lib/data.js';
  import { app, nm } from '../lib/state.svelte.js';
  import { t, L, num } from '../lib/i18n.js';
  import { TYPES, QUALITY, FACTION, RANK, ELITE, SCHOOL, CLASS_ID } from '../lib/types.js';
  import Icon from './Icon.svelte';
  import Ref from './Ref.svelte';
  import Money from './Money.svelte';
  import RefTable from './RefTable.svelte';
  import Coords from './Coords.svelte';

  let { type, id } = $props();
  const T = TYPES[type];
  let d = $state(undefined);
  let lookups = $state({});
  let extra = $state(null);

  Promise.all([detail(type, id), meta()]).then(([x, m]) => { d = x; lookups = m.lookups; });
  if (T.extra === 'contractRewards') fetch('data/contracts/rewards.json').then((r) => r.json()).then((x) => (extra = x));

  const BIND = { 1: { de: 'Beim Aufheben gebunden', en: 'Bind on pickup' }, 2: { de: 'Beim Ausrüsten gebunden', en: 'Bind on equip' } };
  const lk = (table, v) => { const o = lookups[table]?.[v]; return o ? nm(o) : null; };

  // Curated facts per type: [label, value-or-fn]
  const FACTS = {
    items: (x) => [
      [{ de: 'Qualität', en: 'Quality' }, x.quality && { cls: 'q' + x.quality, text: L(QUALITY[x.quality]) }],
      [{ de: 'Familie', en: 'Family' }, lk('item_families', x.item_family_id)],
      [{ de: 'Kategorie', en: 'Category' }, lk('item_categories', x.item_category_id)],
      [{ de: 'Typ', en: 'Type' }, lk('item_types', x.item_type_id)],
      [{ de: 'Platz', en: 'Slot' }, lk('item_slots', x.item_slot_id)],
      [{ de: 'Benötigte Stufe', en: 'Required level' }, x.required_level],
      [{ de: 'Gegenstandsstufe', en: 'Item level' }, x.effective_level],
      [{ de: 'Macht', en: 'Power' }, x.power],
      [{ de: 'Rüstung', en: 'Armor' }, x.cached_armor_value],
      [{ de: 'Waffenschaden', en: 'Weapon damage' }, x.weapon_damage_min && `${num(x.weapon_damage_min)} – ${num(x.weapon_damage_max)}`],
      [{ de: 'Angriffskraft', en: 'Assault power' }, x.weapon_power],
      [{ de: 'Bindung', en: 'Binding' }, L(BIND[x.binds_on])],
      [{ de: 'Stapel', en: 'Stack' }, x.stacks > 1 ? x.stacks : null],
      [{ de: 'Haltbarkeit', en: 'Durability' }, x.durability],
      [{ de: 'Verkaufswert', en: 'Sell price' }, x.sold_for_amount && { money: x.sold_for_amount, cu: x.sold_for_currency }],
      [{ de: 'Einzigartig', en: 'Unique' }, x.is_unique ? '✓' : null],
      [{ de: 'Dekor', en: 'Decor' }, x.decor && { ref: x.decor }],
      [{ de: 'Klassen', en: 'Classes' }, x.classes && x.classes.map(nm).join(', ')],
      [t('gameId'), x.id],
    ],
    creatures: (x) => [
      [{ de: 'Gebiet', en: 'Zone' }, x.zone && { ref: x.zone }],
      [{ de: 'Stufe', en: 'Level' }, x.level_min && (x.level_min === x.level_max ? x.level_max : `${x.level_min} – ${x.level_max}`)],
      [{ de: 'Rang', en: 'Rank' }, L(RANK[x.rank])],
      [{ de: 'Gruppe', en: 'Group size' }, L(ELITE[x.eliteness])],
      [{ de: 'Lebenspunkte', en: 'Health' }, x.health_max && (x.health_min && x.health_min !== x.health_max ? `${num(x.health_min)} – ${num(x.health_max)}` : num(x.health_max))],
      [{ de: 'Schild', en: 'Shield' }, x.shield && num(x.shield)],
      [{ de: 'Unterbrechungsrüstung', en: 'Interrupt armor' }, x.interrupt_armor_max],
      [{ de: 'Zugehörigkeit', en: 'Affiliation' }, x.affiliation],
      [{ de: 'Art', en: 'Kind' }, x.creature_or_object === 'object' ? (app.lang === 'de' ? 'Objekt' : 'Object') : null],
      [{ de: 'Händler', en: 'Vendor' }, x.is_vendor ? '✓' : null],
      [{ de: 'Selten', en: 'Rare' }, x.is_rare ? '✓' : null],
    ],
    quests: (x) => [
      [{ de: 'Stufe', en: 'Level' }, x.level],
      [{ de: 'Ab Stufe', en: 'Minimum level' }, x.min_level],
      [{ de: 'Kategorie', en: 'Category' }, x.category && nm(x.category)],
      [{ de: 'Episode', en: 'Episode' }, x.episode && nm(x.episode)],
      [{ de: 'Fraktion', en: 'Faction' }, fac(x)],
      [{ de: 'EP', en: 'XP' }, x.reward_xp && num(x.reward_xp)],
      [{ de: 'Belohnung', en: 'Reward' }, x.reward_cash && { money: x.reward_cash }],
      [{ de: 'Teilbar', en: 'Shareable' }, x.shareable ? '✓' : null],
      [t('gameId'), x.game_id],
    ],
    spells: (x) => [
      [{ de: 'Klasse', en: 'Class' }, L(CLASS_ID[x.classid])],
      [{ de: 'Rang', en: 'Tier' }, x.tier],
      [{ de: 'Wirken', en: 'Cast' }, x.castinfo],
      [{ de: 'Reichweite', en: 'Range' }, x.rangemax && `${x.rangemin ?? 0} – ${x.rangemax} m`],
      [{ de: 'Abklingzeit', en: 'Cooldown' }, x.cooldown],
      [{ de: 'Kosten', en: 'Cost' }, x.castcost],
      [{ de: 'Ziel', en: 'Target' }, x.target],
      [{ de: 'Bewegung', en: 'Mobility' }, x.mobility],
      [{ de: 'Schule', en: 'School' }, L(SCHOOL[x.school])],
      [t('gameId'), x.game_id],
    ],
    schematics: (x) => [
      [{ de: 'Beruf', en: 'Tradeskill' }, x.skill && nm(x.skill)],
      [{ de: 'Stufe', en: 'Tier' }, x.tier],
      [{ de: 'Ergebnis', en: 'Creates' }, x.item && { ref: x.item }],
      [{ de: 'Anzahl', en: 'Count' }, x.create_count],
      [{ de: 'Basisbauplan', en: 'Base schematic' }, x.parent && { ref: x.parent }],
      [{ de: 'EP Herstellen', en: 'Craft XP' }, x.xp_craft],
    ],
    decor: (x) => [
      [{ de: 'Art', en: 'Type' }, x.dtype && nm(x.dtype)],
      [{ de: 'Preis', en: 'Price' }, x.cost && { money: x.cost, cu: x.currency_id }],
      [{ de: 'Gegenstand', en: 'Item' }, x.item && { ref: x.item }],
    ],
    skies: (x) => [[{ de: 'Preis', en: 'Price' }, x.cost && { money: x.cost, cu: x.currency_id }]],
  };
  const fac = (x) => (x.is_exile && x.is_dominion ? L(FACTION.B) : x.is_exile ? L(FACTION.E) : x.is_dominion ? L(FACTION.D) : null);
  const genericFacts = (x) => [
    [{ de: 'Gebiet', en: 'Zone' }, x.zone && (x.zone.t ? { ref: x.zone } : x.zone)],
    [{ de: 'Pfad', en: 'Path' }, x.path && nm(x.path)],
    [{ de: 'Gruppe', en: 'Group' }, x.group ? nm(x.group) : typeof x.group === 'string' ? x.group : null],
    [{ de: 'Quest', en: 'Quest' }, x.quest && { ref: x.quest }],
    [{ de: 'Zauber', en: 'Spell' }, x.spell && { ref: x.spell }],
    [{ de: 'Punkte', en: 'Points' }, x.points ?? x.xp],
    [{ de: 'Ziele', en: 'Goals' }, x.goals],
    [{ de: 'Fraktion', en: 'Faction' }, fac(x)],
    [{ de: 'Übergeordnet', en: 'Parent' }, x.parent && (x.parent.t ? { ref: x.parent } : x.parent)],
    [{ de: 'Benötigt', en: 'Required' }, x.num_required > 1 ? x.num_required : null],
    [{ de: 'Band', en: 'Volume' }, x.volume_name],
    [t('gameId'), x.game_id],
  ];

  const facts = $derived(d ? (FACTS[type] || genericFacts)(d).filter(([, v]) => v !== null && v !== undefined && v !== '' && v !== 0 && v !== false) : []);

  // Texts: [english key, german key, label]
  const TEXTS = [['flavor', 'fd', null], ['description', 'dd', null], ['summary', 'sd', null], ['summary_text', 'sd', null],
    ['done_text', null, { de: 'Abschluss', en: 'Completion' }], ['unlock_text', null, { de: 'Freischaltung', en: 'Unlock' }],
    ['format', 'fmd', { de: 'Anzeige', en: 'Shown as' }], ['description_done', null, { de: 'Erledigt', en: 'Done' }]];
  const strip = (v) => String(v).replace(/<[^>]+>/g, '').replace(/\\n/g, '\n').trim();
  const texts = $derived(d ? TEXTS.map(([e, g, label]) => [label, strip((app.lang === 'de' && g && d[g]) || d[e] || '')]).filter(([, v]) => v) : []);
  const listOf = (k) => (k === 'costs' ? d.costs.map((c) => (c.item ? { ...c.item, a: c.a } : { money: c.a })) : d[k]);

  // Relation sections in display order
  const SECTIONS = [
    ['drops', { de: 'Erbeutet von', en: 'Dropped by' }], ['vendors', { de: 'Verkauft von', en: 'Sold by' }],
    ['quests', { de: 'Questbelohnung', en: 'Quest reward' }], ['craftedBy', { de: 'Hergestellt durch', en: 'Crafted by' }],
    ['containedIn', { de: 'Enthalten in', en: 'Contained in' }], ['contains', { de: 'Enthält', en: 'Contains' }],
    ['challenges', { de: 'Herausforderungen', en: 'Challenges' }], ['factionRewards', { de: 'Rufbelohnung', en: 'Reputation reward' }],
    ['episodes', { de: 'Pfad-Episoden', en: 'Path episodes' }], ['salvage', { de: 'Wiederverwertung ergibt', en: 'Salvages into' }],
    ['salvagedFrom', { de: 'Wiederverwertet aus', en: 'Salvaged from' }], ['usedIn', { de: 'Material für', en: 'Used in' }],
    ['effects', { de: 'Effekte', en: 'Effects' }],
    ['sells', { de: 'Verkauft', en: 'Sells' }], ['spells', { de: 'Fähigkeiten', en: 'Abilities' }],
    ['starts', { de: 'Startet Quests', en: 'Starts quests' }], ['finishes', { de: 'Beendet Quests', en: 'Ends quests' }],
    ['questTarget', { de: 'Questziel in', en: 'Quest target in' }], ['events', { de: 'Events', en: 'Events' }],
    ['missions', { de: 'Pfad-Missionen', en: 'Path missions' }],
    ['objectives', { de: 'Ziele', en: 'Objectives' }], ['rewardItems', { de: 'Belohnungen', en: 'Rewards' }],
    ['rewardCurrencies', { de: 'Währungen', en: 'Currencies' }], ['rewardRep', { de: 'Ruf', en: 'Reputation' }],
    ['givers', { de: 'Questgeber', en: 'Quest giver' }], ['finishers', { de: 'Abgabe bei', en: 'Turn in to' }],
    ['targets', { de: 'Ziele', en: 'Targets' }], ['zones', { de: 'Gebiete', en: 'Zones' }],
    ['rewards', { de: 'Belohnungen', en: 'Rewards' }], ['creatures', { de: 'Kreaturen', en: 'Creatures' }],
    ['materials', { de: 'Materialien', en: 'Materials' }], ['items', { de: 'Gegenstände', en: 'Items' }],
    ['titles', { de: 'Titel', en: 'Titles' }], ['achievements', { de: 'Erfolge', en: 'Achievements' }],
    ['buys', { de: 'Damit kaufbar', en: 'Buys' }], ['costs', { de: 'Kosten', en: 'Costs' }],
  ];
  const OVERRIDE = { creatures: { drops: { de: 'Beute', en: 'Loot' } } };
  const sections = $derived(d ? SECTIONS.map(([k, l]) => [k, OVERRIDE[type]?.[k] || l]).filter(([k]) => Array.isArray(d[k]) && d[k].length && !(type === 'creatures' && k === 'zones')) : []);

  const RAW_SKIP = new Set(['n', 'nd', 'i', 'id', 'jid', 'fd', 'dd', 'sd', 'fmd', 'coords', 'shots', 'map', 'mapPts']);
  const raw = $derived(d ? Object.entries(d).filter(([k, v]) => !RAW_SKIP.has(k) && !k.endsWith('N') && (typeof v !== 'object' || v === null)) : []);
  const contractRewards = $derived(extra && d ? extra.filter((r) => r.ctype === d.contract_type) : []);
  const otherName = $derived(d && (app.lang === 'de' ? (d.nd && d.nd !== d.n ? d.n : null) : d.nd && d.nd !== d.n ? d.nd : null));
</script>

<div class="page">
  {#if d === undefined}
    <div class="loading">{t('loading')}</div>
  {:else if d === null}
    <p>{t('notFound')}</p>
  {:else}
    <nav class="crumbs"><a href="#/">Datacube</a><span>/</span><a href="#/{type}">{L(T)}</a></nav>
    <header class="dhead">
      {#if d.i || (T.icon && !d.shots?.length)}<Icon name={d.i} size={72} q={d.quality} />{/if}
      <div>
        <h1 class={d.quality ? 'q' + d.quality : ''}>{nm(d) || '—'}</h1>
        <p class="sub">
          <span class="badge">{L(T.one)}</span>
          {#if otherName}<span class="alt">{otherName}</span>{/if}
        </p>
      </div>
    </header>

    {#if d.shots?.length}
      <div class="shots">{#each d.shots as s}<Icon name={s} size={180} />{/each}</div>
    {/if}

    <div class="layout">
      <aside>
        {#if facts.length}
          <section class="card facts">
            <h2>{t('facts')}</h2>
            <dl>
              {#each facts as [label, v]}
                <dt>{L(label)}</dt>
                <dd>
                  {#if v && typeof v === 'object' && v.ref}<Ref r={v.ref} />
                  {:else if v && typeof v === 'object' && v.money != null}<Money v={v.money} cu={v.cu} />
                  {:else if v && typeof v === 'object' && v.cls}<span class={v.cls}>{v.text}</span>
                  {:else}{typeof v === 'number' ? num(v) : v}{/if}
                </dd>
              {/each}
            </dl>
          </section>
        {/if}
        {#if d.attrs?.length}
          <section class="card facts">
            <h2>{app.lang === 'de' ? 'Werte' : 'Stats'}</h2>
            <dl>{#each d.attrs as a}<dt>{nm(lookups.attributes?.[a.a]) || '#' + a.a}</dt><dd>+{num(a.v)}</dd>{/each}</dl>
          </section>
        {/if}
        {#if d.coords?.length}
          <section class="card"><h2>{t('locations')}</h2><Coords points={d.coords} map={d.map} /></section>
        {/if}
        {#if raw.length}
          <details class="card raw">
            <summary>{t('raw')}</summary>
            <dl>{#each raw as [k, v]}<dt>{k}</dt><dd>{String(v)}</dd>{/each}</dl>
          </details>
        {/if}
      </aside>

      <div class="content">
        {#if ['mounts', 'pets', 'decor', 'items'].includes(type)}{#await import('./ModelView.svelte') then M}<M.default kind={type} {id} />{/await}{/if}
        {#each texts as [label, v]}
          <section class="card text">
            {#if label}<h2>{L(label)}</h2>{/if}
            <p>{v}</p>
          </section>
        {/each}
        {#each sections as [k, label]}
          <section class="card">
            <h2>{L(label)} <span class="n">{num(d[k + 'N'] || d[k].length)}</span></h2>
            <RefTable items={listOf(k)} kind={k} {lookups} />
            {#if d[k + 'N'] > d[k].length}<p class="muted more">{t('showing')} {d[k].length} {t('of')} {num(d[k + 'N'])}</p>{/if}
          </section>
        {/each}
        {#if contractRewards.length}
          <section class="card">
            <h2>{app.lang === 'de' ? 'Vertragsbelohnungen' : 'Contract rewards'}</h2>
            <RefTable items={contractRewards.filter((r) => r.item).map((r) => ({ ...r.item, tier: r.tier, a: r.a }))} kind="rewards" {lookups} />
          </section>
        {/if}
      </div>
    </div>
  {/if}
</div>

<style>
  .crumbs { display: flex; gap: .5rem; margin: 1.6rem 0 .8rem; font-size: .85rem; color: var(--muted); }
  .crumbs a { color: var(--text-2); }
  .dhead { display: flex; align-items: center; gap: 1.1rem; margin-bottom: 1.5rem; }
  h1 { margin: 0; font-size: clamp(1.5rem, 3vw, 2.1rem); letter-spacing: -.01em; line-height: 1.15; }
  .sub { display: flex; gap: .7rem; align-items: center; margin: .45rem 0 0; color: var(--muted); }
  .badge { font-size: .75rem; padding: .15rem .55rem; border-radius: 6px; background: var(--accent-soft); color: var(--accent); font-weight: 600; }
  .alt { font-size: .9rem; }
  .shots { display: flex; gap: .8rem; overflow-x: auto; margin-bottom: 1.2rem; }
  .layout { display: grid; grid-template-columns: minmax(260px, 340px) 1fr; gap: 1.2rem; align-items: start; }
  aside, .content { display: grid; gap: 1.2rem; min-width: 0; }
  h2 { font-size: .8rem; text-transform: uppercase; letter-spacing: .12em; color: var(--muted); margin: 0 0 .8rem; font-weight: 600; }
  h2 .n { color: var(--text-2); margin-left: .35rem; letter-spacing: 0; }
  dl { display: grid; grid-template-columns: auto 1fr; gap: .5rem 1rem; margin: 0; font-size: .92rem; }
  dt { color: var(--muted); }
  dd { margin: 0; text-align: right; overflow-wrap: anywhere; }
  .text p { white-space: pre-line; margin: 0; line-height: 1.6; color: var(--text-2); }
  .raw summary { cursor: pointer; color: var(--muted); font-size: .85rem; }
  .raw dl { margin-top: .8rem; font-size: .8rem; font-family: var(--mono); }
  .more { font-size: .82rem; margin: .6rem 0 0; }
  .loading { padding: 4rem 0; color: var(--muted); }
  @media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }
</style>
