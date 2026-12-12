<script>
  import { D } from '../lib/base.js';
  import { detail, meta } from '../lib/data.js';
  import { app, nm, altName, remember } from '../lib/state.svelte.js';
  import { t, L, num, tx } from '../lib/i18n.js';
  import { TYPES, QUALITY, FACTION, RANK, ELITE, SCHOOL, CLASS_ID } from '../lib/types.js';
  import Icon from './Icon.svelte';
  import Ref from './Ref.svelte';
  import Money from './Money.svelte';
  import RefTable from './RefTable.svelte';
  import Coords from './Coords.svelte';
  import SaveStar from './SaveStar.svelte';
  import GiveCommand from './GiveCommand.svelte';
  import CompareModal from './CompareModal.svelte';
  import ItemTooltip from './ItemTooltip.svelte';
  import SpellDamage from './SpellDamage.svelte';
  import CreatureDamage from './CreatureDamage.svelte';
  import CreatureVoices from './CreatureVoices.svelte';
  import BezgelorFight from './BezgelorFight.svelte';

  let { type, id } = $props();
  const T = TYPES[type];
  let d = $state(undefined);
  let lookups = $state({});
  let extra = $state(null);

  Promise.all([detail(type, id), meta()]).then(([x, m]) => { d = x; lookups = m.lookups; if (x) remember(type, id, x); });
  if (T.extra === 'contractRewards') fetch(D + 'data/contracts/rewards.json').then((r) => r.json()).then((x) => (extra = x));

  const BIND = { 1: { de: 'Beim Aufheben gebunden', en: 'Bind on pickup', fr: 'Lié quand ramassé' }, 2: { de: 'Beim Ausrüsten gebunden', en: 'Bind on equip', fr: 'Lié quand équipé' } };
  const lk = (table, v) => { const o = lookups[table]?.[v]; return o ? nm(o) : null; };

  // Curated facts per type: [label, value-or-fn]
  const FACTS = {
    items: (x) => [
      [{ de: 'Qualität', en: 'Quality', fr: 'Qualité' }, x.quality && { cls: 'q' + x.quality, text: L(QUALITY[x.quality]) }],
      [{ de: 'Familie', en: 'Family', fr: 'Famille' }, lk('item_families', x.item_family_id)],
      [{ de: 'Kategorie', en: 'Category', fr: 'Catégorie' }, lk('item_categories', x.item_category_id)],
      [{ de: 'Typ', en: 'Type', fr: 'Type' }, lk('item_types', x.item_type_id)],
      [{ de: 'Platz', en: 'Slot', fr: 'Emplacement' }, lk('item_slots', x.item_slot_id)],
      [{ de: 'Benötigte Stufe', en: 'Required level', fr: 'Niveau requis' }, x.required_level],
      [{ de: 'Gegenstandsstufe', en: 'Item level', fr: 'Niveau d’objet' }, x.effective_level],
      [{ de: 'Macht', en: 'Power', fr: 'Puissance' }, x.power],
      [{ de: 'Rüstung', en: 'Armor', fr: 'Armure' }, x.cached_armor_value],
      [{ de: 'Waffenschaden', en: 'Weapon damage', fr: 'Dégâts de l’arme' }, x.weapon_damage_min && `${num(x.weapon_damage_min)} – ${num(x.weapon_damage_max)}`],
      [{ de: 'Angriffskraft', en: 'Assault power', fr: 'Puissance d’attaque' }, x.weapon_power],
      [{ de: 'Bindung', en: 'Binding', fr: 'Lien' }, L(BIND[x.binds_on])],
      [{ de: 'Stapel', en: 'Stack', fr: 'Pile' }, x.stacks > 1 ? x.stacks : null],
      [{ de: 'Haltbarkeit', en: 'Durability', fr: 'Durabilité' }, x.durability],
      [{ de: 'Verkaufswert', en: 'Sell price', fr: 'Prix de vente' }, x.sold_for_amount && { money: x.sold_for_amount, cu: x.sold_for_currency }],
      [{ de: 'Einzigartig', en: 'Unique', fr: 'Unique' }, x.is_unique ? '✓' : null],
      [{ de: 'Dekor', en: 'Decor', fr: 'Décoration' }, x.decor && { ref: x.decor }],
      [{ de: 'Klassen', en: 'Classes', fr: 'Classes' }, x.classes && x.classes.map(nm).join(', ')],
      [t('gameId'), x.id],
    ],
    creatures: (x) => [
      [{ de: 'Gebiet', en: 'Zone', fr: 'Zone' }, x.zone && { ref: x.zone }],
      [{ de: 'Stufe', en: 'Level', fr: 'Niveau' }, x.level_min && (x.level_min === x.level_max ? x.level_max : `${x.level_min} – ${x.level_max}`)],
      [{ de: 'Rang', en: 'Rank', fr: 'Rang' }, L(RANK[x.rank])],
      [{ de: 'Gruppe', en: 'Group size', fr: 'Taille du groupe' }, L(ELITE[x.eliteness])],
      [{ de: 'Lebenspunkte', en: 'Health', fr: 'Santé' }, x.health_max && (x.health_min && x.health_min !== x.health_max ? `${num(x.health_min)} – ${num(x.health_max)}` : num(x.health_max))],
      [{ de: 'Schild', en: 'Shield', fr: 'Bouclier' }, x.shield && num(x.shield)],
      [{ de: 'Unterbrechungsrüstung', en: 'Interrupt armor', fr: 'Armure d’interruption' }, x.interrupt_armor_max],
      [{ de: 'Zugehörigkeit', en: 'Affiliation', fr: 'Affiliation' }, x.affiliation],
      [{ de: 'Art', en: 'Kind', fr: 'Genre' }, x.creature_or_object === 'object' ? (tx('Objekt', 'Object', 'Objet')) : null],
      [{ de: 'Händler', en: 'Vendor', fr: 'Marchand' }, x.is_vendor ? '✓' : null],
      [{ de: 'Selten', en: 'Rare', fr: 'Rare' }, x.is_rare ? '✓' : null],
    ],
    quests: (x) => [
      [{ de: 'Stufe', en: 'Level', fr: 'Niveau' }, x.level],
      [{ de: 'Ab Stufe', en: 'Minimum level', fr: 'Niveau minimum' }, x.min_level],
      [{ de: 'Kategorie', en: 'Category', fr: 'Catégorie' }, x.category && nm(x.category)],
      [{ de: 'Episode', en: 'Episode', fr: 'Épisode' }, x.episode && nm(x.episode)],
      [{ de: 'Fraktion', en: 'Faction', fr: 'Faction' }, fac(x)],
      [{ de: 'EP', en: 'XP', fr: 'XP' }, x.reward_xp && num(x.reward_xp)],
      [{ de: 'Belohnung', en: 'Reward', fr: 'Récompense' }, x.reward_cash && { money: x.reward_cash }],
      [{ de: 'Teilbar', en: 'Shareable', fr: 'Partageable' }, x.shareable ? '✓' : null],
      [t('gameId'), x.game_id],
    ],
    spells: (x) => [
      [{ de: 'Klasse', en: 'Class', fr: 'Classe' }, L(CLASS_ID[x.classid])],
      [{ de: 'Rang', en: 'Tier', fr: 'Palier' }, x.tier],
      [{ de: 'Wirken', en: 'Cast', fr: 'Incantation' }, x.castinfo],
      [{ de: 'Reichweite', en: 'Range', fr: 'Portée' }, x.rangemax && `${x.rangemin ?? 0} – ${x.rangemax} m`],
      [{ de: 'Abklingzeit', en: 'Cooldown', fr: 'Recharge' }, x.cooldown],
      [{ de: 'Kosten', en: 'Cost', fr: 'Coût' }, x.castcost],
      [{ de: 'Ziel', en: 'Target', fr: 'Cible' }, x.target],
      [{ de: 'Bewegung', en: 'Mobility', fr: 'Mobilité' }, x.mobility],
      [{ de: 'Schule', en: 'School', fr: 'École' }, L(SCHOOL[x.school])],
      [t('gameId'), x.game_id],
    ],
    schematics: (x) => [
      [{ de: 'Beruf', en: 'Tradeskill', fr: 'Métier' }, x.skill && nm(x.skill)],
      [{ de: 'Stufe', en: 'Tier', fr: 'Palier' }, x.tier],
      [{ de: 'Ergebnis', en: 'Creates', fr: 'Crée' }, x.item && { ref: x.item }],
      [{ de: 'Anzahl', en: 'Count', fr: 'Nombre' }, x.create_count],
      [{ de: 'Basisbauplan', en: 'Base schematic', fr: 'Schéma de base' }, x.parent && { ref: x.parent }],
      [{ de: 'EP Herstellen', en: 'Craft XP', fr: 'XP d’artisanat' }, x.xp_craft],
    ],
    decor: (x) => [
      [{ de: 'Art', en: 'Type', fr: 'Type' }, x.dtype && nm(x.dtype)],
      [{ de: 'Preis', en: 'Price', fr: 'Prix' }, x.cost && { money: x.cost, cu: x.currency_id }],
      [{ de: 'Gegenstand', en: 'Item', fr: 'Objet' }, x.item && { ref: x.item }],
    ],
    skies: (x) => [[{ de: 'Preis', en: 'Price', fr: 'Prix' }, x.cost && { money: x.cost, cu: x.currency_id }]],
  };
  const fac = (x) => (x.is_exile && x.is_dominion ? L(FACTION.B) : x.is_exile ? L(FACTION.E) : x.is_dominion ? L(FACTION.D) : null);
  const genericFacts = (x) => [
    [{ de: 'Gebiet', en: 'Zone', fr: 'Zone' }, x.zone && (x.zone.t ? { ref: x.zone } : x.zone)],
    [{ de: 'Pfad', en: 'Path', fr: 'Voie' }, x.path && nm(x.path)],
    [{ de: 'Gruppe', en: 'Group', fr: 'Groupe' }, x.group ? nm(x.group) : typeof x.group === 'string' ? x.group : null],
    [{ de: 'Quest', en: 'Quest', fr: 'Quête' }, x.quest && { ref: x.quest }],
    [{ de: 'Zauber', en: 'Spell', fr: 'Sort' }, x.spell && { ref: x.spell }],
    [{ de: 'Punkte', en: 'Points', fr: 'Points' }, x.points ?? x.xp],
    [{ de: 'Ziele', en: 'Goals', fr: 'Objectifs' }, x.goals],
    [{ de: 'Fraktion', en: 'Faction', fr: 'Faction' }, fac(x)],
    [{ de: 'Übergeordnet', en: 'Parent', fr: 'Parent' }, x.parent && (x.parent.t ? { ref: x.parent } : x.parent)],
    [{ de: 'Benötigt', en: 'Required', fr: 'Requis' }, x.num_required > 1 ? x.num_required : null],
    [{ de: 'Band', en: 'Volume', fr: 'Volume' }, x.volume_name],
    [t('gameId'), x.game_id],
  ];

  const facts = $derived(d ? (FACTS[type] || genericFacts)(d).filter(([, v]) => v !== null && v !== undefined && v !== '' && v !== 0 && v !== false) : []);

  // Texts: [english key, german key, label]
  const TEXTS = [['flavor', 'fd', null], ['description', 'dd', null], ['summary', 'sd', null], ['summary_text', 'sd', null],
    ['done_text', null, { de: 'Abschluss', en: 'Completion', fr: 'Accomplissement' }], ['unlock_text', null, { de: 'Freischaltung', en: 'Unlock', fr: 'Déblocage' }],
    ['format', 'fmd', { de: 'Anzeige', en: 'Shown as', fr: 'Affiché comme' }], ['description_done', null, { de: 'Erledigt', en: 'Done', fr: 'Terminé' }]];
  const FRK = { fd: 'ff', dd: 'df', sd: 'sf', fmd: 'fmf' };
  const strip = (v) => String(v).replace(/<[^>]+>/g, '').replace(/\\n/g, '\n').trim();
  const texts = $derived(d ? TEXTS.map(([e, g, label]) => [label, strip((app.lang === 'de' && g && d[g]) || (app.lang === 'fr' && g && d[FRK[g]]) || d[e] || '')]).filter(([, v]) => v) : []);
  const listOf = (k) => (k === 'costs' ? d.costs.map((c) => (c.item ? { ...c.item, a: c.a } : { money: c.a })) : d[k]);

  // Relation sections in display order
  const SECTIONS = [
    ['drops', { de: 'Erbeutet von', en: 'Dropped by', fr: 'Laissé par' }], ['vendors', { de: 'Verkauft von', en: 'Sold by', fr: 'Vendu par' }],
    ['quests', { de: 'Questbelohnung', en: 'Quest reward', fr: 'Récompense de quête' }], ['craftedBy', { de: 'Hergestellt durch', en: 'Crafted by', fr: 'Fabriqué par' }],
    ['containedIn', { de: 'Enthalten in', en: 'Contained in', fr: 'Contenu dans' }], ['contains', { de: 'Enthält', en: 'Contains', fr: 'Contient' }],
    ['challenges', { de: 'Herausforderungen', en: 'Challenges', fr: 'Défis' }], ['factionRewards', { de: 'Rufbelohnung', en: 'Reputation reward', fr: 'Récompense de réputation' }],
    ['episodes', { de: 'Pfad-Episoden', en: 'Path episodes', fr: 'Épisodes de voie' }], ['salvage', { de: 'Wiederverwertung ergibt', en: 'Salvages into', fr: 'Se récupère en' }],
    ['salvagedFrom', { de: 'Wiederverwertet aus', en: 'Salvaged from', fr: 'Récupéré de' }], ['usedIn', { de: 'Material für', en: 'Used in', fr: 'Utilisé dans' }],
    ['effects', { de: 'Effekte', en: 'Effects', fr: 'Effets' }],
    ['sells', { de: 'Verkauft', en: 'Sells', fr: 'Vend' }], ['spells', { de: 'Fähigkeiten', en: 'Abilities', fr: 'Capacités' }],
    ['starts', { de: 'Startet Quests', en: 'Starts quests', fr: 'Commence des quêtes' }], ['finishes', { de: 'Beendet Quests', en: 'Ends quests', fr: 'Termine des quêtes' }],
    ['questTarget', { de: 'Questziel in', en: 'Quest target in', fr: 'Cible de quête dans' }], ['events', { de: 'Events', en: 'Events', fr: 'Événements' }],
    ['missions', { de: 'Pfad-Missionen', en: 'Path missions', fr: 'Missions de voie' }],
    ['objectives', { de: 'Ziele', en: 'Objectives', fr: 'Objectifs' }], ['rewardItems', { de: 'Belohnungen', en: 'Rewards', fr: 'Récompenses' }],
    ['rewardCurrencies', { de: 'Währungen', en: 'Currencies', fr: 'Monnaies' }], ['rewardRep', { de: 'Ruf', en: 'Reputation', fr: 'Réputation' }],
    ['givers', { de: 'Questgeber', en: 'Quest giver', fr: 'Donneur de quête' }], ['finishers', { de: 'Abgabe bei', en: 'Turn in to', fr: 'À rendre à' }],
    ['targets', { de: 'Ziele', en: 'Targets', fr: 'Cibles' }], ['zones', { de: 'Gebiete', en: 'Zones', fr: 'Zones' }],
    ['rewards', { de: 'Belohnungen', en: 'Rewards', fr: 'Récompenses' }], ['creatures', { de: 'Kreaturen', en: 'Creatures', fr: 'Créatures' }],
    ['materials', { de: 'Materialien', en: 'Materials', fr: 'Matériaux' }], ['items', { de: 'Gegenstände', en: 'Items', fr: 'Objets' }],
    ['titles', { de: 'Titel', en: 'Titles', fr: 'Titres' }], ['achievements', { de: 'Erfolge', en: 'Achievements', fr: 'Hauts faits' }],
    ['buys', { de: 'Damit kaufbar', en: 'Buys', fr: 'Achète' }], ['costs', { de: 'Kosten', en: 'Costs', fr: 'Coûts' }],
  ];
  const OVERRIDE = { creatures: { drops: { de: 'Beute', en: 'Loot', fr: 'Butin' } } };
  const sections = $derived(d ? SECTIONS.map(([k, l]) => [k, OVERRIDE[type]?.[k] || l]).filter(([k]) => Array.isArray(d[k]) && d[k].length && !(type === 'creatures' && k === 'zones')) : []);

  const RAW_SKIP = new Set(['client_only', 'n', 'nd', 'nf', 'i', 'id', 'jid', 'fd', 'dd', 'sd', 'fmd', 'ff', 'df', 'sf', 'fmf', 'coords', 'shots', 'map', 'mapPts']);
  const raw = $derived(d ? Object.entries(d).filter(([k, v]) => !RAW_SKIP.has(k) && !k.endsWith('N') && (typeof v !== 'object' || v === null)) : []);
  const contractRewards = $derived(extra && d ? extra.filter((r) => r.ctype === d.contract_type) : []);
  const otherName = $derived(altName(d));
  const asideShow = $derived(d && ((d.attrs?.length && type !== 'items') || d.coords?.length));
  const hasModel = ['mounts', 'pets', 'decor', 'items'].includes(type);
  // remarks on names the game itself left inconsistent (shown under the facts)
  const TYPE_NOTES = {
    'Token - Weapon - Paddles': {
      de: 'Originalname aus dem Spielclient. Die Medic-Waffen hießen früher „Defibrillatoren“ (Paddles) und wurden später in „Resonatoren“ umbenannt; bei dieser Marke haben die Entwickler die Umbenennung vergessen.',
      en: 'Original name from the game client. Medic weapons were once called “Paddles” and later renamed “Resonators”; the developers missed the rename for this token.',
      fr: 'Nom d’origine du client. Les armes de toubib s’appelaient autrefois « Défibrillateurs » avant d’être renommées « Résonateurs » ; les développeurs ont oublié de renommer ce jeton.',
    },
  };
  const CLIENT_NOTE = {
    de: 'Nur aus den Spieldaten bekannt: Dieser Eintrag stammt direkt aus dem Spielclient und wurde nie von Spielern erfasst. Fundorte, Beute, Questgeber und Koordinaten fehlen deshalb; manches davon war vielleicht nie im Spiel.',
    en: 'Known only from the game files: this entry comes straight from the game client and was never recorded by players, so locations, loot, quest givers and coordinates are missing. Some of it may never have been in the live game.',
    fr: 'Connu uniquement par les fichiers du jeu : cette entrée provient directement du client et n’a jamais été relevée par des joueurs. Lieux, butin, donneurs de quête et coordonnées manquent donc ; certaines n’ont peut-être jamais été en jeu.',
  };
  const typeNote = $derived(d?.client_only ? CLIENT_NOTE : type === 'items' && d && lookups ? TYPE_NOTES[lookups.item_types?.[d.item_type_id]?.n] : null);
  let cmpOpen = $state(false);
  const hasLeft = $derived(type === 'items' || hasModel || !!lead);
  const leadEntry = $derived(texts.find(([l]) => !l));
  const lead = $derived(leadEntry?.[1]);
  const flv = $derived(d ? strip((app.lang === 'de' && d.fd) || (app.lang === 'fr' && d.ff) || d.flavor || '') : '');
  // items show their flavour text inside the tooltip; everything else keeps its own card
  const rest = $derived(type === 'items' ? texts.filter(([, v]) => v !== flv) : texts.filter((x) => x !== leadEntry));
  // the hero shows a few headline facts; plain numbers and short values only
  const CHIP_SKIP = new Set(['Spiel-ID', 'Game ID']);
  const chips = $derived(facts.filter(([l, v]) => !CHIP_SKIP.has(L(l)) && !(v && typeof v === 'object' && v.cls)).slice(0, 4));
  const attrMax = $derived(d?.attrs?.length ? Math.max(...d.attrs.map((a) => a.v)) : 1);
