<script>
  import { D } from '../lib/base.js';
  // Character equipper (#/gear): pick race, class and level, put gear and runes into the slots of the game's
  // character window and read the sheet. Up to 10 builds are kept in this browser; a build can be shared as a link.
  import { app, nm } from '../lib/state.svelte.js';
  import { tx, num } from '../lib/i18n.js';
  import { QUALITY, SOURCES } from '../lib/types.js';
  import { list as dbList, detail, meta as dbMeta } from '../lib/data.js';
  import ItemTooltip from './ItemTooltip.svelte';
  import Icon from './Icon.svelte';
  import { gearMeta, slotItems, runeItems, wearable, runeFits, runeSlots, totals, sheet, propsOf,
    loadBuilds, saveBuilds, MAX_BUILDS, encodeBuild, decodeBuild } from '../lib/gear.js';

  const LEFT = ['weapon', 'shield', 'head', 'shoulder', 'attachment', 'system', 'implant'];
  const RIGHT = ['chest', 'hands', 'legs', 'feet', 'gadget', 'tool', 'augment'];
  const BIG = new Set(['weapon', 'shield', 'head', 'shoulder', 'chest', 'hands', 'legs', 'feet']);
  const L3 = (l) => tx(l[0], l[1], l[2]);

  let meta = $state(null);
  let err = $state(null);
  let pool = $state({});          // slot -> items (loaded on demand)
  let runes = $state(null);
  let store = $state(loadBuilds());
  let b = $state(blank());        // the build being edited
  // 3D preview: the equipped armor pieces
  const armorShown = $derived(['head', 'shoulder', 'chest', 'hands', 'legs', 'feet'].map((k) => b.items[k]).filter(Boolean));
  let picker = $state(null);      // { slot } or { slot, rune: index }
  let q = $state('');
  let onlyWearable = $state(true);
  let minQ = $state(0);
  // picker filters like the database lists: item level, required level, quality, source
  let fil = $state({ il0: '', il1: '', rl0: '', rl1: '', q: '', src: '', dz: '' });
  let srcMap = $state(null);
  // tooltip preview in the picker: the game tooltip of the hovered item (item detail data, loaded on hover)
  let ptip = $state(null);          // {d, x, y}
  let lookups = $state(null);
  let tipTok = 0;
  async function tipOn(e, x) {
    const my = ++tipTok;
    const r = e.currentTarget.getBoundingClientRect();
    const pos = { x: r.right + 392 > innerWidth ? Math.max(8, r.left - 382) : r.right + 12, y: r.top };
    try {
      const [d, m] = await Promise.all([detail('items', x.id), lookups ? null : dbMeta()]);
      if (m) lookups = m.lookups;
      if (my === tipTok && d) ptip = { d, ...pos };
    } catch { /* no detail data */ }
  }
  function tipOff() { tipTok++; ptip = null; }       // item id -> source letters (items/list.json, loaded on first use)
  $effect(() => {
    if ((fil.src || picker) && !srcMap) dbList('items').then((rows) => (srcMap = new Map(rows.map((r) => [r.id, r.src || ''])))).catch(() => (srcMap = new Map()));
  });
  // fixed drop (boss / named creature): "Creature (Zone)", all languages for the search
  const dropText = (x) => (x.dr || []).map((c) => `${c.n || ''} ${c.nd || ''} ${c.nf || ''} ${c.z?.n || ''} ${c.z?.nd || ''} ${c.z?.nf || ''}`).join(' ');
  const dropLine = (x) => x.dr.map((c) => nm(c) + (nm(c.z) ? ' (' + nm(c.z) + ')' : '')).join(', ');
  // dungeons/zones with fixed drops in the open slot's list, for the drop filter
  const dropZones = $derived.by(() => {
    const m = new Map();
    for (const x of (picker && picker.rune == null ? pool[picker.slot] : null) || []) for (const c of x.dr || []) if (c.z?.n && !m.has(c.z.n)) m.set(c.z.n, c.z);
    return [...m.values()].sort((a, b) => nm(a).localeCompare(nm(b), app.lang));
  });
  // source column: the item's source kinds (items list src letters)
  const srcText = (x) => [...(srcMap?.get(x.id) || '')].map((k) => SOURCES[k]?.[app.lang] || SOURCES[k]?.en).filter(Boolean).join(', ');
  const num0 = (v) => (v === '' || v == null ? null : Number(v));
  function passFil(x) {
    const il0 = num0(fil.il0), il1 = num0(fil.il1), rl0 = num0(fil.rl0), rl1 = num0(fil.rl1);
    if (il0 != null && (x.pl || 0) < il0) return false;
    if (il1 != null && (x.pl || 0) > il1) return false;
    if (rl0 != null && (x.rl || 0) < rl0) return false;
    if (rl1 != null && (x.rl || 0) > rl1) return false;
    if (fil.q !== '' && x.q !== Number(fil.q)) return false;
    if (fil.dz === '*' && !x.dr) return false;
    if (fil.dz && fil.dz !== '*' && !x.dr?.some((c) => c.z?.n === fil.dz)) return false;
    if (fil.src && srcMap && !(srcMap.get(x.id) || '').includes(fil.src)) return false;
    return true;
  }
  let shown = $state(60);
  let hover = $state(null);
  let note = $state('');
  let open = $state({});          // collapsed stat groups

  function blank(name) {
    return { name: name || tx('Neues Set', 'New set', 'Nouvel ensemble'), cls: 1, race: 1, fac: 167, sex: 0, lvl: 50, items: {}, runes: {} };
  }

  // 3D preview: body of race + gender with the default look, class starter outfit (CharacterCreationArmorSet)
  const preview = import('./Preview3D.svelte');
  let looks = $state(null);
  fetch(`${D}data/customizer.json`).then((r) => r.json()).then((d) => (looks = d)).catch(() => {});
  const labels = $derived.by(() => {
    const o = looks?.options[`${b.race}-${b.sex || 0}`] || {};
    const out = {};
    for (const [l, vals] of Object.entries(o)) {
      const lab = looks.labels[l];
      if (!lab || +l === 26 || +l === 27 || (lab.faction && lab.faction !== b.fac)) continue;
      out[l] = vals[0];
    }
    return out;
  });
  const sexes = $derived(looks ? [0, 1].filter((g) => looks.options[`${b.race}-${g}`]) : [0, 1]);

  gearMeta().then(async (m) => {
    meta = m;
    const shared = app.route.query.get('b');
    const fromLink = shared && decodeBuild(shared);
    if (fromLink) b = { ...blank(), ...fromLink };
    else if (store.cur >= 0 && store.builds[store.cur]) b = structuredClone($state.snapshot(store.builds[store.cur]));
    await ensure(b);
  }).catch((e) => (err = e.message));

  // load the item lists a build uses
  async function ensure(build) {
    const need = Object.keys(build.items || {}).filter((k) => build.items[k] && !pool[k]);
    const lists = await Promise.all(need.map((k) => slotItems(k)));
    need.forEach((k, i) => (pool[k] = lists[i]));
    if (!runes && Object.values(build.runes || {}).some((r) => r?.some(Boolean))) runes = await runeItems();
  }
  async function loadSlot(k) {
    if (!pool[k]) pool[k] = await slotItems(k);
    return pool[k];
  }

  const byId = (k, id) => pool[k]?.find((x) => x.id === id) || null;
  const runeById = (id) => runes?.find((x) => x.id === id) || null;
  const cls = $derived(meta?.classes.find((c) => c.id === b.cls));
  const race = $derived(meta?.races.find((r) => r.id === b.race));
  const items = $derived(Object.fromEntries(Object.entries(b.items).map(([k, id]) => [k, byId(k, id)]).filter(([, v]) => v)));
  // Warrior (two-handed sword), Engineer (heavy gun) and Esper (psyblade) carry the weapon on the back;
  // Medic resonators and Spellslinger pistols are modelled the other way round in the hand (turned 180°)
  const weaponShown = $derived(items.weapon ? { id: b.items.weapon, l: !!items.weapon.wl, back: [1, 2, 3].includes(b.cls), flip: b.cls === 4 || b.cls === 7 } : null);
  const runeMap = $derived(Object.fromEntries(Object.entries(b.runes).map(([k, ids]) => [k, (ids || []).map((id) => (id ? runeById(id) : null))])));
  const tot = $derived(meta ? totals(meta, b, items, runeMap) : null);
  const sh = $derived(meta && tot ? sheet(meta, tot.props, b.lvl) : null);
  const ids = $derived([...Object.values(items).map((x) => x.id), ...Object.values(runeMap).flat().filter(Boolean).map((r) => r.id)]);

  // valid race / class / faction combinations (CharacterCreation). Faction follows from the race:
  // Humans are Exiles, Dominion humans are Cassians, so the race list holds one entry per race + faction.
  const peoples = $derived(meta ? meta.races.flatMap((r) => Object.keys(r.fac || {}).map((f) => ({ r, fac: Number(f) }))) : []);
  const pkey = (rid, fac) => `${rid}:${fac}`;
  const peopleName = (p) => (p.r.id === 1 && p.fac === 166 ? tx('Cassianer', 'Cassian', 'Cassien') : nm(p.r));
  const classesFor = (r, fac) => meta?.classes.filter((c) => (r?.fac?.[fac] || []).includes(c.id)) || [];
  function setPeople(key) {
    const [rid, fac] = key.split(':').map(Number);
    b.race = rid; b.fac = fac;
    const r = meta.races.find((x) => x.id === rid);
    if (!classesFor(r, fac).some((c) => c.id === b.cls)) b.cls = classesFor(r, fac)[0]?.id;
  }
  const setClass = (id) => (b.cls = id);

  // ---- picking ----
  async function pick(slot) {
    q = ''; shown = 60; picker = { slot };
    await loadSlot(slot);
  }
  async function pickRune(slot, i) {
    q = ''; shown = 60; picker = { slot, rune: i };
    if (!runes) runes = await runeItems();
  }
  const list = $derived.by(() => {
    if (!picker || !meta) return [];
    const words = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const match = (x) => !words.length || words.every((w) => `${x.n} ${x.nd || ''} ${x.nf || ''} ${dropText(x)}`.toLowerCase().includes(w));
    if (picker.rune != null) {
      const el = runeSlots(items[picker.slot])[picker.rune];
      return (runes || []).filter((r) => runeFits(r, el) && r.q >= minQ && passFil(r) && match(r) && (!onlyWearable || (wearable(r, b, null) && (r.pl || 0) <= (items[picker.slot]?.pl || 0))));
    }
    return (pool[picker.slot] || []).filter((x) => x.q >= minQ && passFil(x) && match(x) && (!onlyWearable || wearable(x, b, cls)));
  });
  function choose(x) {
    if (picker.rune != null) {
      const arr = [...(b.runes[picker.slot] || [])];
      arr[picker.rune] = x ? x.id : 0;
      b.runes[picker.slot] = arr;
    } else {
      if (x) b.items[picker.slot] = x.id; else delete b.items[picker.slot];
      // keep the runes that still fit the new item's slots
      const slots = runeSlots(x);
      b.runes[picker.slot] = (b.runes[picker.slot] || []).slice(0, slots.length).map((id, i) => (id && runeFits(runeById(id), slots[i]) ? id : 0));
    }
    picker = null;
  }
  function unequip(slot) {
    delete b.items[slot];
    delete b.runes[slot];
  }

  // ---- builds ----
  function persist(msg) {
    if (!saveBuilds($state.snapshot(store))) msg = tx('Speichern im Browser nicht möglich.', 'Could not save in this browser.', 'Impossible d’enregistrer dans ce navigateur.');
    flash(msg);
  }
  function save() {
    const snap = structuredClone($state.snapshot(b));
    if (store.cur >= 0 && store.builds[store.cur]) store.builds[store.cur] = snap;
    else if (store.builds.length < MAX_BUILDS) { store.builds.push(snap); store.cur = store.builds.length - 1; }
    else return flash(tx(`Höchstens ${MAX_BUILDS} Sets. Lösche zuerst eines.`, `At most ${MAX_BUILDS} sets. Delete one first.`, `${MAX_BUILDS} ensembles au plus.`));
    persist(tx('Gespeichert.', 'Saved.', 'Enregistré.'));
  }
  function saveAsNew() {
    if (store.builds.length >= MAX_BUILDS) return flash(tx(`Höchstens ${MAX_BUILDS} Sets. Lösche zuerst eines.`, `At most ${MAX_BUILDS} sets. Delete one first.`, `${MAX_BUILDS} ensembles au plus.`));
    store.cur = -1;
    save();
  }
  async function select(i) {
    store.cur = i;
    b = structuredClone($state.snapshot(store.builds[i]));
    await ensure(b);
    persist('');
  }
  function newBuild() {
    store.cur = -1;
    const keep = { cls: b.cls, race: b.race, fac: b.fac, lvl: b.lvl };
    b = { ...blank(), ...keep };
  }
  function remove() {
    if (store.cur < 0) return;
    store.builds.splice(store.cur, 1);
    store.cur = -1;
    persist(tx('Gelöscht.', 'Deleted.', 'Supprimé.'));
  }
  let timer;
  function flash(m) { note = m; clearTimeout(timer); if (m) timer = setTimeout(() => (note = ''), 2500); }
  async function copy(text, msg) {
    try { await navigator.clipboard.writeText(text); flash(msg); } catch { flash(text); }
  }
  const shareLink = () => `${location.origin}${location.pathname}#/gear?b=${encodeBuild($state.snapshot(b))}`;
  const commands = () => ids.map((id) => `/c item add ${id}`).join('\n');

  // ---- display ----
  const fmt = (v, d = 2) => Number(v || 0).toLocaleString({ de: 'de-DE', fr: 'fr-FR' }[app.lang] || 'en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const pname = (p) => nm(meta?.props[p]) || '#' + p;
  const statLines = (it) => Object.entries(propsOf(it.p)).sort((a, z) => (meta.props[a[0]]?.o ?? 99) - (meta.props[z[0]]?.o ?? 99));
  const isPct = (p) => [175, 176].includes(Number(p)) || (meta.props[p]?.e || '').startsWith('Base');
  const statText = (p, v) => (isPct(p) && Math.abs(v) < 5 ? fmt(v * 100) + ' %' : num(Math.round(v))) + ' ' + pname(p);
  const short = (it) => statLines(it).filter(([p]) => ![7, 42, 41].includes(Number(p))).slice(0, 3).map(([p, v]) => statText(p, v)).join(' · ');
  const slotName = (k) => nm(meta?.slots.find((s) => s.k === k));
  const elName = (e) => (e ? nm(meta.elements[e]) : tx('Beliebig', 'Any', 'Libre'));
  const bonusText = (bn) => bn.spell ? nm(bn.spell) : `${bn.off ? '+' + fmt(bn.off * (Math.abs(bn.off) < 5 ? 100 : 1)) + (Math.abs(bn.off) < 5 ? ' %' : '') : '×' + fmt(bn.sc)} ${pname(bn.p)}`;
</script>

<div class="page gear">
  <h1 class="h">{tx('Charakter-Ausrüster', 'Character equipper', 'Équipement de personnage')}</h1>
  <p class="muted lead">{tx('Werte wie auf Bezgelor berechnet (Server-Formeln). Sets bleiben nur in diesem Browser.', 'Stats computed as on Bezgelor (server formulas). Sets are kept in this browser only.', 'Valeurs calculées comme sur Bezgelor. Les ensembles restent dans ce navigateur.')}</p>

  {#if err}<p class="muted">{tx('Ausrüstungsdaten fehlen', 'Gear data missing', 'Données manquantes')}: {err}</p>{/if}

  {#if meta}
    <div class="builds">
      {#each store.builds as s, i}
        <button class="tab" class:on={store.cur === i} onclick={() => select(i)} title={s.name}>{i + 1}. {s.name}</button>
      {/each}
      <button class="tab add" onclick={newBuild} title={tx('Neues Set', 'New set', 'Nouvel ensemble')}>+</button>
      <span class="cnt muted">{store.builds.length}/{MAX_BUILDS}</span>
    </div>

    <div class="win">
      <div class="whead">
        <label class="f"><span>{tx('Volk', 'Race', 'Race')}</span>
          <select value={pkey(b.race, b.fac)} onchange={(e) => setPeople(e.currentTarget.value)}>
            {#each peoples as p}<option value={pkey(p.r.id, p.fac)}>{peopleName(p)}</option>{/each}
          </select></label>
        <label class="f"><span>{tx('Geschlecht', 'Gender', 'Sexe')}</span>
          <select value={b.sex || 0} onchange={(e) => (b.sex = Number(e.currentTarget.value))}>
            {#each sexes as g}<option value={g}>{g ? tx('Weiblich', 'Female', 'Féminin') : tx('Männlich', 'Male', 'Masculin')}</option>{/each}
          </select></label>
        <label class="f"><span>{tx('Klasse', 'Class', 'Classe')}</span>
          <select value={b.cls} onchange={(e) => setClass(Number(e.currentTarget.value))}>
            {#each classesFor(race, b.fac) as c}<option value={c.id}>{nm(c)}</option>{/each}
          </select></label>
        <div class="title">
          <div class="lvl">{tx('Stufe', 'Level', 'Niveau')}: <input type="number" min="1" max="50" bind:value={b.lvl} onchange={() => (b.lvl = Math.min(50, Math.max(1, Math.round(b.lvl || 1))))} /></div>
          <input class="name" bind:value={b.name} maxlength="40" aria-label={tx('Name des Sets', 'Set name', 'Nom de l’ensemble')} />
        </div>
      </div>

      <div class="wbody">
        <div class="paper">
          {#each [LEFT, RIGHT] as col, ci}
            <div class="col" class:right={ci === 1}>
              {#each col as k}
                {@const it = items[k]}
                {@const rs = runeSlots(it)}
                <div class="slot" class:big={BIG.has(k)}>
                  <button class="ico q{it?.q || 0}" onclick={() => pick(k)} onmouseenter={() => (hover = it ? { it, k } : null)} onmouseleave={() => (hover = null)}
                    oncontextmenu={(e) => { e.preventDefault(); unequip(k); }} title={it ? nm(it) : slotName(k)}>
                    {#if it}<Icon name={it.i} size={BIG.has(k) ? 56 : 38} />{:else}<span class="empty">{slotName(k)}</span>{/if}
                  </button>
                  <div class="bar q{it?.q || 0}"></div>
                  {#if rs.length}
                    <div class="sockets">
                      {#each rs as el, i}
                        {@const r = runeMap[k]?.[i]}
                        <button class="sock e{el}" class:full={r} onclick={() => pickRune(k, i)} title={(r ? nm(r) + ' – ' : '') + elName(el)}>
                          {#if r}<Icon name={r.i} size={16} />{/if}
                        </button>
                      {/each}
                    </div>
                  {/if}
                </div>
              {/each}
            </div>
          {/each}

          <div class="mid">
            <div class="who">
              <div class="cls">{nm(cls)}</div>
              <div class="muted">{race ? peopleName({ r: race, fac: b.fac }) : ''} · {nm(meta.factions[b.fac])}</div>
            </div>
            <div class="model">
              {#await preview then mod}{@const P = mod.default}<P race={b.race} gender={b.sex || 0} {labels} items={armorShown} weapon={weaponShown} compact />{/await}
            </div>
            {#if hover}
              <div class="tip">
                <div class="tn q{hover.it.q}">{nm(hover.it)}</div>
                <div class="muted">{slotName(hover.k)} · {tx('Gegenstandsstufe', 'Item level', 'Niveau d’objet')} {hover.it.pl}{hover.it.rl ? ' · ' + tx('Stufe', 'Level', 'Niveau') + ' ' + hover.it.rl : ''}</div>
                {#each statLines(hover.it) as [p, v]}<div class="tl">{statText(p, v)}</div>{/each}
                {#if hover.it.rs}<div class="muted">{hover.it.rs} {tx('Runenplätze', 'rune slots', 'emplacements de rune')}</div>{/if}
              </div>
            {:else if tot.sets.length}
              <div class="setsum">
                <div class="sh">{tx('Runen-Sets', 'Rune sets', 'Ensembles de runes')}</div>
                {#each tot.sets as s}
                  <div class="sr"><a href="#/sets?id={s.id}">{nm(s.set)}</a> <span class="muted">{tx('Macht', 'Power', 'Puissance')} {s.power}</span></div>
                  {#each s.active as bn}<div class="sb">{bn.pw}: {bonusText(bn)}</div>{/each}
                {/each}
              </div>
            {:else}
              <p class="muted hint">{tx('Slot anklicken zum Ausrüsten, Rechtsklick leert ihn. Kleine Kreise darunter sind Runenplätze.', 'Click a slot to equip, right-click clears it. The small circles below are rune slots.', 'Cliquez un emplacement pour équiper, clic droit pour vider.')}</p>
            {/if}
          </div>

          <div class="four">
            {#each sh.top as s}
              <div class="big4" title={L3(s.l) + (s.r != null ? ' · ' + tx('Wert', 'Rating', 'Indice') + ': ' + fmt(s.r) : '')}>
                <span class="i4 {s.icon}" aria-hidden="true"></span>
                <b>{num(Math.round(s.v))}</b>
                <small>{L3(s.l)}</small>
              </div>
            {/each}
          </div>
        </div>

        <div class="stats">
          <div class="disp">{tx('Anzeige: Werte', 'Display: Stats', 'Affichage : statistiques')}</div>
          {#each sh.groups as g, gi}
            <section>
              <button class="gh" onclick={() => (open[gi] = !open[gi])}>{L3(g.l)}<span>{open[gi] ? '+' : '–'}</span></button>
              {#if !open[gi]}
                {#each g.rows as r}
                  <div class="row" title={(r.r ? tx('Wert', 'Rating', 'Indice') + ': ' + num(Math.round(r.r)) : '') + (r.x ? ' · ' + tx('Wirkung des Werts noch nicht berechnet', 'Effect of the rating not computed yet', 'Effet de l’indice pas encore calculé') : '')}>
                    <span>{L3(r.l)}</span><b>{r.x ? '≈ ' : ''}{r.u === '%' ? fmt(r.v) + ' %' : r.u === 's' ? fmt(r.v) + ' s' : num(Math.round(r.v))}</b>
                  </div>
                {/each}
              {/if}
            </section>
          {/each}
        </div>
      </div>
    </div>

    <div class="actions">
      <button class="btn primary" onclick={save}>{store.cur >= 0 ? tx('Set speichern', 'Save set', 'Enregistrer') : tx('Als neues Set speichern', 'Save as new set', 'Enregistrer comme nouvel ensemble')}</button>
      {#if store.cur >= 0}<button class="btn" onclick={saveAsNew}>{tx('Als Kopie speichern', 'Save as copy', 'Enregistrer une copie')}</button>
        <button class="btn" onclick={remove}>{tx('Set löschen', 'Delete set', 'Supprimer')}</button>{/if}
      <button class="btn" onclick={() => copy(shareLink(), tx('Link kopiert.', 'Link copied.', 'Lien copié.'))}>{tx('Link teilen', 'Share link', 'Partager le lien')}</button>
      <button class="btn" disabled={!ids.length} onclick={() => copy(commands(), tx(`${ids.length} Befehle kopiert.`, `${ids.length} commands copied.`, `${ids.length} commandes copiées.`))}
        title={tx('GM-Befehle für Bezgelor: alle Teile und Runen geben', 'Bezgelor GM commands: give every piece and rune', 'Commandes MJ Bezgelor')}>/c item add ({ids.length})</button>
      {#if note}<span class="note">{note}</span>{/if}
    </div>
  {/if}

  {#if picker}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <div class="veil" onclick={() => (picker = null)}>
      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
      <div class="pick" onclick={(e) => e.stopPropagation()} role="dialog" aria-modal="true">
        <div class="ph">
          <h2>{picker.rune != null ? tx('Rune', 'Rune', 'Rune') + ' – ' + elName(runeSlots(items[picker.slot])[picker.rune]) : slotName(picker.slot)}</h2>
          <button class="x" onclick={() => (picker = null)} aria-label={tx('Schließen', 'Close', 'Fermer')}>×</button>
        </div>
        <div class="pf">
          <!-- svelte-ignore a11y_autofocus -->
          <input type="search" placeholder={tx('Name filtern …', 'Filter by name …', 'Filtrer …')} bind:value={q} oninput={() => (shown = 60)} autofocus />
          <label class="chk"><input type="checkbox" bind:checked={onlyWearable} /> {tx('Nur tragbare', 'Wearable only', 'Portables seulement')}</label>
        </div>
        <div class="pf2" oninput={() => (shown = 60)} onchange={() => (shown = 60)}>
          <div class="fg"><div class="rng"><input type="number" min="0" bind:value={fil.il0} /><span>-</span><input type="number" min="0" bind:value={fil.il1} /></div><small>{tx('Gegenstandsstufe', 'Item level', 'Niveau d’objet')}</small></div>
          <div class="fg"><div class="rng"><input type="number" min="0" max="50" bind:value={fil.rl0} /><span>-</span><input type="number" min="0" max="50" bind:value={fil.rl1} /></div><small>{tx('Benötigte Stufe', 'Required level', 'Niveau requis')}</small></div>
          <div class="fg"><select bind:value={fil.q}><option value=""></option>{#each [1, 2, 3, 4, 5, 6, 7] as qq}<option value={String(qq)}>{QUALITY[qq][app.lang] || QUALITY[qq].en}</option>{/each}</select><small>{tx('Qualität', 'Quality', 'Qualité')}</small></div>
          <div class="fg"><select bind:value={fil.src}><option value=""></option>{#each Object.entries(SOURCES) as [k, v]}<option value={k}>{v[app.lang] || v.en}</option>{/each}</select><small>{tx('Quelle', 'Source', 'Source')}{fil.src && !srcMap ? ' …' : ''}</small></div>
          <div class="fg"><select bind:value={fil.dz}><option value=""></option><option value="*">{tx('Alle festen Drops', 'All fixed drops', 'Tous les butins fixes')}</option>{#each dropZones as z}<option value={z.n}>{nm(z)}</option>{/each}</select><small>{tx('Fester Drop (Boss)', 'Fixed drop (boss)', 'Butin fixe (boss)')}</small></div>
          {#if fil.il0 !== '' || fil.il1 !== '' || fil.rl0 !== '' || fil.rl1 !== '' || fil.q !== '' || fil.src || fil.dz}<button class="btn" onclick={() => (fil = { il0: '', il1: '', rl0: '', rl1: '', q: '', src: '', dz: '' })}>{tx('Zurücksetzen', 'Reset', 'Réinitialiser')}</button>{/if}
        </div>
        <div class="pl">
          <button class="pi none" onclick={() => choose(null)}>{tx('– leeren –', '– clear –', '– vider –')}</button>
          {#if picker.rune == null && !pool[picker.slot]}<p class="muted">{tx('Lädt …', 'Loading …', 'Chargement …')}</p>{/if}
          {#if list.length}
            <div class="phd"><span></span><span>{tx('Name', 'Name', 'Nom')}</span><span>{tx('Stufe', 'Level', 'Niveau')}</span><span>{tx('Quelle', 'Source', 'Source')}</span><span></span></div>
          {/if}
          {#each list.slice(0, shown) as x (x.id)}
            <button class="pi" onclick={() => { tipOff(); choose(x); }} onmouseenter={(e) => tipOn(e, x)} onmouseleave={tipOff}>
              <Icon name={x.i} size={34} q={x.q} />
              <span class="pn"><span class="q{x.q}">{nm(x)}</span>
                {#if x.rs || x.s}<small class="muted">{x.rs ? x.rs + ' ' + tx('Runen', 'runes', 'runes') : ''}{x.rs && x.s ? ' · ' : ''}{x.s ? nm(meta.sets[x.s]) + ' (' + x.sp + ')' : ''}</small>{/if}
                <small class="st">{short(x)}</small></span>
              <span class="lv">{#if (x.rl || 0) >= 50}<span class="gs" title={tx('Gegenstandsstufe', 'Item level', 'Niveau d’objet')}>{tx('GS', 'iLvl', 'NO')} {x.pl}</span>{:else}{x.rl || '–'}{/if}</span>
              <span class="src" title={x.dr ? dropLine(x) : null}>{#if x.dr}<span class="boss">{nm(x.dr[0])}{x.dr.length > 1 ? ' +' + (x.dr.length - 1) : ''}</span><small>{nm(x.dr[0].z)}</small>{:else}<span class="muted">{srcText(x)}</span>{/if}</span>
              <a class="lnk" href="#/items/{x.id}" target="_blank" rel="noopener" onclick={(e) => e.stopPropagation()} onmouseenter={tipOff} title={tx('Item-Seite in neuem Tab', 'Item page in new tab', 'Page de l’objet (nouvel onglet)')}>{tx('Itemseite', 'Item page', 'Fiche')} ↗</a>
            </button>
          {/each}
          {#if list.length > shown}<button class="btn more" onclick={() => (shown += 100)}>{tx('Mehr', 'More', 'Plus')} ({list.length - shown})</button>{/if}
          {#if ptip}
            <div class="ptip" style="left: {ptip.x}px; top: {Math.max(8, Math.min(ptip.y, innerHeight - 520))}px"><ItemTooltip d={ptip.d} {lookups} /></div>
          {/if}
          {#if !list.length && (picker.rune != null ? runes : pool[picker.slot])}<p class="muted">{tx('Nichts Passendes.', 'Nothing fits.', 'Rien ne convient.')}</p>{/if}
        </div>
      </div>
    </div>
  {/if}
</div>

<style>
  .gear .h { margin: 1.2rem 0 .2rem; font-size: 1.8rem; }
  .lead { margin: 0 0 1rem; }
  .builds { display: flex; flex-wrap: wrap; gap: .3rem; align-items: center; margin-bottom: .6rem; }
  .tab { background: var(--surface-2); border: 1px solid var(--line); color: var(--text-2); padding: .35rem .7rem; border-radius: var(--r); cursor: pointer; max-width: 170px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tab.on { border-color: var(--brand); color: var(--text); }
  .tab.add { font-weight: 700; }
  .cnt { font-size: .8rem; margin-left: .3rem; }

  /* the game's character window: dark bronze frame, teal paper, blue stat panel */
  .win { background: linear-gradient(#2b2a27, #1d1c1a); border: 2px solid #4a463f; border-radius: 10px; padding: 10px; box-shadow: inset 0 0 0 1px #000, var(--shadow); }
  .whead { display: grid; grid-template-columns: 150px 170px 1fr 170px; gap: 10px; align-items: end; margin-bottom: 10px; }
  .f { display: grid; gap: .2rem; font-family: var(--head); color: #d8d2c4; font-size: .95rem; text-align: center; }
  .f select { background: #151514; border-color: #4a463f; }
  .title { text-align: center; }
  .lvl { font-family: var(--head); color: #d8d2c4; margin-bottom: 4px; }
  .lvl input { width: 64px; padding: .15rem .3rem; font-family: var(--head); font-size: 1.1rem; color: var(--brand); background: #151514; text-align: center; }
  .name { width: 100%; text-align: center; font-family: var(--head); font-size: 1.35rem; color: #f3d47a; background: linear-gradient(#3b3221, #241e13); border: 1px solid #6b5a33; border-radius: 6px; padding: .35rem; }
  .wbody { display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(300px, 1fr); gap: 10px; }
  .paper { position: relative; display: grid; grid-template-columns: auto 1fr auto; grid-template-rows: 1fr auto; gap: 8px;
    background: radial-gradient(ellipse at 50% 40%, #135a6b, #0c3843 60%, #082a33); border: 1px solid #0a1f25; border-radius: 6px; padding: 10px; min-height: 560px; }
  .col { display: flex; flex-direction: column; gap: 6px; grid-column: 1; grid-row: 1; }
  .col.right { grid-column: 3; }
  .slot { display: grid; justify-items: center; }
  .ico { width: 48px; height: 48px; display: grid; place-items: center; padding: 0; background: #0b2229; border: 2px solid #3f4a4c; border-radius: 4px; cursor: pointer; box-shadow: inset 0 0 0 1px #000; }
  .big .ico { width: 66px; height: 66px; }
  .ico.q3 { border-color: var(--q3); } .ico.q4 { border-color: var(--q4); } .ico.q5 { border-color: var(--q5); } .ico.q6 { border-color: var(--q6); } .ico.q7 { border-color: var(--q7); }
  .ico:hover { filter: brightness(1.2); }
  .empty { font-size: .62rem; line-height: 1.1; color: #6f9aa3; text-align: center; padding: 2px; }
  .bar { width: 80%; height: 4px; margin-top: 2px; background: #10333b; border-radius: 2px; }
  .bar.q3, .bar.q4, .bar.q5, .bar.q6, .bar.q7 { background: #2ec5e6; }
  .sockets { display: flex; gap: 2px; margin-top: 2px; }
  .sock { width: 16px; height: 16px; padding: 0; border-radius: 50%; border: 1px solid #6f9aa3; background: #0b2229; cursor: pointer; overflow: hidden; display: grid; place-items: center; }
  .sock :global(.icon) { border-radius: 50%; }
  .sock.e1 { border-color: #cfe9ff; } .sock.e2 { border-color: #3aa0ff; } .sock.e3 { border-color: #b98a4a; } .sock.e4 { border-color: #ff6a3a; }
  .sock.e5 { border-color: #c06aff; } .sock.e6 { border-color: #62e06a; } .sock.e7 { border-color: #ffd44a; }
  .mid { grid-column: 2; grid-row: 1; display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 4px; min-width: 0; }
  .who { text-align: center; position: relative; z-index: 2; }
  .mid { position: relative; }
  /* name on top, model in the middle, hint or rune sets below it: nothing sits on the model; the hover tooltip floats over its feet */
  .model { position: relative; flex: 1 1 0; min-height: 0; width: 100%; display: flex; justify-content: center; }
  .model :global(.view) { height: 100%; aspect-ratio: 3 / 4; max-width: 100%; }
  .model :global(.compact .canvas) { height: 100%; aspect-ratio: auto; }
  .mid > .tip { position: absolute; bottom: 8px; z-index: 2; }
  .mid > .setsum, .mid > .hint { flex: none; margin: 0; }
  .cls { font-family: var(--head); font-size: 2rem; color: #e9f6f8; text-shadow: 0 2px 8px #000; }
  .tip, .setsum { width: 100%; max-width: 300px; background: rgba(3, 14, 17, .85); border: 1px solid #1f5966; border-radius: 4px; padding: .5rem .7rem; font-size: .85rem; color: #39b5d4; }
  .tn { font-family: var(--head); font-size: 1.05rem; }
  .tl { color: #31fcf6; }
  .sh { font-family: var(--head); color: #e9f6f8; margin-bottom: .2rem; }
  .sr { margin-top: .3rem; } .sb { color: #31fcf6; padding-left: .6rem; font-size: .8rem; }
  .hint { text-align: center; max-width: 340px; color: #8fc3cc; font-size: .85rem; line-height: 1.35; }
  .four { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
  .big4 { display: grid; justify-items: center; background: linear-gradient(#2c2b28, #1b1a18); border: 1px solid #4a463f; border-radius: 6px; padding: .4rem .2rem; }
  .big4 b { font-family: var(--head); font-size: 1.35rem; color: #e9f6f8; }
  .big4 small { font-size: .7rem; color: var(--muted); text-align: center; }
  .i4 { width: 26px; height: 26px; background: #8ec9e8; mask: var(--m) center / contain no-repeat; -webkit-mask: var(--m) center / contain no-repeat; }
  .i4.ap { --m: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7 3h3v7h1V2h3v8h1V4h3v9a7 7 0 0 1-14 0V7h3z'/%3E%3C/svg%3E"); }
  .i4.sp { --m: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M9 2h6v7h7v6h-7v7H9v-7H2V9h7z'/%3E%3C/svg%3E"); }
  .i4.hp { --m: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 21 3 12a5 5 0 0 1 9-6 5 5 0 0 1 9 6z'/%3E%3C/svg%3E"); }
  .i4.ar { --m: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 2 20 5v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5z'/%3E%3C/svg%3E"); }

  .stats { background: #0a1c22; border: 1px solid #12323b; border-radius: 6px; padding: 8px; max-height: 680px; overflow-y: auto; }
  .disp { text-align: center; font-family: var(--head); font-size: 1.1rem; color: #bff3ff; background: linear-gradient(#1a6a8f, #0f4562); border: 1px solid #2aa6d6; border-radius: 4px; padding: .35rem; margin-bottom: 8px; }
  .stats section { background: #0d262e; border: 1px solid #143b45; border-radius: 4px; margin-bottom: 8px; }
  .gh { width: 100%; display: flex; justify-content: space-between; background: #12313a; border: 0; color: #fff; font-family: var(--head); font-size: 1.1rem; padding: .45rem .7rem; cursor: pointer; }
  .gh span { color: #e0503f; }
  .row { display: flex; justify-content: space-between; gap: 1rem; padding: .3rem .7rem; color: #5fb8d0; font-family: var(--head); font-size: 1rem; }
  .row:nth-child(odd) { background: rgba(0, 0, 0, .18); }
  .row b { font-weight: 400; color: #4fa3b8; font-variant-numeric: tabular-nums; white-space: nowrap; }

  .actions { display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; margin-top: .8rem; }
  .actions .btn:disabled { opacity: .4; cursor: default; }
  .note { color: var(--brand); }

  .veil { position: fixed; inset: 0; background: rgba(0, 0, 0, .6); z-index: 100; display: grid; place-items: center; padding: 1rem; }
  .ptip { position: fixed; z-index: 200; pointer-events: none; max-width: 370px; }
  .pf2 { display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: flex-start; padding: 0 .8rem .6rem; }
  .fg { display: grid; justify-items: center; gap: .2rem; }
  .fg small { color: var(--text-2); font-size: .8rem; }
  .rng { display: flex; gap: .3rem; align-items: center; }
  .rng input { width: 4.2rem; }
  .fg select { min-width: 8.5rem; }
  .pf2 input, .pf2 select { background: var(--surface-2); border: 1px solid var(--line); color: var(--text); border-radius: var(--r); padding: .35rem .4rem; }
  .pick { width: min(940px, 100%); max-height: 86vh; display: flex; flex-direction: column; background: var(--surface-1); border: 1px solid var(--line); border-radius: 6px; box-shadow: var(--shadow); }
  .ph { display: flex; justify-content: space-between; align-items: center; padding: .6rem .9rem; border-bottom: 1px solid var(--line); }
  .ph h2 { margin: 0; font-size: 1.25rem; }
  .x { background: none; border: 0; color: var(--muted); font-size: 1.6rem; cursor: pointer; line-height: 1; }
  .pf { display: flex; flex-wrap: wrap; gap: .5rem; padding: .6rem .9rem; align-items: center; }
  .pf input[type=search] { flex: 1; min-width: 180px; }
  .chk { display: flex; gap: .3rem; align-items: center; color: var(--text-2); font-size: .85rem; }
  .pl { overflow-y: auto; padding: 0 .5rem .6rem; }
  .phd, .pi:not(.none) { display: grid; grid-template-columns: 34px minmax(0, 1fr) 4.6rem 12rem 5.6rem; gap: .6rem; align-items: center; }
  .phd { position: sticky; top: 0; z-index: 1; background: var(--surface-1); padding: .35rem .4rem; border-bottom: 1px solid var(--line); color: var(--text-2); font-size: .8rem; font-weight: 600; }
  .lv { text-align: center; font-size: .9rem; color: var(--text-2); }
  .gs { font-family: var(--mono); font-size: .78rem; color: var(--brand); white-space: nowrap; }
  .src { display: grid; min-width: 0; font-size: .82rem; line-height: 1.25; }
  .src > * { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .src .boss { color: var(--text); }
  @media (max-width: 640px) {
    .phd, .pi:not(.none) { grid-template-columns: 34px minmax(0, 1fr) 3.6rem auto; }
    .phd > :nth-child(4), .pi .src { display: none; }
  }
  .src small { color: var(--muted); font-size: .75rem; }
  .pi { width: 100%; display: flex; gap: .6rem; align-items: center; text-align: left; background: none; border: 0; border-bottom: 1px solid var(--line-soft); color: var(--text); padding: .4rem; cursor: pointer; }
  .pi:hover { background: var(--surface-3); }
  .pi.none { color: var(--muted); justify-content: center; }
  .pn { display: grid; flex: 1; min-width: 0; }
  .pn small { font-size: .75rem; }
  .st { color: #5fb8d0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lnk { flex: none; align-self: center; color: var(--accent); font-size: .75rem; white-space: nowrap; padding: .2rem .5rem; border: 1px solid var(--line); border-radius: var(--r); text-decoration: none; }
  .lnk:hover { background: var(--accent-soft); border-color: var(--accent); }
  .more { margin: .5rem auto; display: block; }

  @media (max-width: 980px) {
    .wbody { grid-template-columns: 1fr; }
    .whead { grid-template-columns: 1fr 1fr; }
    .title { grid-column: 1 / -1; grid-row: 1; }
  }
  @media (max-width: 520px) {
    .paper { grid-template-columns: auto 1fr auto; padding: 6px; }
    .big .ico { width: 52px; height: 52px; }
    .four { grid-template-columns: repeat(2, 1fr); }
    .cls { font-size: 1.4rem; }
    .sock { width: 12px; height: 12px; }
    .stats { max-height: none; }
  }
</style>