</script>

{#snippet val(v)}
  {#if v && typeof v === 'object' && v.ref}<Ref r={v.ref} />
  {:else if v && typeof v === 'object' && v.money != null}<Money v={v.money} cu={v.cu} />
  {:else if v && typeof v === 'object' && v.cls}<span class={v.cls}>{v.text}</span>
  {:else}{typeof v === 'number' ? num(v) : v}{/if}
{/snippet}

{#if d === undefined}
  <div class="page"><div class="loading">{t('loading')}</div></div>
{:else if d === null}
  <div class="page"><p>{t('notFound')}</p></div>
{:else}
  <section class="hero" class:withmodel={facts.length && hasLeft} style="--qc: {d.quality ? `var(--q${d.quality})` : 'var(--text)'}">
    <nav class="crumbs"><a href="#/">Datacube</a><span>/</span><a href="#/{type}">{L(T)}</a></nav>
    <div class="hero-top">
        <div class="band">
        {#if d.i || (T.icon && !d.shots?.length)}<Icon name={d.i} size={64} q={d.quality} />{/if}
        <div class="title">
          <h1>{nm(d) || '—'}</h1>
          <p class="sub">
            <span>{L(T.one)}</span>
            {#if d.quality && QUALITY[d.quality]}<span class={'q' + d.quality}>{L(QUALITY[d.quality])}</span>{/if}
            {#if otherName}<span class="alt">{otherName}</span>{/if}
          </p>
          {#if type === 'items'}
            <p class="act"><SaveStar item={d} label />
              <button class="cmp" onclick={() => (cmpOpen = true)}>{tx('Vergleichen', 'Compare', 'Comparer')}{#if app.saved.filter((x) => String(x.id) !== String(d.id)).length} ({app.saved.filter((x) => String(x.id) !== String(d.id)).length}){/if}</button>
              <GiveCommand id={d.id} /></p>
            {#if cmpOpen}<CompareModal {id} onclose={() => (cmpOpen = false)} />{/if}
          {/if}
        </div>
      </div>
    </div>
    <div class="hero-in">
      {#if hasLeft}<div class="hl">
        {#if type === 'items'}<ItemTooltip {d} {lookups} />
        {:else if lead}<p class="lead">{lead}</p>{/if}
        {#if false}
          <div class="chips">
            {#each chips as [label, v]}<div class="kv"><span>{L(label)}</span><b>{@render val(v)}</b></div>{/each}
          </div>
        {/if}
        {#if hasModel}{#await import('./ModelView.svelte') then M}<M.default kind={type} {id} bare />{/await}{/if}
      </div>{/if}
      {#if facts.length || typeNote}
        <div class="hr">
          {#if facts.length || typeNote}
            <section class="card facts" class:wide={!hasLeft}>
              <h2>{t('facts')}</h2>
              <dl>
                {#each facts as [label, v]}<div class="fr"><dt>{L(label)}</dt><dd>{@render val(v)}</dd></div>{/each}
              </dl>
              {#if typeNote}<p class="note">{L(typeNote)}</p>{/if}
            </section>
          {/if}
        </div>
      {/if}
    </div>
  </section>

  <div class="page">
    {#if d.shots?.length}
      <div class="shots">{#each d.shots as s}<Icon name={s} size={180} />{/each}</div>
    {/if}

    <div class="layout" class:single={!asideShow}>
      {#if asideShow}<aside>
        {#if d.attrs?.length && type !== 'items'}
          <section class="card">
            <h2>{tx('Werte', 'Stats', 'Caractéristiques')}</h2>
            <div class="stats">
              {#each d.attrs as a}
                <span class="sn">{nm(lookups.attributes?.[a.a]) || '#' + a.a}</span>
                <span class="sb"><i style="width:{Math.max(4, (100 * a.v) / attrMax)}%"></i></span>
                <span class="sv">+{num(a.v)}</span>
              {/each}
            </div>
          </section>
        {/if}
        {#if d.coords?.length}
          <section class="card"><h2>{t('locations')}</h2><Coords points={d.coords} map={d.map} /></section>
        {/if}
      </aside>{/if}

      <div class="content">
        {#each rest as [label, v]}
          <section class="card text">
            {#if label}<h2>{L(label)}</h2>{/if}
            <p>{v}</p>
          </section>
        {/each}
        {#if type === 'spells' && d.fx}<SpellDamage fx={d.fx} casters={d.creatures || []} />{/if}
        {#if type === 'creatures'}{#key id}<BezgelorFight {d} />{/key}<CreatureDamage {d} />{#key id}<CreatureVoices {id} />{/key}{/if}
        {#each sections as [k, label]}
          <section class="card">
            <h2>{L(label)} <span class="n">{num(d[k + 'N'] || d[k].length)}</span></h2>
            <RefTable items={listOf(k)} kind={k} {lookups} />
            {#if d[k + 'N'] > d[k].length}<p class="muted more">{t('showing')} {d[k].length} {t('of')} {num(d[k + 'N'])}</p>{/if}
          </section>
        {/each}
        {#if contractRewards.length}
          <section class="card">
            <h2>{tx('Vertragsbelohnungen', 'Contract rewards', 'Récompenses de contrat')}</h2>
            <RefTable items={contractRewards.filter((r) => r.item).map((r) => ({ ...r.item, tier: r.tier, a: r.a }))} kind="rewards" {lookups} />
          </section>
        {/if}
        {#if raw.length}
          <details class="card raw">
            <summary>{t('raw')}</summary>
            <dl>{#each raw as [k, v]}<dt>{k}</dt><dd>{String(v)}</dd>{/each}</dl>
          </details>
        {/if}
      </div>
    </div>
  </div>
{/if}

<style>
  .hero { border-bottom: 1px solid var(--line); }
  .hero-in { max-width: var(--maxw); margin: 0 auto; padding: 0 1.25rem 1.6rem; display: grid; gap: 2rem; align-items: start; }
  .withmodel .hero-in { grid-template-columns: minmax(0, 1fr) minmax(300px, 380px); }
  .hl { display: flex; flex-wrap: wrap; gap: 1rem 1.5rem; align-items: flex-start; min-width: 0; }
  .hl > :global(*) { min-width: 0; }
  .hl > .lead { flex-basis: 100%; }
  .hl > :global(.mv) { flex: 1 1 360px; }
  .hr { display: grid; gap: 1rem; align-content: start; min-width: 0; }
  .hero-top { max-width: var(--maxw); margin: 0 auto; padding: 0 1.25rem 1.2rem; }
  .crumbs { max-width: var(--maxw); margin: 0 auto; display: flex; gap: .45rem; padding: .9rem 1.25rem .6rem; font-size: .82rem; color: var(--muted); }
  .crumbs a { color: var(--text-2); }
  .band { display: flex; align-items: center; gap: 1rem; }
  .title { min-width: 0; }
  h1 { margin: 0; font-size: clamp(1.7rem, 3.4vw, 2.6rem); line-height: 1.05; color: var(--qc); overflow-wrap: anywhere; }
  .sub { display: flex; flex-wrap: wrap; gap: .3rem .5rem; margin: .3rem 0 0; font-size: .88rem; color: var(--text-2); }
  .sub > span + span::before { content: '·'; margin-right: .5rem; color: var(--muted); }
  .sub .alt { color: var(--muted); }
  .lead { margin: 0; color: var(--text-2); font-style: italic; line-height: 1.6; white-space: pre-line; max-width: 62ch; }
  .chips { display: none; }
  .shots { display: flex; gap: .8rem; overflow-x: auto; margin: 1.4rem 0 0; }
  .layout { display: grid; grid-template-columns: minmax(260px, 330px) 1fr; gap: 2.4rem; align-items: start; margin-top: 1.6rem; }
  .layout.single { grid-template-columns: 1fr; }
  aside, .content { display: grid; gap: 1.8rem; min-width: 0; }
  h2 { font-size: 1.2rem; color: var(--text); margin: 0 0 .45rem; padding-bottom: .3rem; border-bottom: 1px solid var(--line); }
  h2 .n { font-family: system-ui, sans-serif; color: var(--muted); margin-left: .35rem; font-size: .8rem; font-weight: 400; }
  dl { display: grid; margin: 0; font-size: .88rem; column-gap: 2.4rem; }
  .wide dl { grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }
  .fr { display: flex; justify-content: space-between; gap: 1rem; padding: .3rem 0; border-bottom: 1px solid var(--line-soft); }
  dt { color: var(--muted); }
  dd { margin: 0; text-align: right; overflow-wrap: anywhere; min-width: 0; }
  .stats { display: grid; grid-template-columns: auto 1fr auto; gap: .4rem .8rem; align-items: center; font-size: .88rem; }
  .sn { color: var(--text-2); }
  .sb { height: 6px; background: var(--surface-3); position: relative; }
  .sb i { position: absolute; inset: 0 auto 0 0; background: var(--text-2); }
  .sv { font-variant-numeric: tabular-nums; text-align: right; font-weight: 600; }
  .text p { white-space: pre-line; margin: 0; line-height: 1.6; color: var(--text-2); max-width: 75ch; }
  .raw summary { cursor: pointer; color: var(--muted); font-size: .85rem; }
  .raw dl { margin-top: .8rem; font-size: .8rem; font-family: var(--mono); grid-template-columns: auto 1fr; gap: .2rem 1rem; }
  .raw dd { text-align: left; }
  .more { font-size: .82rem; margin: .6rem 0 0; }
  .cmp { background: none; border: 1px solid var(--line); color: var(--text-2); font: inherit; font-size: .88rem; padding: .3rem .65rem; border-radius: var(--r); cursor: pointer; }
  .cmp:hover { color: var(--text); border-color: var(--text-2); }
  .act { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem; margin: .6rem 0 0; font-size: .88rem; }
  .note { margin: .7rem 0 0; font-size: .82rem; color: var(--muted); line-height: 1.5; border-left: 2px solid var(--brand); padding-left: .6rem; }
  .loading { padding: 4rem 0; color: var(--muted); }
  @media (max-width: 900px) { .layout, .withmodel .hero-in { grid-template-columns: 1fr; } }
</style>
